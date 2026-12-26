# PA2 package

Team: Irsymova Alina (SE-2408), Darkhan Ademi (SE-2407). Supervisor: Tutkyshbayeva Shyryn Sarybayevna. Version: PA2, December 2026.


| File | Content |
|---|---|
| [srs.md](srs.md) | Requirements with user stories, acceptance criteria and tests; scope change CR-01; standards check |
| [backlog.csv](backlog.csv) | Finished work with Git evidence (H-xx) and planned work packages (WP-xx) |
| [requirements.csv](requirements.csv) | Requirements as a prioritised table |
| [architecture.md](architecture.md) | Views and diagrams with explanations |
| [adr/](adr/) | Architecture decision records ADR-01 to ADR-05 |
| [verification-plan.md](verification-plan.md) | Tests, evaluation protocol, baselines, metrics |
| [project-plan.md](project-plan.md), [effort-estimate.csv](effort-estimate.csv), [weekly-plan.csv](weekly-plan.csv) | Effort, weekly plan, milestones, budget |
| [risk-register.md](risk-register.md), [risk-register.csv](risk-register.csv) | Risks with probability, impact, cost, owner and response |
| [ai-log.md](ai-log.md) | AI use for PA2 |
| [supervisor-feedback.md](supervisor-feedback.md) | Comments and how they were addressed |
| [../../diagrams/pa2/](../../diagrams/pa2/) | PlantUML sources and PNG exports |

Run the proof of concept:

```bash
cd backend && pip install -r requirements.txt -r requirements-ml.txt && pytest -q   # 32 tests
cd ../ml && pip install -r requirements.txt && pytest -q                            # 9 tests
python ml/scripts/train_synthetic.py --model-out models/detector.joblib             # trains on synthetic data
python evaluation/bench_detector.py models/detector.joblib                          # detector timing
```
