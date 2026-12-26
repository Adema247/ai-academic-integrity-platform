import io
import zipfile

from .conftest import make_docx, register, token

REPORT = [
    "Influence of AI tools on student writing",
    "Искусственный интеллект всё чаще используется студентами. См. https://example.edu/policy",
    "Figure 1. Survey results",
    "Table 1. Respondents",
    "References",
    "Smith, J. (2021). Learning analytics in practice. https://doi.org/10.1000/sample.123",
    "Kim, A. (2020). AI and assessment. Journal of Education Data, 12(3).",
]


def test_health_and_bootstrap_admin(client):
    assert client.get("/health").json() == {"status": "ok"}
    u = register(client, "first@aitu.edu.kz")
    assert u["role"] == "admin"
    assert register(client, "second@aitu.edu.kz")["role"] == "student"


def test_roles_are_enforced(world, client):
    assert client.get("/users").status_code == 401  # T-10: no token
    assert client.get("/users", headers=world["h1"]).status_code == 403  # student
    assert client.get("/users", headers=world["teacher"]).status_code == 200
    r = client.post("/users", headers=world["teacher"], json={
        "email": "x@aitu.edu.kz", "full_name": "X", "password": "password123", "role": "admin"})
    assert r.status_code == 403  # only admin creates staff


def test_upload_requires_consent(client, world):
    s3 = register(client, "noconsent@astanait.edu.kz", "No Consent")
    r = client.post("/submissions", headers=world["teacher"], data={"student_id": s3["id"]},
                    files={"file": ("r.docx", make_docx(REPORT))})
    assert r.status_code == 201
    assert r.json()["results"][0]["status"] == "rejected"


def test_upload_parse_release_contest(client, world):
    r = client.post("/submissions", headers=world["teacher"], data={"student_id": world["s1"]["id"]},
                    files={"file": ("report.docx", make_docx(REPORT))})
    res = r.json()["results"][0]
    assert res["status"] == "accepted" and res["language"] == "en"
    sub = client.get(f"/submissions/{res['submission_id']}", headers=world["teacher"]).json()
    ex = sub["extraction"]
    assert len(ex["references"]) == 2
    assert "10.1000/sample.123" in ex["dois"]
    assert ex["figure_captions"] == ["Figure 1. Survey results"]

    rep = [x for x in client.get("/reports", headers=world["teacher"]).json() if x["kind"] == "text"][0]
    # T-09: student cannot see the report before release, the other student never
    assert client.get(f"/reports/{rep['id']}", headers=world["h1"]).status_code == 404
    rel = client.post(f"/reports/{rep['id']}/release", headers=world["teacher"]).json()
    assert rel["status"] == "released" and rel["delivery_status"] == "logged"
    assert client.get(f"/reports/{rep['id']}", headers=world["h1"]).status_code == 200
    assert client.get(f"/reports/{rep['id']}", headers=world["h2"]).status_code == 404
    pdf = client.get(f"/reports/{rep['id']}/pdf", headers=world["h1"])
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"

    # T-11: contest
    c = client.post(f"/reports/{rep['id']}/contest", headers=world["h1"],
                    json={"message": "I wrote this section myself, drafts attached."})
    assert c.status_code == 201
    assert client.post(f"/reports/{rep['id']}/contest", headers=world["h2"],
                       json={"message": "not my report at all"}).status_code == 404
    d = client.post(f"/contests/{c.json()['id']}/decide", headers=world["teacher"],
                    json={"status": "upheld", "decision": "Drafts confirm authorship."})
    assert d.json()["status"] == "upheld"
    # FR-11: the student sees the decision on their own request, other students see nothing
    mine = client.get(f"/contests?report_id={rep['id']}", headers=world["h1"]).json()
    assert mine[0]["status"] == "upheld" and mine[0]["decision"] == "Drafts confirm authorship."
    assert client.get("/contests", headers=world["h2"]).json() == []


def test_zip_batch_and_bad_files(client, world):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("batch/aruzhan_report.docx", make_docx(REPORT))
        z.writestr("batch/unknown_person.docx", make_docx(REPORT))
        z.writestr("batch/timur_notes.txt", "plain text")
        z.writestr("batch/timur_broken.pdf", b"%PDF-1.4 broken")
    r = client.post("/submissions", headers=world["teacher"],
                    files={"file": ("batch.zip", buf.getvalue())}).json()
    by = {x["file"]: x for x in r["results"]}
    assert by["aruzhan_report.docx"]["status"] == "accepted"
    assert by["unknown_person.docx"]["status"] == "unassigned"
    assert by["timur_notes.txt"]["status"] == "rejected"   # T-01 unsupported type
    assert by["timur_broken.pdf"]["status"] == "rejected"  # T-01 corrupt file


def test_link_identity_rules(client, world):
    r = client.post(f"/users/{world['s2']['id']}/identities", headers=world["h1"],
                    json={"provider": "github", "external_id": "timur-k"})
    assert r.status_code == 403
    r = client.post(f"/users/{world['s1']['id']}/identities", headers=world["h1"],
                    json={"provider": "github", "external_id": "Aruzhan-S"})
    assert r.status_code == 201 and r.json()["external_id"] == "aruzhan-s"
