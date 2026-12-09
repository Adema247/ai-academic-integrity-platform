# Privacy and the Law of the Republic of Kazakhstan on personal data (AIP-7)

Owner: Irsymova Alina. Status: draft for review by the supervisor and the university's lawyer / personal-data officer. This section is an engineering analysis, not legal advice.

## 1. Legal basis

| Act | What matters for the platform |
|---|---|
| Law of RK No. 94-V of 21 May 2013 "On personal data and their protection" (as amended, incl. Laws No. 231-VIII of 17.11.2025 and No. 326-VIII of 24.06.2026) | consent, purpose limitation, minimisation, storage in Kazakhstan, destruction, subject rights, operator duties |
| Law of RK "On artificial intelligence" (signed 17.11.2025, in force after 60 days) | human priority and autonomy, transparency and explainability, accountability, data protection |
| Internal AITU rules on academic integrity and research ethics | who may decide on misconduct; ethics approval of the pilot (to be confirmed) |

## 2. Personal data processed

| Data | Source | Purpose | Category |
|---|---|---|---|
| Name, university e-mail, role | registration | accounts, delivery of reports | identifying |
| Uploaded reports (text, references, figures) | instructor upload | text analysis and report checks | personal data of the author |
| GitHub login, commits, reviews, issues | GitHub API | contribution indicators | personal data (activity) |
| Google account e-mail, document revisions | Drive API | contribution indicators | personal data (activity) |
| Analysis results, contests, decisions | platform | review workflow | personal data, may affect the student |
| Audit log | platform | security and accountability | technical |

The platform does **not** collect IIN, passport data, biometric data, health data, phone numbers or location. The amended art. 6 lists the IIN and facial images among identifiers; none of them are needed, and `scrub_text` removes IINs, phone numbers and e-mails from texts that go into the research dataset.

## 3. Requirements of the law and how they are implemented

| Requirement (Law No. 94-V) | Implementation | Where |
|---|---|---|
| Processing only with consent of the subject (art. 7 p.1) | upload and collection are refused without an active consent for the specific purpose | `privacy.has_consent`, `submissions._ingest`, `collectors._save_events` |
| Consent may be given electronically if receipt can be confirmed (art. 8 p.1) | consent stored with version, time, purposes; audit record | table `consents`, `audit_log` |
| Content of consent: operator, subject, period, transfer to third parties, cross-border transfer, data list (art. 8 p.4) | consent text template lists all items | `templates/consent_ru.md`, `templates/consent_en.md` |
| Consent valid no longer than needed for the purpose (art. 8 p.5) | `valid_until` = retention period; expired consent = no consent | `routers/privacy.give_consent` |
| Withdrawal: stop processing within 15 working days (art. 8 p.7) | processing stops at once; data of the withdrawn purpose are erased at once | `POST /privacy/consents/{id}/withdraw`, `erase_purpose_data` |
| Specific, predefined, lawful purposes (art. 7 p.8) | three named purposes: `text_analysis`, `contribution`, `research_dataset` | `privacy.PURPOSES` |
| No excessive data (art. 7 p.9) | only project members' events stored; non-members discarded; patches truncated; no IIN/phone | `collectors._save_events`, `scrub_text` |
| Storage in a database located in Kazakhstan (art. 12 p.2) | self-hosted Docker deployment on a university or Kazakhstan-based server; GitHub/Google data are copied into this database | `docker-compose.yml`, deployment note below |
| Destruction when the storage period ends or the purpose is achieved (art. 12, art. 18) | daily retention job deletes uploads, activity and old audit records | `jobs/retention.py`, `purge_expired` |
| Subject's right to know, correct, block, destroy, withdraw (art. 24) | data export endpoint; withdrawal endpoint; correction and deletion by admin on request | `GET /privacy/me/export` |
| Objection to a decision based only on automated processing, reviewed within 3 working days (art. 19-1) | no automatic decisions; every report is reviewed and released by an instructor; contest workflow | `reports.release`, `contests` |
| Responsible person for personal data (art. 25 p.10) | to be appointed by the university (operator), not by the students | see section 6 |
| Masking and hashing as protection methods; definitions of anonymisation (amendments of 24.06.2026) | keyed HMAC pseudonyms for datasets and exports; masked e-mails in logs | `privacy.pseudonym`, `mask_email` |
| Notification of the authorised body about processing (art. 10-1, from the 2026 amendments) | applies to large operators (500 000+ subjects, art. 25-1); a university pilot is a small operator. To be confirmed by the university | — |

## 4. Consent

Three purposes are offered separately, so a student can, for example, allow the analysis of a report but not its use in the research dataset:

1. `text_analysis` - analysis of the student's uploaded reports (AI-text estimate and report checks);
2. `contribution` - collection of GitHub and Google Docs activity in group projects to compute contribution indicators;
3. `research_dataset` - use of the student's depersonalised texts in the diploma dataset and evaluation.

Consent is given in the platform by ticking each purpose after reading the current text (version `CONSENT_VERSION`). For the pilot, a paper or Google Forms consent with the same text is acceptable if it is stored with the date. Templates: `templates/consent_ru.md`, `templates/consent_en.md`. A Kazakh version is still needed and must be checked by a native speaker.

![Consent lifecycle](../diagrams/consent_lifecycle.png)

## 5. Anonymisation and pseudonymisation

| Use | Method |
|---|---|
| Research dataset (AIP-2) | texts passed through `scrub_text` (e-mails, phones, IIN, known names replaced by tags); author replaced by `pseudonym(user_id)` = HMAC-SHA256 with a separate key `PSEUDONYM_KEY`; key kept only on the server |
| Blind assessment for H3 | instructors see members as "Member A/B/C" and repository / document links; no system output |
| Logs | e-mails masked (`a***@astanait.edu.kz`) |
| Published thesis and slides | only aggregated results; examples with invented names |

Pseudonymised data are still personal data while the key exists. Data become anonymous only after the key is destroyed, which is planned after the final defence.

## 6. Retention periods (proposal, to be approved by the supervisor)

| Data | Period | Reason |
|---|---|---|
| Uploaded files and text reports | 365 days after upload, or until the end of the course appeal period if shorter | purpose achieved after grading and appeals |
| GitHub / Google activity events | 365 days after collection | same |
| Contests and decisions | as long as the related report | evidence for the decision |
| Audit log | 3 years | security investigations |
| Pseudonymised research dataset | until the diploma defence + 1 year, then the pseudonym key is destroyed | reproducibility of the thesis |
| Survey and usability answers | until the defence; stored without names | research |

All periods are environment variables (`RETENTION_*`) and can be changed without code changes.

## 7. Security measures

Role-based access on every endpoint; students see only their own released reports (404 for everything else); passwords hashed with PBKDF2; JWT with expiry; secrets only in `.env` (never committed, `.env.example` in the repository); files stored by hash; audit log of uploads, releases, downloads, collections, consents and exports; read-only external tokens; HTTPS in front of the API in deployment.

**Incident procedure.** If unauthorised access is suspected: revoke tokens and rotate `SECRET_KEY`, preserve the audit log, inform the supervisor and the university's responsible person on the same day so that the university as operator can notify the authorised body without delay, as required by art. 25, and inform affected students.

## 8. What the team cannot decide alone

- Who is the **operator** of the data in the pilot: the university (recommended) or the students. The operator's name and BIN must appear in the consent text.
- Whether the pilot needs approval of the university's **ethics committee**.
- Whether instructors may use the contribution indicators in grading at all, or only for formative feedback in the pilot.
- Which **server** in Kazakhstan hosts the pilot.

## Sources

- Law of RK No. 94-V "On personal data and their protection", text as of 18.01.2026 (Paragraph information system, PDF published by ENPF).
- Commentary on Law No. 326-VIII of 24.06.2026 (zakon.kz, 26.06.2026).
- Ministry of Artificial Intelligence and Digital Development: announcement that the Law "On artificial intelligence" entered into force.
