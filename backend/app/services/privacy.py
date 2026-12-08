"""Privacy helpers (AIP-7): consent checks, pseudonymisation, masking, retention.

Mapping to the Law of RK No. 94-V "On personal data and their protection":
  * has_consent        -> art. 7 p.1, art. 8 (processing only with consent, per purpose)
  * pseudonym / mask   -> art. 1 (обезличивание), masking/hashing as protection methods
  * scrub_text         -> art. 7 p.9 (no excessive data in datasets and exports)
  * purge_expired      -> art. 12 p.2, art. 18 (destroy when the purpose is achieved)
  * export_subject     -> art. 24 p.1 (subject's right to know what is processed)
"""
import hashlib
import hmac
import os
import re
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..config import settings
from ..models import ActivityEvent, AuditLog, Consent, Report, Submission, User

PURPOSES = {
    "text_analysis": "Analysis of uploaded reports (AI-text estimate and report checks)",
    "contribution": "Collection of GitHub / Google Docs activity to compute contribution indicators",
    "research_dataset": "Use of depersonalised texts in the research dataset and evaluation",
}

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(?:\+7|8)[\s(-]*\d{3}[\s)-]*\d{3}[\s-]*\d{2}[\s-]*\d{2}")
IIN_RE = re.compile(r"\b\d{12}\b")  # Kazakhstan individual identification number


def now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(dt: datetime | None) -> datetime | None:
    if dt is not None and dt.tzinfo is None:  # SQLite returns naive datetimes
        return dt.replace(tzinfo=timezone.utc)
    return dt


def active_consent(db: Session, user_id: int, purpose: str) -> Consent | None:
    rows = db.scalars(
        select(Consent).where(Consent.user_id == user_id, Consent.withdrawn_at.is_(None))
    ).all()
    for c in rows:
        valid = _aware(c.valid_until)
        if purpose in c.purposes and (valid is None or valid > now()):
            return c
    return None


def has_consent(db: Session, user_id: int, purpose: str) -> bool:
    return active_consent(db, user_id, purpose) is not None


def pseudonym(value: str | int, prefix: str = "S") -> str:
    """Stable keyed pseudonym (HMAC-SHA256). Without PSEUDONYM_KEY it cannot be reversed
    or recomputed, so exported datasets do not identify students."""
    digest = hmac.new(settings.pseudonym_key.encode(), str(value).encode(), hashlib.sha256)
    return f"{prefix}-{digest.hexdigest()[:10]}"


def mask_email(email: str) -> str:
    local, _, domain = email.partition("@")
    return (local[:1] + "***@" + domain) if domain else "***"


def scrub_text(text: str, names: list[str] | None = None) -> str:
    """Remove direct identifiers from free text before it enters a dataset or an export."""
    text = EMAIL_RE.sub("[EMAIL]", text)
    text = PHONE_RE.sub("[PHONE]", text)
    text = IIN_RE.sub("[IIN]", text)
    for n in sorted(names or [], key=len, reverse=True):
        if len(n) >= 3:
            text = re.sub(re.escape(n), "[NAME]", text, flags=re.I)
    return text


def export_subject(db: Session, user: User) -> dict:
    """Everything the platform stores about one person (art. 24: right to know)."""
    return {
        "user": {"id": user.id, "email": user.email, "full_name": user.full_name,
                 "role": user.role.value, "created_at": user.created_at.isoformat()},
        "identities": [{"provider": i.provider, "external_id": i.external_id} for i in user.identities],
        "consents": [
            {"version": c.version, "purposes": c.purposes, "given_at": c.given_at.isoformat(),
             "withdrawn_at": c.withdrawn_at.isoformat() if c.withdrawn_at else None}
            for c in user.consents
        ],
        "submissions": [
            {"id": s.id, "filename": s.filename, "created_at": s.created_at.isoformat()}
            for s in db.scalars(select(Submission).where(Submission.student_id == user.id))
        ],
        "released_reports": [
            {"id": r.id, "kind": r.kind, "payload": r.payload}
            for r in db.scalars(select(Report).where(Report.student_id == user.id,
                                                     Report.status == "released"))
        ],
        "activity_events": db.query(ActivityEvent).filter(ActivityEvent.user_id == user.id).count(),
    }


def erase_purpose_data(db: Session, user_id: int, purpose: str) -> dict:
    """Delete data collected for a purpose after consent withdrawal (art. 8 p.7, art. 18)."""
    counts = {}
    if purpose == "contribution":
        counts["activity_events"] = db.execute(
            delete(ActivityEvent).where(ActivityEvent.user_id == user_id)).rowcount
        counts["contribution_reports"] = db.execute(
            delete(Report).where(Report.student_id == user_id, Report.kind == "contribution")).rowcount
    if purpose == "text_analysis":
        subs = db.scalars(select(Submission).where(Submission.student_id == user_id)).all()
        for s in subs:
            _remove_file(s.stored_path)
        counts["reports"] = db.execute(
            delete(Report).where(Report.student_id == user_id, Report.kind == "text")).rowcount
        counts["submissions"] = db.execute(
            delete(Submission).where(Submission.student_id == user_id)).rowcount
    return counts


def _remove_file(path: str | None) -> None:
    if path and os.path.exists(path):
        os.remove(path)


def purge_expired(db: Session, at: datetime | None = None) -> dict:
    """Retention job: delete data whose storage period has ended (art. 12 p.2, art. 18 p.1)."""
    at = at or now()
    up_cut = at - timedelta(days=settings.retention_uploads_days)
    act_cut = at - timedelta(days=settings.retention_activity_days)
    aud_cut = at - timedelta(days=settings.retention_audit_days)
    old_subs = db.scalars(select(Submission).where(Submission.created_at < up_cut)).all()
    for s in old_subs:
        _remove_file(s.stored_path)
    res = {
        "submissions": db.execute(delete(Submission).where(Submission.created_at < up_cut)).rowcount,
        "activity_events": db.execute(
            delete(ActivityEvent).where(ActivityEvent.collected_at < act_cut)).rowcount,
        "audit_log": db.execute(delete(AuditLog).where(AuditLog.at < aud_cut)).rowcount,
    }
    db.commit()
    return res

