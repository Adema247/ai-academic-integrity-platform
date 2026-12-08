from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import admin_only, audit, get_current_user, staff
from ..models import ExternalIdentity, Role, User
from ..schemas import IdentityIn, UserCreate, UserOut
from ..security import hash_password

router = APIRouter(prefix="/users", tags=["users"])


class RoleChange(BaseModel):
    role: Role


@router.get("", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), _: User = Depends(staff)):
    return db.scalars(select(User).order_by(User.id)).all()


@router.post("", response_model=UserOut, status_code=201)
def create_user(body: UserCreate, db: Session = Depends(get_db), admin: User = Depends(admin_only)):
    if db.scalar(select(User).where(User.email == body.email.lower())):
        raise HTTPException(409, "E-mail already registered")
    u = User(email=body.email.lower(), full_name=body.full_name,
             password_hash=hash_password(body.password), role=body.role)
    db.add(u)
    db.flush()
    audit(db, admin, "create_user", f"user:{u.id}:{body.role.value}")
    db.commit()
    return u


@router.patch("/{user_id}/role", response_model=UserOut)
def change_role(user_id: int, body: RoleChange, db: Session = Depends(get_db),
                admin: User = Depends(admin_only)):
    u = db.get(User, user_id) or _404()
    u.role = body.role
    audit(db, admin, "change_role", f"user:{u.id}:{body.role.value}")
    db.commit()
    return u


@router.post("/{user_id}/deactivate", response_model=UserOut)
def deactivate(user_id: int, db: Session = Depends(get_db), admin: User = Depends(admin_only)):
    u = db.get(User, user_id) or _404()
    u.is_active = False
    audit(db, admin, "deactivate", f"user:{u.id}")
    db.commit()
    return u


@router.post("/{user_id}/identities", status_code=201)
def link_identity(user_id: int, body: IdentityIn, db: Session = Depends(get_db),
                  me: User = Depends(get_current_user)):
    """Link a GitHub login or Google e-mail. Students may link only their own accounts."""
    if me.role == Role.student and me.id != user_id:
        raise HTTPException(403, "Students can link only their own accounts")
    if not db.get(User, user_id):
        _404()
    ext = body.external_id.lower()
    if db.scalar(select(ExternalIdentity).where(ExternalIdentity.provider == body.provider,
                                                ExternalIdentity.external_id == ext)):
        raise HTTPException(409, "This external account is already linked")
    db.add(ExternalIdentity(user_id=user_id, provider=body.provider, external_id=ext))
    audit(db, me, "link_identity", f"user:{user_id}:{body.provider}")
    db.commit()
    return {"user_id": user_id, "provider": body.provider, "external_id": ext}


def _404():
    raise HTTPException(404, "User not found")
