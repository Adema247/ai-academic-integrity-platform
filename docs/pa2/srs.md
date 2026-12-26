# Software requirements specification (SRS)

Team: Irsymova Alina (SE-2408), Darkhan Ademi (SE-2407). Supervisor: Tutkyshbayeva Shyryn Sarybayevna. Version: PA2, December 2026.

Requirement sources R1 to R8 are defined in [charter.md](../charter.md), Section 2. This document replaces `docs/requirements.md` (October 2026), whose scope was English only.

## 1. Purpose and users

The platform helps an instructor review student reports. It estimates how much of the text is human, AI-generated or AI-generated and then humanized, checks references and links, and shows contribution in team projects. It does not decide about misconduct. Users: instructor, student, administrator.

## 2. Scope change CR-01: three languages

| | |
|---|---|
| Baseline (PA1, Section 7) | English in the MVP, Russian exploratory, Kazakh future work |
| Change | English, Russian and Kazakh are all in the MVP |
| Reason | Reviewers of the first proposal asked for Russian and Kazakh; the feature code already accepts `en`, `ru`, `kk` |
| Risk | Little human Kazakh text is available. Public English-trained detectors flagged up to 81.4% of human Kazakh passages in a 2026 study (arXiv:2610.15870), so a threshold cannot be copied from English |
| Condition | Quality gate per language: a language gets a score only with its own threshold and published error rates. If the Kazakh test set has fewer than 100 human texts, the result is labelled exploratory |
| What gives way | Celery/Redis queue replaced by a simpler solution (ADR-04); Google Docs collector stays Could |
| Status | Confirmed, 26 December 2026 |

## 3. Functional requirements

Each line reads “The system shall …”. Priority: MoSCoW.

| ID | Requirement | Priority | Acceptance criterion | Test | Source | Status |
|---|---|---|---|---|---|---|
| FR-01 | accept reports as DOCX, PDF or a ZIP batch | Must | Valid files are accepted and mapped to a student; a corrupt or unsupported file gets a per-file error and does not stop the batch | T-01 | R6 | Done |
| FR-02 | extract text, references, links and DOIs | Must | On 20 or more reports, at least 90% of references match a hand-made key | T-02 | R6, R7 | Done, key pending |
| FR-03 | verify references in Crossref and OpenAlex | Must | Every reference gets one status: Verified, Partly matching, Mismatch, Not verified or Not checked; the word “fabricated” is never used | T-03 | R7 | In review |
| FR-04 | check links | Must | Each link is Reachable, Redirect, Broken or Not verified; private addresses are never requested | T-03 | R7 | In review |
| FR-05 | estimate the share of human, AI and AI + humanizer text | Must | Three shares that add up to 100% for a text of 80 words or more; below that “too short”; without a model, no score | T-04 | R2, R3 | In review, synthetic model |
| FR-06 | highlight suspicious segments and give reasons | Must | Every segment above the threshold is listed with its score and up to 3 plain-language reasons | T-04 | R1 | In review, synthetic model |
| FR-07 | support English, Russian and Kazakh (CR-01) | Must | Language is detected per report; each language has its own threshold and its own published error rates | T-12 | Feedback (d) | Partly |
| FR-08 | create one PDF report per student | Must | The PDF opens, shows estimate, evidence and limitation note, and prints Kazakh letters correctly | T-08 | R6 | Done |
| FR-09 | let an instructor review and release a report | Must | A report is a draft until an instructor releases it; the release is written to the audit log | T-09 | R2 | Done |
| FR-10 | show a student only their own released reports | Must | Another student’s or an unreleased report returns 404 | T-09 | R2, R5 | Done |
| FR-11 | let a student request a review | Should | The request is stored; the instructor’s decision and reason are visible to the student | T-11 | R4 | In review |
| FR-12 | authenticate users and enforce roles | Must | Student, instructor and admin rights are enforced on every endpoint | T-10 | R5 | Done |
| FR-13 | ask for consent for each purpose | Must | Upload and collection are refused without an active consent for that purpose | T-13 | R5 | Done |
| FR-14 | compute contribution indicators from GitHub | Should | Indicators, evidence and a limitation note for each consented member; re-running does not duplicate events | T-15 | R8 | Done, no live run |
| FR-15 | collect Google Docs revisions | Could | Words are credited to the revision author | T-16 | R8 | Done, no live run |
| FR-16 | create a teacher summary for a team | Should | One PDF per project with shares and evidence | T-08 | R8 | Done |
| FR-17 | support withdrawal, export and retention | Must | Withdrawal stops processing and erases the data of that purpose; expired data are purged daily | T-14 | R5 | Done |

## 4. Non-functional requirements

| ID | Quality | Measurable criterion | Test |
|---|---|---|---|
| NFR-01 | Usability | SUS ≥ 68 and ≥ 80% of tasks done without help, 3–5 instructors | T-20 |
| NFR-02 | Security | Passwords stored as PBKDF2 hashes; all data endpoints need a token; no secrets in the repository | T-10 |
| NFR-03 | Privacy | Consent before processing, storage on a server in Kazakhstan, pseudonyms in research data | T-13, T-14 |
| NFR-04 | Reliability | If Crossref, OpenAlex or the model is unavailable, the report still opens and says so | T-03, T-04 |
| NFR-05 | Performance | 20 reports of about 3,000 words analysed in ≤ 10 min; the page stays usable | T-17 |
| NFR-06 | Transparency | Every result page and PDF says that it is an estimate, not proof | T-08 |
| NFR-07 | Detection quality | Macro-F1 ≥ 0.80 EN, ≥ 0.75 RU, ≥ 0.70 KZ on the test split | T-19 |
| NFR-08 | Low false accusations | Actual FPR ≤ 2% per language and for non-native writers; detection drop after a humanizer ≤ 15 pp | T-19 |
| NFR-09 | Deployability | A clean clone starts with one documented command | T-18 |

The per-language targets in NFR-07 and NFR-08 are proposals. They are fixed with the supervisor before the experiments start (milestone M3).

## 5. Traceability to tests

| Test | What it checks | Type | Where | State on 26 Dec 2026 |
|---|---|---|---|---|
| T-01 | Upload validation | automated | test_zip_batch_and_bad_files, test_upload_requires_consent | exists, passes |
| T-02 | Extraction | automated + manual key | test_upload_parse_release_contest; answer key for 20 reports | unit test passes; key planned (WP-08) |
| T-03 | References and links | automated | test_references.py (4 tests) | passes; code in review (PR #5) |
| T-04 | AI-text estimate in a report | automated | test_analysis.py (6 tests) | passes; code in review (PR #5) |
| T-08 | PDF generation | automated | student and teacher PDF in test_api.py and test_contribution.py | exists, passes |
| T-09 | Release and visibility | automated | test_upload_parse_release_contest | exists, passes |
| T-10 | Role-based access | automated | test_roles_are_enforced | exists, passes |
| T-11 | Review request | automated | test_upload_parse_release_contest | exists, passes |
| T-12 | Language routing and per-language thresholds | automated | to be written with WP-03 / WP-07 | planned |
| T-13 | Consent | automated | test_upload_requires_consent, test_consent_version_must_match | exists, passes |
| T-14 | Withdrawal and retention | automated | test_withdrawal_stops_collection_and_erases, test_retention_purge | exists, passes |
| T-15 | GitHub collector and indicators | automated, recorded answers | test_contribution.py | exists, passes; live run planned (WP-12) |
| T-16 | Google Docs collector | automated, recorded answers | test_gdocs_diff_counts_words, test_collect_and_indicators_end_to_end | exists, passes; live run planned (WP-12) |
| T-17 | Batch timing | script | evaluation/bench_detector.py; full batch with references in WP-09 | detector part measured; full batch planned |
| T-18 | Clean-clone start | manual checklist | docker compose up --build on a second computer | planned (WP-14) |
| T-19 | Detector evaluation | script | python -m aip_ml.evaluate on frozen splits | planned (WP-07) |
| T-20 | Usability study | manual | docs/teacher-report-and-usability.md, evaluation/sus.py | planned (WP-15) |

Numbers T-05 to T-07 are not used in this specification.

## 6. Out of scope

Plagiarism search, detection of AI-generated source code, judging whether a source supports a claim, proctoring, automatic grades or sanctions, Moodle integration.

## 7. Standards and national requirements

The team checked which guidance is useful for a two-person student project. We do not claim conformance.

| Source | What we apply | Where | What we leave out and why |
|---|---|---|---|
| ISO/IEC/IEEE 29148:2018 | Characteristics of a good requirement (necessary, unambiguous, singular, verifiable); unique IDs; source, priority and verification method for each requirement | Sections 3 to 5 | Separate stakeholder and system specifications: one product, two authors. The 2018 edition is marked “to be revised” on iso.org, so the edition is stated explicitly |
| ISO/IEC/IEEE 42010:2022 | Stakeholders and concerns, viewpoints, one view per concern, recorded decisions and rationale | architecture.md, adr/ | Formal architecture framework and description language: too heavy for this size |
| Law of RK No. 94-V “On Personal Data and Their Protection” | Consent, purpose limitation, withdrawal, storage in Kazakhstan, retention | FR-13, FR-17, NFR-03; docs/privacy-rk-law.md | Operator duties of the university (responsible person, notification): to be agreed with AITU |
| Law of RK No. 230-VIII “On Artificial Intelligence” | Transparency and explainability (Art. 4, 7), human autonomy in decisions (Art. 9), informing users that AI is used (Art. 21) | FR-06, FR-09, FR-11, NFR-06 | Machine-readable marking of synthetic content: the platform does not generate content for users |

The applicability of the two laws still has to be confirmed with the supervisor and the university.
