# Project charter: AI-Based Platform for Academic Integrity Verification of Student Reports

Team: Irsymova Alina (SE-2408), Darkhan Ademi (SE-2407). Supervisor: Tutkyshbayeva Shyryn Sarybayevna.
Source: PA1 report "Problem Definition and Related Work", December 2026 (repository tag `pa1`).

> Numbers in square brackets refer to the reference list in [literature-review.md](literature-review.md#references).

## 1. Project proposal

### 1.1 Title

- EN: AI-based platform for academic integrity verification of student reports
- RU: Платформа проверки академической честности студенческих отчётов на основе искусственного интеллекта
- KZ: Студенттік есептердің академиялық адалдығын жасанды интеллект негізінде тексеру платформасы

### 1.2 Problem statement

Generative AI makes fluent academic text cheap to produce, and so-called humanizer tools rewrite that text so that detectors miss it. Independent studies show that detectors lose most of their accuracy under paraphrasing [1], under prompts built to evade them [2], and under detector-guided paraphrasing, which reduced the true-positive rate of Fast-DetectGPT at 1% false-positive rate (FPR) by 98.96% [3]. Detectors also err in ways that matter in education: tested tools were found neither accurate nor reliable [4], Turnitin and Originality.ai reached accuracy of only 0.61 and 0.69 on academic texts [5], and GPT detectors flagged non-native English writing as AI-generated far more often than native writing [6]. At Astana IT University (AITU) many students write in English as a second language, so a false accusation is a real risk.

Detection of AI prose is only part of reviewing a student report. A report also contains references and links that can be fabricated, and in team projects the instructor must judge who did which part of the work. Today instructors check references by hand, report by report, and estimate individual contribution from commit counts or from conversations, although commit counts and lines of code are weak proxies for contribution [7], [8]. Our user survey ([evidence/survey.md](evidence/survey.md)) supports this picture: 7 of 8 respondents say AI is used often or almost always for academic texts, 5 of 8 have seen or used humanizers, and average trust in detectors is only 3.1 out of 5.

Problem in one sentence: instructors have no single, explainable and privacy-respecting tool that estimates whether a student report was written or humanized by AI, verifies its references, and shows individual contribution in team projects, while keeping the instructor, not the algorithm, as the decision maker.

### 1.3 Stakeholders and target users

| Stakeholder | Role | Need / interest |
|---|---|---|
| Instructors and supervisors | Primary users | Upload a batch of reports and get one report per student: AI-text estimate with evidence, reference and link checks, contribution indicators for team projects; review before anything reaches students |
| Students | Secondary users, data subjects | A transparent report they can understand and contest; fair treatment of non-native writers; protection of their personal data |
| Academic integrity office / programme leaders | Process owners | Reproducible, auditable process; no automatic disciplinary decisions |

### 1.4 Aim

To design, implement and evaluate, within the 10 weeks of the capstone course, a web platform that accepts student reports as files and produces an explainable, instructor-reviewed report for each student: a three-class estimate of AI origin of the text (human, AI-generated, AI-generated and humanized), verification of references and links, and, for team projects, contribution indicators from GitHub and Google Docs activity.

### 1.5 Objectives (measurable)

| ID | Objective | Measure of completion | Owner | Week |
|---|---|---|---|---|
| O1 | Fix requirements, module contracts and evaluation protocol | Requirements with acceptance criteria and OpenAPI contract in docs/; H1–H3 thresholds signed off by the supervisor | Both | 2–3 |
| O2 | Implement backend: REST API, PostgreSQL, JWT authentication, roles (student, instructor, admin), consent management | All endpoints in OpenAPI; automated tests for roles, consent and privacy pass in CI | Alina | 2–5 |
| O3 | Implement upload and parsing of DOCX, PDF and ZIP batches (text, references, links) | Test set of ≥ 20 reports parsed; extraction summary matches a hand-made answer key for ≥ 90% of references | Alina | 3–5 |
| O4 | Build a versioned labelled corpus: human / AI / AI+humanizer, with a held-out generator and humanizer | ≥ 300 texts per class for English with data card and leakage check; Russian texts as an exploratory subset | Ademi (data collection with Alina) | 2–6 |
| O5 | Train and evaluate the three-class detector against baselines | Evaluation report with macro-F1, TPR at 1% FPR, ECE, FPR native vs non-native (H1, H2) | Ademi | 4–8 |
| O6 | Implement reference and link verification (Crossref, OpenAlex, HTTP) | On a seeded test set of ≥ 100 references: statuses match the answer key (Section 6.3, SC5) | Alina | 5–7 |
| O7 | Implement GitHub and Google Docs collectors and contribution indicators | Indicators computed for ≥ 10 real team projects with consent; H3 analysis run | Alina | 4–9 |
| O8 | Implement web UI: batch upload, per-student report with highlighted fragments, review, release, contest | Usability test with 3–5 instructors, SUS reported | Ademi | 5–9 |
| O9 | Per-student and teacher PDF reports, Docker deployment, data protection | docker compose up starts the system from a clean clone; reports pass the release tests | Alina | 6–9 |
| O10 | Pilot and final evaluation | Evaluation report with results for SC1–SC8 and limitations | Both | 9–10 |

### 1.6 Team and responsibilities

| Work area | Responsible |
|---|---|
| Requirements, literature review, module contracts, pilot and final evaluation | Alina and Ademi |
| Backend API, PostgreSQL, authentication, roles, consent and privacy module | Alina |
| Upload and parsing of DOCX / PDF / ZIP; reference and link checker | Alina |
| GitHub and Google Docs collectors, contribution indicators, H3 study | Alina |
| PDF reports (student and teacher), delivery, Docker deployment | Alina |
| Corpus pipeline, detectors, robustness and fairness evaluation (H1, H2), SHAP explanations | Ademi |
| Inference service, web interface, review and contest workflow | Ademi |
| Usability study (SUS) | Alina (protocol, analysis) and Ademi (interface) |

Already in the repository at the start of the course: backend with roles, consent and retention (Alina); parsing, collectors, contribution indicators and teacher PDF report (Alina); corpus pipeline, detector code and SHAP explanations (Ademi). Individual contribution is traceable through commits, pull requests, reviews and YouTrack tasks AIP-1…AIP-9.

## 2. Requirements derived from the evidence

Evidence behind each requirement: [evidence/survey.md](evidence/survey.md).

Table 2.1. Requirements traced to evidence

| ID | Evidence | Requirement | Objective |
|---|---|---|---|
| R1 | 8 of 8 want an explanation | Every flagged fragment and every failed check has a human-readable explanation and its evidence | O5, O6, O8 |
| R2 | 6 of 8 fear the system as the only basis; 4 of 8 want a probability | Results shown as estimates with uncertainty, labelled decision support; reports reach students only after instructor release | O8, O9 |
| R3 | 5 of 8 fear wrongful accusation; detectors are biased against non-native writers [5], [6] | Operating threshold at low FPR; FPR reported per writer group | O5 |
| R4 | 4 of 8 want to contest | Contest workflow with recorded instructor decision | O2, O8 |
| R5 | 2 of 8 worry about data storage; Law No. 94-V | Consent per purpose, data minimisation, self-hosted deployment, retention | O2, O9 |
| R6 | Review feedback (a), (b) | Batch upload of files; one PDF per student | O3, O9 |
| R7 | Review feedback (c) | Reference and link verification with statuses verified / partly matching / not verified / not checked | O6 |
| R8 | Pre-defence plan; weak validity of commit counts [7], [8] | Contribution indicators from filtered code, reviews, tasks and document edits, with evidence and limitation notice | O7 |

## 3. Research questions, baselines and metrics

Table 3.1. Research design

| ID | Research question / hypothesis | Baseline | Metrics | Target (to confirm with supervisor) |
|---|---|---|---|---|
| RQ1 / H1 | Does a supervised three-class detector (encoder + stylometric XGBoost) detect AI text from an unseen generator better than zero-shot detectors? | TF-IDF + logistic regression; Binoculars [14]; Fast-DetectGPT [15] | Macro-F1 (bootstrap 95% CI), TPR at 1% FPR, AUROC, ECE, per-class precision/recall | Best model macro-F1 ≥ 0.80 on test; TPR at 1% FPR on the unseen split higher than both zero-shot baselines |
| RQ2 / H2 | How robust is the detector to humanizers, and is it fair to non-native writers? | Same baselines; original AI texts before humanization | Drop in detection rate after humanization; FPR native vs non-native, Fisher's exact test | Drop ≤ 15 pp and smaller than for baselines; non-native FPR ≤ 2% and not significantly higher than native |
| RQ3 / H3 | Do contribution indicators rank team members like blind instructors do? | Commit count share; raw line share | Pooled within-project Kendall's τ_b with 95% bootstrap CI; paired difference vs baseline | τ_b ≥ 0.5, CI above 0, and better than the commit-count baseline |
| RQ4 | Is the reference checker accurate enough to save instructor time? | Manual check by an instructor | Accuracy of statuses vs answer key; false "not verified" rate for real references; time per report | See SC5 |

## 4. Technology decisions

Each decision follows from requirements R1–R8 and the constraints of a two-person team over 10 weeks: a Python ML stack, file parsing, long-running batch jobs, external lookups, privacy and reproducible deployment.

Table 4.1. Key technical decisions

| Decision | Alternatives compared | Chosen | Justification from requirements |
|---|---|---|---|
| D1. Server platform | FastAPI; Django REST Framework; NestJS | FastAPI | Same language as ML code; async I/O for external APIs; built-in OpenAPI contract between the two developers' modules. Trade-off: auth and migrations from libraries |
| D2. Data storage | PostgreSQL; MongoDB; MySQL | PostgreSQL 16 | Relational integrity for users, roles, consents; JSONB for findings and API payloads without a second database |
| D3. Component interaction | Synchronous REST; REST + task queue (Celery/Redis); gRPC | REST/JSON + task queue | Batches, inference and external lookups exceed request time; gRPC needs a gateway for the browser |
| D4. Detection approach | Fine-tuned encoder (XLM-R / mDeBERTa-v3); zero-shot (Binoculars, Fast-DetectGPT); hybrid encoder + stylometric XGBoost | Hybrid | Learns the humanizer class; encoders drop under domain shift while stylometry is competitive and interpretable [10]; zero-shot is broken by paraphrase attacks [3], [9]; SHAP explanations [18] |
| D5. File parsing | python-docx + PyMuPDF; Apache Tika; LLM-based extraction | python-docx + PyMuPDF | Offline inside the Python stack, testable; LLM extraction sends student data out and is hard to test |
| D6. Reference lookup | Crossref API; OpenAlex API; Google Scholar | Crossref + OpenAlex fallback + HTTP link check | Official APIs allowed for automated use; Scholar has no API. Unavailable service → "not checked" |
| D7. Client / deployment | React, Vue, Angular; Docker Compose, Kubernetes, PaaS | React; Docker Compose | Team experience with React; Compose is reproducible, low overhead and keeps data on a server in Kazakhstan |

Baselines for the stack: Django REST Framework and synchronous REST are the fallback if the task queue or async code delays integration; the CPU-only XGBoost branch is the fallback if GPU time is unavailable.

## 6. Scope and success criteria

### 6.1 Scope

| In scope | Out of scope |
|---|---|
| Student reports in English uploaded as DOCX or PDF, singly or as ZIP batches | Internet plagiarism (similarity) search |
| Three-class estimate: human / AI / AI after humanizer, with explanations | AI detection inside source code |
| Reference and link verification | Judging whether a source supports a claim |
| Contribution indicators from GitHub and Google Docs for team projects (with consent) | Keystroke biometrics, proctoring, video monitoring |
| Per-student and teacher PDF reports; review, release and contest workflow | Automatic disciplinary decisions or grades |
| Consent, pseudonymisation and retention under Law No. 94-V; Docker deployment | LMS (Moodle) plug-ins; production-scale hosting |
| Russian texts as an exploratory evaluation subset | Full Kazakh-language model (reported as future work) |

Language scope note: the repository requirements (docs/requirements.md) limit the first version to English, while the pre-defence document planned three languages. For a realistic 10-week scope the MVP is English; Russian is evaluated as an exploratory subset if enough consented human texts are collected; Kazakh is future work. This choice must be confirmed with the supervisor.

### 6.2 Agreed MVP (MoSCoW)

| Priority | Functions |
|---|---|
| Must | Login and roles; consent per purpose; batch upload and parsing; three-class detection (English) with explanation; reference and link check; per-student PDF; instructor review and release; Docker deployment |
| Should | Contribution indicators from GitHub; teacher report; contest workflow; Russian exploratory evaluation |
| Could | Google Docs collector; checks of figures and table totals; e-mail delivery of released reports |
| Won't (this course) | Kazakh model, plagiarism search, LMS integration |

### 6.3 Success criteria (verifiable at the end of Week 10)

Table 6.1. Success criteria

| ID | Criterion | How it is verified | Target |
|---|---|---|---|
| SC1 | Core workflow works end to end | Demo on a batch of ≥ 20 reports: upload → analysis → review → release → student sees only own report | All steps succeed; acceptance tests T-01…T-11 pass in CI |
| SC2 | Detection quality (H1) | Evaluation script on test and unseen splits | Macro-F1 ≥ 0.80; TPR at 1% FPR on unseen above both zero-shot baselines |
| SC3 | Humanizer robustness (H2a) | Detection rate before vs after humanization | Drop ≤ 15 pp, smaller than baselines |
| SC4 | Fairness (H2b) | FPR on native vs non-native human texts at the operating threshold | Non-native FPR ≤ 2%; difference not significant (or reported with CI if the sample is small) |
| SC5 | Reference checker accuracy | Seeded set of ≥ 100 references (real, altered, invented) with an answer key | ≥ 90% correct statuses; ≤ 5% of real references marked "not verified" when indexed in Crossref/OpenAlex |
| SC6 | Contribution indicators (H3) | ≥ 10 consented team projects, ≥ 2 blind instructor raters | Pooled τ_b ≥ 0.5 with CI above 0; better than commit-count baseline |
| SC7 | Usability | Sessions with 3–5 instructors, SUS questionnaire [24] | Mean SUS ≥ 68; ≥ 80% task success without help |
| SC8 | Performance and deployment | Clean clone + docker compose up; batch timing | System starts with documented steps; batch of 20 reports processed in ≤ 10 minutes without blocking the UI |
| SC9 | Privacy | Tests and review of repository | No secrets or personal data in the repository; consent required before upload/collection (tests pass) |

H1–H3 thresholds are proposals and will be fixed with the supervisor and recorded in YouTrack before data are collected (pre-registration). If a hypothesis is not supported, the result is reported as a finding, not hidden.
