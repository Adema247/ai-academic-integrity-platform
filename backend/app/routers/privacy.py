"""Consent, subject access and retention endpoints (AIP-7)."""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..deps import admin_only, audit, get_current_user
from ..models import Consent, User
from ..schemas import ConsentIn, ConsentOut
from ..services import privacy

router = APIRouter(prefix="/privacy", tags=["privacy"])


@router.get("/purposes")
def purposes():
    """Purposes the student can consent to, and the current version of the consent text."""
    return {"version": settings.consent_version, "purposes": privacy.PURPOSES,
            "retention_days": {"uploads": settings.retention_uploads_days,
                               "activity": settings.retention_activity_days}}


@router.post("/consents", response_model=ConsentOut, status_code=201)
def give_consent(body: ConsentIn, db: Session = Depends(get_db),
                 me: User = Depends(get_current_user)):
    unknown = set(body.purposes) - set(privacy.PURPOSES)
    if unknown:
        raise HTTPException(422, f"Unknown purposes: {sorted(unknown)}")
    if body.version != settings.consent_version:
        raise HTTPException(409, "Consent text has changed; reload and read the current version")
    # art. 8 p.5: consent is valid no longer than needed for the purpose
    c = Consent(user_id=me.id, version=body.version, purposes=sorted(set(body.purposes)),
                valid_until=datetime.now(timezone.utc) + timedelta(days=settings.retention_uploads_days))
    db.add(c)
    db.flush()
    audit(db, me, "consent_given", f"consent:{c.id}:{','.join(c.purposes)}")
    db.commit()
    return c


@router.get("/consents", response_model=list[ConsentOut])
def my_consents(db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    return db.scalars(select(Consent).where(Consent.user_id == me.id).order_by(Consent.id)).all()


@router.post("/consents/{consent_id}/withdraw")
def withdraw(consent_id: int, db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    c = db.get(Consent, consent_id)
    if not c or c.user_id != me.id:
        raise HTTPException(404, "Consent not found")
    if c.withdrawn_at:
        raise HTTPException(409, "Already withdrawn")
    c.withdrawn_at = datetime.now(timezone.utc)
    db.flush()
    # art. 8 p.7: stop processing; data collected for purposes no longer covered are deleted
    erased = {}
    for purpose in c.purposes:
        if not privacy.has_consent(db, me.id, purpose):
            erased[purpose] = privacy.erase_purpose_data(db, me.id, purpose)
    audit(db, me, "consent_withdrawn", f"consent:{c.id}")
    db.commit()
    return {"withdrawn": c.id, "erased": erased}


@router.get("/me/export")
def export_my_data(db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    audit(db, me, "subject_export", f"user:{me.id}")
    db.commit()
    return privacy.export_subject(db, me)


@router.post("/retention/run")
def run_retention(db: Session = Depends(get_db), admin: User = Depends(admin_only)):
    res = privacy.purge_expired(db)
    audit(db, admin, "retention_run", str(res))
    db.commit()
    return res
