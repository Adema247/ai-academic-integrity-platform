# Verification and evaluation plan

Team: Irsymova Alina (SE-2408), Darkhan Ademi (SE-2407). Supervisor: Tutkyshbayeva Shyryn Sarybayevna. Version: PA2, December 2026.

Baselines, splits, metrics and thresholds in this document are fixed **before** the experiments (milestone M3, Week 6). Later changes are listed at the end with a reason.

## 1. Software tests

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

Result on 26 December 2026, commit `2183703` (PR #5), Python 3.13, SQLite: backend 32 passed, ml 9 passed.

### First detector run (synthetic data only)

Source: `docs/detector-results-synthetic.md`, `ml/results/synthetic_v1/`. We trained the model again with `ml/scripts/train_synthetic.py` on a second machine. The corpus files were identical (SHA-256), but the scores differed slightly: different library versions are the probable cause (not verified). The versions used for the published results are recorded in `RESULTS.md` and pinned in `backend/requirements-local.txt`.

| Measure, all languages | Results in the repository | Repeated run |
|---|---|---|
| Macro-F1, test | 1.000 | 0.997 |
| Human texts flagged, test | 0 of 240 | 1 of 240 |
| Detected after unseen humanizer tool_c | 98.7% | 97.9% |
| Macro-F1, unseen | about 0.57 | 0.574 |

## 2. Detector evaluation (RQ1, RQ2)

| Item | Rule |
|---|---|
| Data | Corpus v1. Target per class: 300 texts EN, 300 RU, 150 KZ; 80 words or more; human texts only with consent or an open licence |
| Synthetic data | Corpus v0 is synthetic and is used only for development. Its results are never reported as detection quality |
| Splits | train / dev / test by source and topic; `unseen` holds one generator and one humanizer that are not in training; near-duplicates removed |
| Freeze | SHA-256 manifest before the first evaluation; test and unseen are evaluated once per final model |
| Baselines | TF-IDF + logistic regression; Binoculars; Fast-DetectGPT |
| Threshold | Set for each language on dev human texts at 1% FPR, then applied unchanged |
| Metrics | Macro-F1 with bootstrap 95% CI; TPR and actual FPR at that threshold; AUROC; ECE; drop in detection after a humanizer; FPR native and non-native (Fisher's exact test) |
| Reporting | Always per language. A single average is not reported alone |
| Conditions | Random seed 42; versions from `requirements.txt`; machine and run time written to the result file |

**What the sample size allows.** With 300 human texts and 3 false flags, the measured FPR is 1.0% with a 95% interval of 0.3 to 2.9% (Wilson). With 150 texts and 1 false flag it is 0.7% with an interval of 0.1 to 3.7%. So we can detect a clearly bad threshold, but we cannot prove an FPR below 1%. If KZ has fewer than 100 human test and dev texts, it is reported as exploratory.

## 3. Other evaluations

| Question | Baseline | Metric | Target | Conditions |
|---|---|---|---|---|
| RQ4 reference checker | Manual check by a person | Share of correct statuses; real references marked “Not verified” | ≥ 90%; ≤ 5% when indexed | ≥ 100 seeded references: real, altered, invented; RU and KZ sources counted separately |
| RQ3 contribution (H3) | Commit share, raw line share | Pooled Kendall's τ_b, 95% bootstrap CI | ≥ 0.5, CI above 0, better than commit share | ≥ 10 consented teams, ≥ 2 blind raters; otherwise a feasibility study |
| Performance | – | Time for 20 reports of 3,000 words | ≤ 10 min | Pilot server, reference checks on |
| Usability | SUS reference value 68 | SUS, task success | ≥ 68; ≥ 80% | 3 to 5 instructors, tasks T1 to T5 |

## 4. How the project aim is shown

The aim is reached if the main scenario works in three languages (T-01 to T-14, pilot), the error rates are measured and published for each language (T-19), and instructors can use the result without help (T-20). If a target is missed, the measured value is still reported.

## 5. Changes after the freeze

None yet.
