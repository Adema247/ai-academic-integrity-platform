# Architecture description

Team: Irsymova Alina (SE-2408), Darkhan Ademi (SE-2407). Supervisor: Tutkyshbayeva Shyryn Sarybayevna. Version: PA2, December 2026.

Sources: `diagrams/pa2/*.puml` (PlantUML). Export: `java -jar plantuml.jar -tpng diagrams/pa2/*.puml`.

| Stakeholder | Concern | View |
|---|---|---|
| Instructor, student | What can I do, who decides? | Use case, report states |
| Developers | Which module does what, how do they talk? | Component, sequence, ER |
| University, supervisor | Which data leave the system, where are they stored? | Context, deployment |

## 1. System context

![Context](../../diagrams/pa2/context.png)

- **Purpose:** shows the border of the system and what crosses it.
- **Elements:** three user roles; bibliographic services, activity sources, mail server.
- **Alternative:** sending report text to a commercial detector. Rejected: texts would leave Kazakhstan and results could not be explained. For the checks only reference entries and links leave the system, never the report text.
- **Implementation:** `services/references.py`, `services/collectors/`, `services/notify.py`.

## 2. Use cases

![Use cases](../../diagrams/pa2/usecase.png)

- **Purpose:** connects roles to requirements.
- **Alternative:** students check their own text before submission. Rejected for now: it would turn the platform into a tool for tuning humanized text.
- **Implementation:** `routers/*.py`, `frontend/src/App.jsx`. UC4 has an API but no screen yet (WP-11).

## 3. Components (draft)

![Components](../../diagrams/pa2/component.png)

- **Purpose:** shows modules and dependencies inside the API container.
- **Key point:** the backend knows only `predict_proba(texts, langs)`, so a model can be replaced without changing the API (ADR-01).
- **Alternative:** a separate inference service. Kept as a later step if a GPU model is needed online.
- **Draft parts:** the encoder in `ml/` has code but is not trained; the running system combines stylometry + XGBoost with an n-gram model.

## 4. Upload-to-release sequence

![Sequence](../../diagrams/pa2/sequence.png)

- **Purpose:** the main scenario with its error branches.
- **Alternative:** analysis inside the request. Rejected: external lookups can take minutes (NFR-05).
- **Implementation:** `routers/submissions.py`, `services/analysis.py`, `routers/reports.py`. Tests T-01, T-04, T-09.

## 5. Report states

![States](../../diagrams/pa2/report_state.png)

- **Implementation:** `Report.status` stores `draft` and `released`; “pending” is `payload.analysis`; “under review” is an open row in `contests`.

## 6. Deployment

![Deployment](../../diagrams/pa2/deployment.png)

- **Purpose:** shows where personal data are stored.
- **Alternative:** Kubernetes or a foreign PaaS. Rejected: more administration, and data would be stored outside Kazakhstan.
- **Implementation:** `docker-compose.yml`. The TLS proxy is planned (WP-13).

## 7. Data model

![ER](../../diagrams/erd.png)

- **Source:** `diagrams/erd.dot`; code: `backend/app/models.py`.
- **Alternative:** a table per kind of check. Rejected in ADR-05.
