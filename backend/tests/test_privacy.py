from datetime import datetime, timedelta, timezone

from app.db import SessionLocal
from app.models import ActivityEvent, AuditLog, Project
from app.services.privacy import mask_email, pseudonym, purge_expired, scrub_text


def test_pseudonym_is_stable_and_not_the_id():
    assert pseudonym(42) == pseudonym(42)
    assert pseudonym(42) != pseudonym(43)
    assert "42" not in pseudonym(42)


def test_mask_and_scrub():
    assert mask_email("aruzhan@astanait.edu.kz") == "a***@astanait.edu.kz"
    t = scrub_text("Пишите aruzhan@astanait.edu.kz или +7 701 123 45 67, ИИН 990101300123. Aruzhan S.",
                   names=["Aruzhan S."])
    assert "[EMAIL]" in t and "[PHONE]" in t and "[IIN]" in t and "[NAME]" in t
    assert "990101300123" not in t


def test_consent_version_must_match(client, world):
    r = client.post("/privacy/consents", headers=world["h1"],
                    json={"version": "old", "purposes": ["text_analysis"]})
    assert r.status_code == 409
    r = client.post("/privacy/consents", headers=world["h1"],
                    json={"version": world["version"], "purposes": ["marketing"]})
    assert r.status_code == 422


def test_retention_purge(client, world):
    db = SessionLocal()
    p = Project(title="old", instructor_id=1)
    db.add(p)
    db.flush()
    old = datetime.now(timezone.utc) - timedelta(days=800)
    db.add(ActivityEvent(project_id=p.id, provider="github", kind="commit", external_key="k1",
                         collected_at=old, payload={}))
    db.add(ActivityEvent(project_id=p.id, provider="github", kind="commit", external_key="k2", payload={}))
    db.add(AuditLog(action="x", at=old - timedelta(days=800)))
    db.commit()
    res = purge_expired(db)
    assert res["activity_events"] == 1 and res["audit_log"] == 1
    db.close()
    assert client.post("/privacy/retention/run", headers=world["teacher"]).status_code == 403
    assert client.post("/privacy/retention/run", headers=world["admin"]).status_code == 200
