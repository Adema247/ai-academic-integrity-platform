# Risk register

Team: Irsymova Alina (SE-2408), Darkhan Ademi (SE-2407). Supervisor: Tutkyshbayeva Shyryn Sarybayevna. Version: PA2, December 2026.

This version replaces the register of October 2026 (R-1 to R-7) for planning. Probabilities and losses are the team's estimates.

Impact scale: 1 small, 3 a milestone moves by up to a week, 5 a main objective or a student is harmed. Score = P × I. Cost = lost hours × 2,500 KZT (notional rate) + cash. Expected = P × cost.

| ID | Type | Risk | P | I (1–5) | Score | Loss, h | Loss, cash KZT | Cost if it happens, KZT | Expected, KZT | Owner | Response | Trigger |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RSK-01 | Technical | A detector trained on synthetic texts fails on real reports or on an unseen humanizer | 50% | 5 | 2.5 | 28 | 0 | 70,000 | 35,000 | Ademi | Mitigate: held-out humanizer, corpus v1 with real texts, abstain on short text; report the drop as a finding | Macro-F1 on unseen < 0.70 in W5–W6 |
| RSK-02 | Data | Too few human Kazakh texts | 50% | 4 | 2.0 | 14 | 0 | 35,000 | 17,500 | Ademi | Mitigate: open-licence texts from before 2022, request access to AINA-KK [6]; fallback: publish KZ as exploratory with its sample size | < 100 KZ texts by end of W6 |
| RSK-03 | Ethical | A human author is flagged as AI | 35% | 5 | 1.8 | 16 | 0 | 40,000 | 14,000 | Ademi | Mitigate: 1% FPR threshold per language, evidence shown, release only by an instructor, review request | FPR > 2% in any group |
| RSK-04 | Stakeholder | Teams or instructors do not take part in H3, interviews or pilot | 50% | 3 | 1.5 | 12 | 0 | 30,000 | 15,000 | Alina | Mitigate: ask through the supervisor in W5; fallback: report H3 as a feasibility study | < 5 teams agreed by W6 |
| RSK-05 | Financial | GPU quota runs out or LLM API and dollar costs grow | 35% | 3 | 1.0 | 6 | 30,000 | 45,000 | 15,750 | Ademi | Mitigate: XGBoost branch runs on CPU; hard limit of 40,000 KZT on API and GPU; open models for generation | 70% of the limit spent |
| RSK-06 | Legal | Personal data leak or processing without consent | 10% | 5 | 0.5 | 40 | 50,000 | 150,000 | 15,000 | Alina | Avoid: no real reports before consent, no personal data in Git, server in Kazakhstan, retention job | Any personal data found in the repository |
| RSK-07 | Technical | Crossref and OpenAlex miss Russian and Kazakh sources | 60% | 3 | 1.8 | 8 | 0 | 20,000 | 12,000 | Alina | Accept and show: status “Not verified” with a note; measure the miss rate separately | Miss rate > 30% on RU / KZ items |
| RSK-08 | Schedule | A team member is unavailable for a week | 30% | 4 | 1.2 | 24 | 0 | 60,000 | 18,000 | Alina | Mitigate: shared docs, feature freeze in W8, Could items dropped first | Member misses two check-ins |
| RSK-09 | Scope | Three languages (CR-01) make the work larger than planned | 45% | 4 | 1.8 | 20 | 0 | 50,000 | 22,500 | Alina | Mitigate: one shared model, quality gate per language; KZ goes back to exploratory if M4 slips | M4 later than W7 |
| RSK-10 | Financial | Server is needed longer or must be larger | 30% | 2 | 0.6 | 2 | 34,800 | 39,800 | 11,940 | Alina | Transfer: ask the university for a server; otherwise a monthly plan that can be cancelled | No university server by W7 |
| RSK-11 | Quality | The team cannot explain code written with AI help | 30% | 5 | 1.5 | 14 | 0 | 35,000 | 10,500 | Alina | Mitigate: owner reviews each pull request and walks the other member through it; prompts in the AI log | Owner fails a dry-run question |

Expected loss: **64 h** and **25,940 KZT cash**, together 187,190 KZT. The time reserve in the plan is 72 h. The cash reserve is 30,000 KZT on top of the 65,525 KZT budget.

Review: every Sunday. A risk is moved to the board as a task when its trigger is reached.
