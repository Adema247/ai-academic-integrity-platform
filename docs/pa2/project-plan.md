# Project plan

Team: Irsymova Alina (SE-2408), Darkhan Ademi (SE-2407). Supervisor: Tutkyshbayeva Shyryn Sarybayevna. Version: PA2, December 2026.

The course calendar is used by week number. Dates of Weeks 5 to 10 must be filled in from Moodle.

## 1. Effort estimate

Three-point estimate: expected = (O + 4M + P) / 6. All hours are **estimates**; the team has not kept a time log so far, so there are no actual hours for Weeks 1 to 4. Time is logged in YouTrack from Week 5. Story points are derived from the expected hours (about 2.5 h per point, rounded to 1, 2, 3, 5, 8, 13) and should be reviewed by both members.

| ID | Task | Owner | O, h | M, h | P, h | Expected, h | SP | Depends on | Weeks | Done when |
|---|---|---|---|---|---|---|---|---|---|---|
| WP-01 | Merge open work, CI that runs all tests on every pull request | Alina | 3 | 5 | 9 | 5.3 | 2 | – | W5 | CI is green on main |
| WP-02 | Trilingual synthetic corpus v0 (EN, RU, KZ) | Ademi | 6 | 10 | 18 | 10.7 | 5 | – | W5 | Data card; leakage check passes |
| WP-03 | Detector v0 with per-language thresholds, shown in the UI | Ademi | 6 | 10 | 18 | 10.7 | 5 | WP-02 | W5, W6 | T-04, T-12 pass |
| WP-04 | Collect human texts with consent or open licence | Alina, Ademi | 10 | 16 | 30 | 17.3 | 8 | – | W5, W6, W7 | ≥ 300 texts for EN and RU, ≥ 150 for KZ |
| WP-05 | Generate AI and humanized texts, freeze corpus v1 | Ademi | 8 | 14 | 24 | 14.7 | 5 | WP-04 | W6, W7 | Manifest with SHA-256; one generator and one humanizer held out |
| WP-06 | Baselines: TF-IDF + LR, Binoculars, Fast-DetectGPT | Ademi | 6 | 10 | 18 | 10.7 | 5 | WP-05 | W7, W8 | Predictions stored in the common CSV format |
| WP-07 | Encoder, calibration, H1 and H2 evaluation per language | Ademi | 12 | 20 | 36 | 21.3 | 8 | WP-05, WP-06 | W8, W9 | T-19 report for each language |
| WP-08 | Reference checker test set (≥ 100 items) and tuning | Alina | 7 | 11 | 18 | 11.5 | 5 | WP-01 | W6, W7 | ≥ 90% correct statuses |
| WP-09 | Batch timing and restart recovery of analysis jobs | Alina | 4 | 7 | 13 | 7.5 | 3 | WP-01 | W7 | T-17 passes; no report stuck in “pending” |
| WP-10 | Interviews with 3–5 instructors | Alina | 4 | 6 | 10 | 6.3 | 3 | – | W5, W6 | Notes in docs/evidence/interviews.md |
| WP-11 | UI: review, contest and contribution screens, RU / KZ labels | Ademi | 8 | 13 | 22 | 13.7 | 5 | WP-03 | W6, W7, W8, W9 | Demo scenarios UC1–UC7 work in the UI |
| WP-12 | Live GitHub run, H3 data and analysis | Alina | 12 | 18 | 32 | 19.3 | 8 | WP-01 | W6, W7, W8 | τ_b with 95% CI, or a documented shortfall |
| WP-13 | Migrations, TLS proxy, security check | Alina | 5 | 8 | 14 | 8.5 | 3 | WP-01 | W8 | Checklist closed; T-10, T-13, T-14 pass |
| WP-14 | Deployment on a server in Kazakhstan | Alina | 4 | 6 | 11 | 6.5 | 3 | WP-13 | W8, W9 | T-18 passes on a second computer |
| WP-15 | Usability sessions, pilot batch of 20 reports, fixes | Alina, Ademi | 12 | 18 | 30 | 19.0 | 8 | WP-07, WP-11, WP-14 | W9 | SUS and task log; T-17, T-20 |
| WP-16 | MTR: demo and progress report | Alina, Ademi | 5 | 8 | 12 | 8.2 | 3 | WP-03 (first version) | W5 | Tag mtr |
| WP-17 | Final report, documentation, defence rehearsal | Alina, Ademi | 16 | 24 | 36 | 24.7 | 8 | WP-15 | W9, W10 | Final tag; all links and numbers checked |

Total: **216 h** expected, standard deviation 10 h (tasks treated as independent), 87 story points.

Capacity: 2 people × 24 h × 6 weeks = 288 h (planning assumption). Reserve: 72 h, which covers the expected risk loss of 64 h (see the risk register).

## 2. Weekly plan (one-week sprints)

| Week | Goal | Alina | h | Ademi | h | Milestone at the end of the week |
|---|---|---|---|---|---|---|
| W5 | Core scenario on corpus v0; MTR | WP-01, WP-04, WP-10, WP-16 | 15 | WP-02, WP-03, WP-16 | 21 | M2: MTR: core scenario in three languages on corpus v0, tag mtr |
| W6 | Data collection; protocol fixed | WP-04, WP-08, WP-10, WP-12 | 18 | WP-03, WP-04, WP-05, WP-11 | 20 | M3: Evaluation protocol and thresholds fixed with the supervisor |
| W7 | Corpus v1, first baselines | WP-04, WP-08, WP-09, WP-12 | 23 | WP-04, WP-05, WP-06, WP-11 | 22 | M4: Corpus v1 frozen |
| W8 | Detector evaluation; server ready | WP-12, WP-13, WP-14 | 20 | WP-06, WP-07, WP-11 | 23 | M5: Detector evaluation report; feature freeze |
| W9 | Pilot with instructors | WP-14, WP-15, WP-17 | 15 | WP-07, WP-11, WP-15, WP-17 | 19 | M6: Pilot finished |
| W10 | Final report and defence | WP-17 | 10 | WP-17 | 10 | M7: Final submission |

Week 4 (this submission): requirements, design, plan, proof of concept, tag `pa2` (M1).

Critical path: WP-04 → WP-05 → WP-06 → WP-07 → WP-15 → WP-17. A delay of corpus v1 moves the evaluation and the pilot. If M4 is missed, Kazakh returns to exploratory status and WP-12 is reduced to the team's own repository.

Routine: planning on Monday, short check-in on Thursday, review and board update on Sunday. A task is done when its acceptance criterion is met, tests pass and the other member has reviewed the pull request.

## 3. Responsibilities

Alina: backend, parsing, reference checker, collectors and indicators, privacy, deployment. Ademi: corpus, detector, evaluation, explanations, UI. Both: data collection, pilot, reports. The owner of a task is the person who can explain it. If a task is done by the other member, the owner on the board is changed before the task is closed.

## 4. Budget

| Item | KZT |
|---|---|
| Server in Kazakhstan, 4 vCPU / 8 GB, 2 months × 23,200 KZT | 46,400 |
| Google Colab, 2 × 100 compute units at 9.99 USD | 9,125 |
| LLM API for generating the corpus (planning limit) | 10,000 |
| **Cash total** | **65,525** |
| Team work, 216 h × 2,500 KZT (notional rate, nobody is paid) | 539,583 |

Prices checked on 26 December 2026: server smartcloud.kz (plan SSD 4-8-160), Colab 9.99 USD for 100 compute units, official rate 456.73 KZT per USD. The LLM limit is the team's own cap, not a quote.
