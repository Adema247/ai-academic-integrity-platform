# Detector results on the SYNTHETIC corpus (synthetic_v1)

**These numbers describe synthetic texts made by `aip_ml/synth.py`, not real student reports,
real LLMs or real humanizer services. They show that the pipeline works and how the method
behaves on a humanizer it has never seen. They are not evidence of real-world accuracy.**

## Data
Generated 2160 texts (EN/RU/KK × 6 topics × 40 per class), 1 near-duplicates removed.
Splits are by group (source × topic), so test topics are not in train. Held out completely: humanizer
`tool_c` and generator `gen_z` (split `unseen`).

| split | texts | EN | RU | KK |
|---|---|---|---|---|
| train | 1127 | 375 | 376 | 376 |
| dev | 162 | 54 | 54 | 54 |
| test | 402 | 134 | 134 | 134 |
| unseen | 468 | 156 | 156 | 156 |

## Platform detector (ensemble) by language
Detection = AI score (P(ai) + P(ai_humanized)) at or above the operating threshold.

| language | AI texts detected | after tool_a (seen) | after tool_b (seen) | after tool_c (UNSEEN) | unseen generator gen_z | human texts flagged as AI (FPR) | macro-F1 (3 classes, test) |
|---|---|---|---|---|---|---|---|
| English | 100.0% (n=27) | 100.0% (n=14) | 100.0% (n=13) | 100.0% (n=78) | 100.0% (n=78) | 0.0% (n=80) | 1.000 |
| Russian | 100.0% (n=27) | 100.0% (n=14) | 100.0% (n=13) | 100.0% (n=78) | 100.0% (n=78) | 0.0% (n=80) | 1.000 |
| Kazakh | 100.0% (n=27) | 100.0% (n=14) | 100.0% (n=13) | 96.2% (n=78) | 100.0% (n=78) | 0.0% (n=80) | 1.000 |

Operating threshold: AI score ≥ 0.500, chosen on the dev split for 1% FPR on human texts.

## All models (H1, H2)
Weight of the stylometric branch in the ensemble: 0.5 (chosen on dev; dev macro-F1 per weight: {0.0: 0.6543205172172897, 0.1: 0.6625512835168744, 0.2: 0.6584349593495935, 0.3: 0.6625512835168744, 0.4: 0.6625512835168744, 0.5: 0.6625512835168744, 0.6: 0.6604550102249489, 0.7: 0.6604550102249489, 0.8: 0.6604550102249489, 0.9: 0.6604550102249489, 1.0: 0.6604550102249489}).

| model | split | macro-F1 [95% CI] | TPR @ FPR 1% | actual FPR | AUROC AI vs human | ECE |
|---|---|---|---|---|---|---|
| stylo_xgb | test | 0.990 [0.978, 1.000] | 0.988 | 0.000 | 1.000 | 0.007 |
| stylo_xgb | unseen | 0.574 [0.552, 0.599] | 0.991 | 0.000 | 1.000 | 0.325 |
| char_lr | test | 0.970 [0.949, 0.988] | 1.000 | 0.071 | 1.000 | 0.206 |
| char_lr | unseen | 0.451 [0.424, 0.478] | 0.929 | 0.071 | 0.974 | 0.225 |
| ensemble | test | 1.000 [1.000, 1.000] | 1.000 | 0.000 | 1.000 | 0.005 |
| ensemble | unseen | 0.571 [0.550, 0.595] | 0.994 | 0.000 | 1.000 | 0.320 |

| model | split | AI original detected | humanizer | detected after | drop | FPR non-native | FPR native | Fisher p |
|---|---|---|---|---|---|---|---|---|
| stylo_xgb | test | 1.000 | tool_a | 1.000 | +0.000 | 0.000 | 0.000 | 1.000 |
| stylo_xgb | test | 1.000 | tool_b | 0.949 | +0.051 | 0.000 | 0.000 | 1.000 |
| stylo_xgb | unseen | 1.000 | tool_c | 0.983 | +0.017 | 0.000 | 0.000 | 1.000 |
| char_lr | test | 1.000 | tool_a | 1.000 | +0.000 | 0.103 | 0.012 | 0.007 |
| char_lr | test | 1.000 | tool_b | 1.000 | +0.000 | 0.103 | 0.012 | 0.007 |
| char_lr | unseen | 0.991 | tool_c | 0.868 | +0.124 | 0.103 | 0.012 | 0.007 |
| ensemble | test | 1.000 | tool_a | 1.000 | +0.000 | 0.000 | 0.000 | 1.000 |
| ensemble | test | 1.000 | tool_b | 1.000 | +0.000 | 0.000 | 0.000 | 1.000 |
| ensemble | unseen | 1.000 | tool_c | 0.987 | +0.013 | 0.000 | 0.000 | 1.000 |

## Reproducibility
Python 3.13.18; numpy 2.5.5, scipy 1.18.1, scikit-learn 1.10.0, xgboost 3.4.1, joblib 1.6.0.
Exact library versions matter: with other versions of scikit-learn / XGBoost / NumPy the
numbers can differ slightly (an independent re-run in another environment got ensemble macro-F1 0.997
and 97.9 % after tool_c; the likely cause is library versions, not verified). For an exact re-run install `backend/requirements-local.txt`.
The corpus itself is deterministic: compare the SHA-256 in corpus/manifest.json.

Run time: 26 s on CPU.
