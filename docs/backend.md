# Backend: API, database, roles and collectors (AIP-5)

Owner: Irsymova Alina. Code: `backend/`. Status (08.12.2026): implemented, 16 automated tests pass on PostgreSQL 16 and SQLite.

## 1. Responsibilities

The backend is the single entry point for the web interface. It:

- authenticates users with JWT and enforces three roles: student, instructor, admin (FR-12, NFR-02);
- accepts student reports as DOCX, PDF or ZIP batches, maps files to students and extracts text, references, links, DOIs, figure and table captions and tables (FR-01, FR-02);
- stores draft reports, lets the instructor release them, records delivery and accepts student contests (FR-09 to FR-11);
- collects GitHub and Google Docs activity for group projects and computes contribution indicators (AIP-5, AIP-6);
- records consent per purpose, exports a person's data, erases data after withdrawal and runs a retention job (AIP-7);
- writes an audit log of every sensitive action.

The inference service (Ademi) and the report checkers plug into the `payload` of draft text reports; the backend does not depend on the model internals.

## 2. Technology

| Layer | Choice | Note |
|---|---|---|
| API | FastAPI 0.115+, Pydantic 2 | OpenAPI contract at `/docs` and in `backend/openapi.json` |
| ORM / DB | SQLAlchemy 2, PostgreSQL 16 (JSONB) | SQLite is used only in tests |
| Auth | PyJWT (HS256), PBKDF2-SHA256 password hashes (390 000 iterations) | secrets from environment only |
| Parsing | python-docx, PyMuPDF | scanned PDFs rejected (scope 6.4) |
| PDF | reportlab + DejaVu Sans | Cyrillic and Kazakh letters render correctly |
| Collectors | httpx; GitHub REST v3; Google Drive API v3 | read-only tokens |
| Deployment | Docker Compose: `db`, `api`, `retention` | host inside Kazakhstan for real data |

## 3. Data model

![ER diagram](../diagrams/erd.png)

Design decisions:

- **One `reports` table for two kinds** (`text`, `contribution`) with a JSONB `payload`, so new checkers do not need migrations.
- **`activity_events.external_key` is unique** (commit SHA, review id, revision id). Re-running a collector is idempotent.
- **Uploaded files are stored under their SHA-256 name**, without the student's name on disk.
- **Consents are versioned and per purpose**; a new consent text version requires a new signature.

## 4. API

| Method and path | Role | Purpose |
|---|---|---|
| `POST /auth/register`, `POST /auth/login`, `GET /auth/me` | any | accounts; the first account of an empty installation becomes admin |
| `GET/POST /users`, `PATCH /users/{id}/role`, `POST /users/{id}/deactivate` | staff / admin | user management |
| `POST /users/{id}/identities` | owner or staff | link GitHub login / Google e-mail |
| `GET/POST /projects`, `GET /projects/{id}` | staff; students see own | group projects |
| `POST /submissions` | staff | upload DOCX/PDF/ZIP; per-file result: accepted / rejected / unassigned |
| `GET /reports`, `GET /reports/{id}` | staff; students only own released | reports |
| `POST /reports/{id}/release` | staff | release and deliver |
| `GET /reports/{id}/pdf` | staff; student own released | student PDF |
| `POST /reports/{id}/contest`, `GET /contests`, `POST /contests/{id}/decide` | student / staff | review requests |
| `POST /projects/{id}/collect/github`, `POST /projects/{id}/collect/gdocs` | staff | collectors |
| `GET /projects/{id}/contribution` | staff | indicators (draft reports) |
| `GET /projects/{id}/teacher-report.pdf` | staff | teacher report (AIP-8) |
| `GET /privacy/purposes`, `GET/POST /privacy/consents`, `POST /privacy/consents/{id}/withdraw`, `GET /privacy/me/export` | any user | consent and subject rights |
| `POST /privacy/retention/run` | admin | retention job on demand |

A student who asks for another student's report, or for their own report before release, gets `404`, the same answer as for a report that does not exist. This avoids revealing that a report exists.

## 5. Collectors

![Collection flow](../diagrams/collection_sequence.png)

**GitHub.** For the repository registered on the project, the collector reads commits (with per-file statistics and patches, merge commits skipped), pull-request reviews, review comments and issues with assignees. It uses a fine-grained token with read-only access to Contents, Pull requests, Issues and Metadata, and stops with a clear error when the rate limit is reached.

**Google Docs.** The Docs API has no per-character authorship. The collector reads the Drive revision list (author and time of each revision) and the plain-text export of every revision, and credits words inserted between consecutive revisions to the author of the later revision. Drive merges old revisions over time, so edits by several people can collapse into one revision. This limitation is reported in the indicators documentation.

**Privacy filter.** An event is stored only if its author maps to a **member of this project** who has an **active consent for the purpose "contribution"**. Events of other people are discarded; only their login names are returned once to the instructor so that missing mappings can be fixed.

## 6. Running

```bash
cp .env.example .env              # set POSTGRES_PASSWORD, SECRET_KEY, PSEUDONYM_KEY, tokens
docker compose up --build         # API on http://localhost:8000/docs
# tests
cd backend && pip install -r requirements.txt && pytest -q
# against PostgreSQL:
TEST_DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/aip_test pytest -q
```

## 7. Test coverage (maps to section 9.2)

| Test | Covered by |
|---|---|
| T-01 upload validation (valid, corrupt, unsupported, ZIP) | `test_zip_batch_and_bad_files`, `test_upload_requires_consent` |
| T-02 extraction | `test_upload_parse_release_contest` (references, DOI, captions) |
| T-08 report generation | student PDF and teacher PDF are generated and start with `%PDF` |
| T-09 release and delivery | report hidden before release and from other students |
| T-10 role-based access | `test_roles_are_enforced` |
| T-11 review request | contest created, decided; other students cannot contest |
| Collectors and indicators | `test_collect_and_indicators_end_to_end` with recorded API answers |
| Consent withdrawal and retention | `test_withdrawal_stops_collection_and_erases`, `test_retention_purge` |

## 8. Open items

- Database migrations with Alembic (currently `create_all` at start-up).
- Task queue (Celery + Redis) for long batches; uploads are processed inside the request for now.
- Connecting Ademi's inference service: it fills `payload.analysis` of draft text reports.
- Real run of the collectors on the team repository with a token (the cloud environment used for development could not reach api.github.com).
