from app.routers.collectors import get_drive_client, get_github_client
from app.main import app
from app.services import contribution as C
from app.services.collectors.gdocs import diff_counts

PATCH_REAL = "@@ -0,0 +3 @@\n+def score(x):\n+    return x * 2\n+}\n"
PATCH_MOVED = "@@ -1,2 +1,2 @@\n-def a():  return 1\n+def a():\n+    return 1\n"


def test_meaningful_lines_ignore_brackets_and_moves():
    assert C.meaningful_lines(PATCH_REAL) == (2, 0)
    m, moved = C.meaningful_lines("@@\n-x = 1\n+x  =  1\n")
    assert m == 0 and moved == 1  # pure re-formatting


def test_lockfiles_ignored_and_soft_cap():
    big = {"message": "chore: update deps", "files": [
        {"filename": "package-lock.json", "additions": 5000, "deletions": 4000, "patch": ""}]}
    s, det = C.score_commit(big)
    assert s == 0 and det["ignored_lines"] == 9000
    assert C.soft_cap(1300) < 340


def test_categories_and_task_weights():
    assert C.file_category("tests/test_api.py") == "test"
    assert C.file_category("docs/privacy.md") == "docs"
    assert C.file_category("docker-compose.yml") == "config"
    assert C.file_category("backend/app/main.py") == "code"
    assert C.task_weight(["size:L"]) == 3 and C.task_weight(["points: 5"]) == 5
    assert C.task_weight(["bug"]) == 1


def test_gdocs_diff_counts_words():
    ins, dele, sample = diff_counts("hello world", "hello brave new world")
    assert ins == len("brave ") + len("new ") and dele == 0 and "brave" in sample


class FakeGH:
    """Canned GitHub API answers for the collector."""
    def commits(self, repo, since=None):
        return [{"sha": "a1"}, {"sha": "b2"}, {"sha": "c3"}, {"sha": "m4"}]

    def commit_detail(self, repo, sha):
        base = {"parents": [{}], "commit": {"author": {"date": "2026-11-20T10:00:00Z", "email": "x@y"}}}
        data = {
            "a1": ("aruzhan-s", "feat: upload API", [{"filename": "backend/app/upload.py", "additions": 40,
                    "deletions": 0, "patch": "\n".join(f"+line_{i} = {i}" for i in range(40))}]),
            "b2": ("timur-k", "style: format", [{"filename": "backend/app/upload.py", "additions": 1,
                    "deletions": 1, "patch": "-x=1\n+x = 1"}]),
            "c3": ("outsider", "feat: stuff", [{"filename": "a.py", "additions": 3, "deletions": 0,
                    "patch": "+a\n+b\n+c"}]),
            "m4": ("timur-k", "Merge branch main", []),
        }[sha]
        d = dict(base, author={"login": data[0]}, files=data[2])
        d["commit"] = {"message": data[1], "author": base["commit"]["author"]}
        if sha == "m4":
            d["parents"] = [{}, {}]
        return d

    def pulls(self, repo):
        return [{"number": 7, "user": {"login": "aruzhan-s"}}]

    def reviews(self, repo, n):
        return [{"id": 1, "user": {"login": "timur-k"}, "state": "CHANGES_REQUESTED",
                 "body": "Please validate file size before reading it.", "submitted_at": "2026-11-21T10:00:00Z"},
                {"id": 2, "user": {"login": "aruzhan-s"}, "state": "COMMENTED", "body": "self",
                 "submitted_at": "2026-11-21T11:00:00Z"}]

    def review_comments(self, repo):
        return [{"id": 9, "user": {"login": "timur-k"}, "body": "This query loads every row; paginate it.",
                 "created_at": "2026-11-21T10:05:00Z", "path": "x.py"},
                {"id": 10, "user": {"login": "timur-k"}, "body": "lgtm", "created_at": "2026-11-21T10:06:00Z"}]

    def issues(self, repo):
        return [{"id": 100, "title": "AIP-5 backend", "state": "closed", "state_reason": "completed",
                 "assignees": [{"login": "aruzhan-s"}], "labels": [{"name": "size:L"}],
                 "closed_at": "2026-11-22T10:00:00Z"},
                {"id": 101, "title": "AIP-6 indicators", "state": "closed", "state_reason": "completed",
                 "assignees": [{"login": "timur-k"}], "labels": [], "closed_at": "2026-11-22T10:00:00Z"}]


class FakeDrive:
    texts = {"r1": "", "r2": "Introduction text by Aruzhan about the method",
             "r3": "Introduction text by Aruzhan about the method and results written by Timur here"}

    def revisions(self, fid):
        return [{"id": "r1", "modifiedTime": "2026-11-01T00:00:00Z", "lastModifyingUser": {"emailAddress": "aruzhan@astanait.edu.kz"}},
                {"id": "r2", "modifiedTime": "2026-11-02T00:00:00Z", "lastModifyingUser": {"emailAddress": "aruzhan@astanait.edu.kz"}},
                {"id": "r3", "modifiedTime": "2026-11-03T00:00:00Z", "lastModifyingUser": {"emailAddress": "timur@astanait.edu.kz"}}]

    def revision_text(self, fid, rid):
        return self.texts[rid]


def test_collect_and_indicators_end_to_end(client, world):
    app.dependency_overrides[get_github_client] = lambda: FakeGH()
    app.dependency_overrides[get_drive_client] = lambda: FakeDrive()
    s1, s2 = world["s1"]["id"], world["s2"]["id"]
    for uid, h, gh, mail in ((s1, world["h1"], "aruzhan-s", "aruzhan@astanait.edu.kz"),
                             (s2, world["h2"], "timur-k", "timur@astanait.edu.kz")):
        assert client.post(f"/users/{uid}/identities", headers=h,
                           json={"provider": "github", "external_id": gh}).status_code == 201
        client.post(f"/users/{uid}/identities", headers=h, json={"provider": "google", "external_id": mail})
    p = client.post("/projects", headers=world["teacher"], json={
        "title": "Team 3 diploma", "github_repo": "team3/app", "gdoc_ids": ["doc1"],
        "member_ids": [s1, s2]}).json()
    r = client.post(f"/projects/{p['id']}/collect/github", headers=world["teacher"]).json()
    assert r["unmatched_authors"] == ["outsider"]   # not a member -> not stored
    assert r["inserted"] == 8                        # 2 commits + 2 reviews + 2 comments + 2 issues
    r2 = client.post(f"/projects/{p['id']}/collect/github", headers=world["teacher"]).json()
    assert r2["inserted"] == 0                       # idempotent
    g = client.post(f"/projects/{p['id']}/collect/gdocs", headers=world["teacher"]).json()
    assert g["inserted"] == 3

    ind = client.get(f"/projects/{p['id']}/contribution", headers=world["teacher"]).json()
    by = {s["user_id"]: s for s in ind["students"]}
    assert set(ind["components_used"]) == {"code", "docs", "review", "tasks"}
    assert by[s1]["shares"]["code"] > 0.95           # Timur's formatting commit counts ~0
    assert by[s2]["shares"]["review"] == 1.0         # Aruzhan's self-review excluded
    assert by[s1]["shares"]["tasks"] == 0.75         # size:L = 3 vs 1
    assert abs(sum(s["combined_share"] for s in ind["students"]) - 1) < 1e-3
    pdf = client.get(f"/projects/{p['id']}/teacher-report.pdf", headers=world["teacher"])
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    # students cannot run collectors
    assert client.post(f"/projects/{p['id']}/collect/github", headers=world["h1"]).status_code == 403


def test_withdrawal_stops_collection_and_erases(client, world):
    app.dependency_overrides[get_github_client] = lambda: FakeGH()
    s1, s2 = world["s1"]["id"], world["s2"]["id"]
    client.post(f"/users/{s1}/identities", headers=world["h1"], json={"provider": "github", "external_id": "aruzhan-s"})
    client.post(f"/users/{s2}/identities", headers=world["h2"], json={"provider": "github", "external_id": "timur-k"})
    p = client.post("/projects", headers=world["teacher"], json={
        "title": "T", "github_repo": "team3/app", "member_ids": [s1, s2]}).json()
    client.post(f"/projects/{p['id']}/collect/github", headers=world["teacher"])
    cid = client.get("/privacy/consents", headers=world["h2"]).json()[0]["id"]
    w = client.post(f"/privacy/consents/{cid}/withdraw", headers=world["h2"]).json()
    assert w["erased"]["contribution"]["activity_events"] == 5  # 1 commit + 1 review + 1 comment + 1 issue + merge skipped
    exp = client.get("/privacy/me/export", headers=world["h2"]).json()
    assert exp["activity_events"] == 0 and exp["consents"][0]["withdrawn_at"]
    r = client.post(f"/projects/{p['id']}/collect/github", headers=world["teacher"]).json()
    assert r["skipped_no_consent"] > 0
