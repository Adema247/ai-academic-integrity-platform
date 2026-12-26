# AI-Based Platform for Academic Integrity Verification of Student Reports

Capstone Project (CP 2026), Astana IT University, 6B06102 Software Engineering.

| | |
|---|---|
| Team | Irsymova Alina (SE-2408), Darkhan Ademi (SE-2407) |
| Supervisor | Tutkyshbayeva Shyryn Sarybayevna |
| Project type | Team project (2 students), research-oriented |
| Task board | [YouTrack AIP](https://ademi247.youtrack.cloud/projects/AIP/agiles/204-1/current) |
| PA1 version | Git tag `pa1` |

## 1. Project overview

A web platform that accepts student reports as files (DOCX, PDF or ZIP batches) and produces an explainable, instructor-reviewed report for each student:

- a three-class estimate of the origin of the text: **human-written**, **AI-generated**, or **AI-generated and modified by a humanizer**, with highlighted fragments and explanations;
- verification of references and links (Crossref, OpenAlex, HTTP check);
- for team projects, **personal contribution indicators** from GitHub activity and Google Docs revision history.

The platform is a **decision-support tool**. It shows estimates with evidence and limitations and never makes disciplinary decisions. Reports reach students only after an instructor reviews and releases them, and students can contest them.

## 2. Problem statement

Generative AI makes fluent academic text cheap to produce, and humanizer tools rewrite it so that detectors miss it. Independent studies show that detectors lose most of their accuracy under paraphrasing, are unreliable on academic text, and flag non-native English writing as AI far more often than native writing. At AITU many students write in English as a second language, so a false accusation is a real risk. Instructors also check references by hand and judge individual contribution in team projects from commit counts, which are weak proxies.

**In one sentence:** instructors have no single, explainable and privacy-respecting tool that estimates whether a student report was written or humanized by AI, verifies its references, and shows individual contribution in team projects, while keeping the instructor, not the algorithm, as the decision maker.

AI detection results are estimates and must not be treated as definitive proof of academic misconduct.

Details: [docs/charter.md](docs/charter.md) (project charter) and [docs/literature-review.md](docs/literature-review.md) (related work and system comparison).

## 3. Main objectives

- Build and evaluate a three-class detector (encoder + stylometric XGBoost) against zero-shot baselines, including humanizer robustness and fairness to non-native writers (H1, H2).
- Verify references and links in uploaded reports.
- Compute contribution indicators from filtered code activity, reviews, tasks and document edits, validated against blind instructor rankings (H3).
- Deliver per-student and teacher PDF reports through a review, release and contest workflow.
- Protect personal data: consent per purpose, pseudonymisation, retention, self-hosted deployment (Law of RK No. 94-V).

Measurable objectives O1–O10 and success criteria SC1–SC9 are in [docs/charter.md](docs/charter.md).

## 4. Scope

**In scope**
- Student reports in English uploaded as DOCX or PDF, singly or as ZIP batches.
- Three-class estimate (human / AI / AI after humanizer) with explanations.
- Reference and link verification.
- Contribution indicators from GitHub and Google Docs for team projects (with consent).
- Per-student and teacher PDF reports; review, release and contest workflow.
- Consent, pseudonymisation and retention; Docker deployment.
- Russian texts as an exploratory evaluation subset.

**Out of scope**
- Internet plagiarism (similarity) search.
- AI detection in source code.
- Judging whether a source supports a claim.
- Biometrics, proctoring, video monitoring.
- Automatic disciplinary decisions or grades.
- LMS (Moodle) plug-ins; full Kazakh-language model (future work).

Language scope: the platform accepts English, Russian and Kazakh reports, and the current detector is trained on a synthetic corpus in all three languages. Training on real texts started with English (PA1 plan); the final language scope is to be confirmed with the supervisor.

## 5. Technologies

| Area | Choice |
|---|---|
| Backend | Python, FastAPI, Pydantic 2 |
| Database | PostgreSQL 16 (JSONB) |
| Components | REST/JSON + task queue for batches and external lookups |
| ML | Multilingual encoder (XLM-R / mDeBERTa-v3) + stylometric XGBoost; SHAP explanations; Binoculars and Fast-DetectGPT as baselines |
| Parsing | python-docx, PyMuPDF |
| References | Crossref API, OpenAlex API, HTTP link check |
| Frontend | React + Vite (`frontend/`, working skeleton); the earlier static prototype is in `prototype/` |
| Deployment | Docker Compose, server in Kazakhstan for real data |

Justification of each choice: section 6 of the PA1 report and [docs/architecture.md](docs/architecture.md).

## 6. Team and responsibilities

**Irsymova Alina (SE-2408)**
- Backend API, PostgreSQL, authentication, roles, consent and privacy module.
- Upload and parsing of DOCX / PDF / ZIP; reference and link checker.
- GitHub and Google Docs collectors, contribution indicators, H3 study.
- PDF reports (student and teacher), delivery, Docker deployment.

**Darkhan Ademi (SE-2407)**
- Corpus pipeline, detectors, robustness and fairness evaluation (H1, H2), SHAP explanations.
- Inference service, web interface, review and contest workflow.

**Both:** requirements, literature review, module contracts, usability study (SUS), pilot and final evaluation.

Individual contribution is traceable through commits, pull requests, reviews and YouTrack tasks AIP-1…AIP-9.

## 7. Repository structure

| Path | Content |
|---|---|
| `backend/` | FastAPI backend: API, roles, consent, parsing, collectors, contribution indicators, PDF reports; tests in `backend/tests/` |
| `ml/` | Corpus pipeline, detectors, evaluation (H1, H2), SHAP; see [ml/README.md](ml/README.md) |
| `evaluation/` | H3 Kendall τ analysis, SUS script; `SYNTHETIC_*` files are invented demo data, not results |
| `frontend/` | React web interface: upload, report with flagged fragments, reference checks, release, student view |
| `prototype/` | Static UI prototype |
| `templates/` | Consent forms (EN/RU), blind rating form for H3 |
| `diagrams/` | ER diagram, collection sequence, consent lifecycle |
| `docs/` | Charter, literature review, AI log, requirements, architecture, backend, ML pipeline, privacy, risks, testing plan |

## 8. Current status (December 2026, PA1)

Already in the repository: backend with roles, consent and retention; parsing, collectors, contribution indicators and teacher PDF report (Alina); corpus pipeline, detector code and SHAP explanations (Ademi). Since PA1: reference and link checker (Crossref, OpenAlex, HTTP) and the connection of the detector to upload: each report gets a segment-level human / AI / AI + humanizer estimate with highlighted fragments. A working React skeleton covers upload → analysis → review → release → student view. Still to do: corpus collection and real model training, reference checker evaluation, UI design and contribution screens, instructor interviews, H3 data collection, usability sessions and the pilot.

## 9. Setup and usage

**Quick local run (Windows, macOS, Linux; no Docker):** install Python 3.12+, then double-click `start.bat` (Windows) or run `./start.sh`. It installs the libraries on first start, opens http://localhost:8000 and creates demo accounts (`teacher@demo.local` / `demo12345`). Sample reports in EN/RU/KZ are in `samples/`. The detector file `models/detector.joblib` is produced by `python ml/scripts/train_synthetic.py --out ml/runs/synthetic_v1 --model-out models/detector.joblib` (synthetic data, see [docs/detector-results-synthetic.md](docs/detector-results-synthetic.md)).

**Docker (pilot server):**

Requirements: Docker with Docker Compose.

```bash
cp .env.example .env        # fill in POSTGRES_PASSWORD, SECRET_KEY, PSEUDONYM_KEY
docker compose up --build   # starts db, api and the retention job
```

The API runs at http://localhost:8000, with the OpenAPI documentation at http://localhost:8000/docs (contract also in `backend/openapi.json`).

Backend tests:

```bash
cd backend && pip install -r requirements.txt && pytest -q
```

Web interface: `cd frontend && npm install && npm run dev` (http://localhost:5173), see [frontend/README.md](frontend/README.md).

ML pipeline: see [ml/README.md](ml/README.md).

Never commit `.env`, tokens or real student data.

## 10. Ethics and limitations

Detection results can contain false positives and false negatives; the operating threshold is set at a low false-positive rate and errors are reported separately for native and non-native writers. Contribution indicators can be incomplete when external activity data is unavailable. A reference that is not found is reported as "not verified", never as "fabricated". All results must be interpreted by a human reviewer together with other evidence.

## 11. Documentation

- [docs/charter.md](docs/charter.md): project charter (problem, aim, objectives, roles, scope, success criteria)
- [docs/literature-review.md](docs/literature-review.md): literature review, research gap, system comparison
- [docs/evidence/survey.md](docs/evidence/survey.md): user questionnaire results
- [docs/ai-log.md](docs/ai-log.md): use of AI tools
- [docs/requirements.md](docs/requirements.md), [docs/architecture.md](docs/architecture.md), [docs/backend.md](docs/backend.md), [docs/ml-pipeline.md](docs/ml-pipeline.md), [docs/privacy-rk-law.md](docs/privacy-rk-law.md), [docs/risk-register.md](docs/risk-register.md), [docs/testing-plan.md](docs/testing-plan.md)
