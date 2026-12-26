# AI tools log

Team: Irsymova Alina (SE-2408), Darkhan Ademi (SE-2407).

This log records which AI tools the team used, for what, and how the output was checked. It follows the AI Use Statement in section 9 of the PA1 report. AI tools are used as assistants; the team is responsible for every part of the work and can explain it.

## 1. Rules the team follows

- AI output is a draft. A team member reviews, edits and accepts it before it goes into a report or the repository.
- All numbers, survey data and experiment results come from the team's own work or from the cited publications, never from an AI tool.
- Every cited source is checked by hand: the DOI or URL must resolve and the summary must match the source. Sources that cannot be verified are dropped.
- No real student data, personal data, tokens or passwords are given to AI tools.

## 2. Log

| Date | Tool | Who | Purpose | Output used in | How it was checked |
|---|---|---|---|---|---|
| Dec 2026 | Claude (Anthropic) | Alina, Ademi | Restructuring the team's pre-defence documents and repository materials into the PA1 format; language editing; drafting tables | PA1 report, sections 1–9 | Reviewed and edited by the team |
| Dec 2026 | Claude (Anthropic) | Alina | Checking that reference URLs and DOIs resolve | PA1 report, references | Each link opened; one source that could not be verified was dropped |
| Dec 2026 | Claude (Anthropic) | Alina | Converting the PA1 report into repository documents (`README.md`, `docs/charter.md`, `docs/literature-review.md`, `docs/evidence/survey.md`, this log) | Repository, tag `pa1` | Content taken from the reviewed PA1 report; reviewed by the team in the pull request |
| Dec 2026 | Claude (Anthropic) | Alina | Drafting the reference and link checker, the connection of the detector to report upload (segment-level estimate, flagged fragments) and their tests | `backend/app/services/references.py`, `detection.py`, `analysis.py`, `backend/tests/test_references.py`, `test_analysis.py` | 26 backend tests pass; end-to-end run with the toy model; review by Alina pending |
| Dec 2026 | Claude (Anthropic) | Alina | Drafting the React web-interface skeleton (sign-in, upload, report page, release, student view with consent and review request) | `frontend/` | Built with Vite; checked end to end in a browser against the backend with the toy model |
| Dec 2026 | Claude (Anthropic) | Alina | Synthetic EN/RU/KK corpus generator with three simulated humanizers, n-gram + stylometric ensemble detector, local one-click run (SQLite, demo accounts, served web interface), parsing fixes | `ml/aip_ml/synth*.py`, `ml/aip_ml/models/{char_lr,ensemble}.py`, `ml/scripts/train_synthetic.py`, `run_local.py`, `start.bat` | Tests pass; full flow checked in a browser from the packaged zip; review by Alina pending |
| _to add_ | _other tools, e.g. ChatGPT, GitHub Copilot_ | | | | |

## 3. Key prompts

Short descriptions of the main requests. Add the exact prompt text when it is useful for reproducing the work.

1. "Restructure our pre-defence documents and repository into the PA1 template: project charter, evidence of relevance, literature review, system comparison, technology comparison, scope and success criteria."
2. "Check that each reference resolves at its DOI or URL and list the ones that do not."
3. "Turn the PA1 report into README.md, docs/charter.md, docs/literature-review.md and docs/ai-log.md for the repository, in English, keeping the existing README content that is still accurate."
4. "Add a reference checker (Crossref, OpenAlex, HTTP links) and connect the detector from ml/ to report upload so that each uploaded report gets a human / AI / AI + humanizer estimate with highlighted fragments; never invent a score when no model is configured."
