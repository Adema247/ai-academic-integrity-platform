# Pre-defense 2: Alina's tasks — what is in this change

| Task | Status | Where |
|---|---|---|
| AIP-1 own documentation sections (15 sources, system comparison, diagrams) | done, needs team review | `docs/literature-contribution.md`, `diagrams/*.dot/png` |
| AIP-5 backend FastAPI + PostgreSQL, roles, GitHub and Google Docs collectors | done, 16 tests pass on PostgreSQL 16 | `backend/`, `docs/backend.md`, `docker-compose.yml`, `.env.example` |
| AIP-7 privacy and the Law of RK on personal data | implemented in code + section; legal points need the supervisor / university | `docs/privacy-rk-law.md`, `templates/consent_*.md`, `backend/app/services/privacy.py` |
| AIP-6 + H3 contribution indicators vs blind assessment, Kendall's tau | indicators + analysis script done; data collection with instructors to do | `docs/contribution-indicators.md`, `evaluation/h3_kendall.py`, `templates/h3_blind_rating_form.csv` |
| AIP-8 teacher report + usability (with Ademi) | PDF report + protocol + SUS script done; sessions to do | `docs/teacher-report-and-usability.md`, `evaluation/sus.py`, `evaluation/examples/SAMPLE_teacher_report.pdf` |

Files named `SYNTHETIC_*` contain invented data that only show the scripts work. They are not results.
`Pre-defense2_Alina_sections.docx` is the same documentation as one Word file for merging into the team document.

