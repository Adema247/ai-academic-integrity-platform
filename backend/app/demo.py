"""Demo accounts for local runs (DEMO_MODE=1). Never enable on a server with real data."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from .config import settings
from .db import SessionLocal
from .models import Consent, Role, User
from .security import hash_password

DEMO_PASSWORD = "demo12345"
DEMO_USERS = [
    ("teacher@demo.local", "Demo Teacher", Role.admin),
    ("student@demo.local", "Demo Student", Role.student),
    ("aruzhan@demo.local", "Aruzhan S. (demo)", Role.student),
    ("daniyar@demo.local", "Daniyar K. (demo)", Role.student),
]


def seed_demo() -> None:
    db = SessionLocal()
    try:
        for email, name, role in DEMO_USERS:
            if db.scalar(select(User).where(User.email == email)):
                continue
            u = User(email=email, full_name=name, password_hash=hash_password(DEMO_PASSWORD), role=role)
            db.add(u)
            db.flush()
            if role == Role.student:
                db.add(Consent(user_id=u.id, version=settings.consent_version,
                               purposes=["contribution", "text_analysis"],
                               valid_until=datetime.now(timezone.utc) + timedelta(days=365)))
        db.commit()
    finally:
        db.close()
