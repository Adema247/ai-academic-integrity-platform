import io
import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL", f"sqlite:///{_tmp}/test.db")
os.environ["UPLOAD_DIR"] = f"{_tmp}/uploads"
os.environ["SECRET_KEY"] = "test-secret-key-for-unit-tests-only-32b"
os.environ["PSEUDONYM_KEY"] = "test-pseudonym"
os.environ["REFERENCE_CHECK_ONLINE"] = "0"  # no network in tests

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    engine.dispose()  # drop pooled connections with cached plans (PostgreSQL)
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def register(client, email, name="User", password="password123"):
    r = client.post("/auth/register", json={"email": email, "full_name": name, "password": password})
    assert r.status_code == 201, r.text
    return r.json()


def token(client, email, password="password123"):
    r = client.post("/auth/login", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture()
def world(client):
    """admin + instructor + two students, each student consented to everything."""
    register(client, "admin@aitu.edu.kz", "Admin")
    adm = token(client, "admin@aitu.edu.kz")
    r = client.post("/users", headers=adm, json={"email": "teacher@aitu.edu.kz", "full_name": "Teacher",
                                                 "password": "password123", "role": "instructor"})
    assert r.status_code == 201
    s1 = register(client, "aruzhan@astanait.edu.kz", "Aruzhan S.")
    s2 = register(client, "timur@astanait.edu.kz", "Timur K.")
    t = token(client, "teacher@aitu.edu.kz")
    h1, h2 = token(client, "aruzhan@astanait.edu.kz"), token(client, "timur@astanait.edu.kz")
    version = client.get("/privacy/purposes").json()["version"]
    for h in (h1, h2):
        r = client.post("/privacy/consents", headers=h, json={
            "version": version, "purposes": ["text_analysis", "contribution"]})
        assert r.status_code == 201
    return {"admin": adm, "teacher": t, "s1": s1, "s2": s2, "h1": h1, "h2": h2, "version": version}


def make_docx(paragraphs: list[str]) -> bytes:
    import docx
    d = docx.Document()
    for p in paragraphs:
        d.add_paragraph(p)
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()
