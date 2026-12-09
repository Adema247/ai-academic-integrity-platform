from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import audit, get_current_user
from ..models import Role, User
from ..schemas import Token, UserCreate, UserOut
from ..security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=201)
def register(body: UserCreate, db: Session = Depends(get_db)):
    """Self-registration creates a student account. The very first account of an empty
    installation becomes the administrator (bootstrap); staff accounts are created by admins."""
    if db.scalar(select(User).where(User.email == body.email.lower())):
        raise HTTPException(409, "E-mail already registered")
    first = db.scalar(select(func.count(User.id))) == 0
    user = User(email=body.email.lower(), full_name=body.full_name,
                password_hash=hash_password(body.password),
                role=Role.admin if first else Role.student)
    db.add(user)
    db.flush()
    audit(db, user, "register", f"user:{user.id}")
    db.commit()
    return user


@router.post("/login", response_model=Token)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == form.username.lower()))
    if not user or not user.is_active or not verify_password(form.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong e-mail or password")
    audit(db, user, "login")
    db.commit()
    return Token(access_token=create_access_token(user.id, user.role.value))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
