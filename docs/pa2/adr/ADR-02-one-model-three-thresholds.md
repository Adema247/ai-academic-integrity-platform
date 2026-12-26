# ADR-02: One multilingual detector with a separate threshold for each language

- Status: Accepted; per-language thresholds are planned in WP-03
- Date: 26 December 2026

## Context

The scope now includes EN, RU and KZ (FR-07). Kazakh data are scarce. A wrong accusation is the worst error (NFR-08).

## Options

| Option | For | Against |
|---|---|---|
| One multilingual model, threshold and calibration per language | Kazakh learns from the larger EN and RU data; one model to maintain | Errors in one language can be hidden by the average, so results must be reported per language |
| Three separate models | Each can be tuned alone | Three times the work; Kazakh data are too few |
| Translate RU and KZ into English, then detect | Reuses English data | Translation changes the style that the detector measures |

## Decision

One model with language as a feature. The threshold is set on development human texts of each language at 1% FPR and then not changed.

## Consequences

MULTITuDE (EMNLP 2023) studies multilingual fine-tuning for this task; its preprint reports better results on unseen languages when training on several languages. A study on Kazakh (arXiv:2610.15870) shows why the threshold must be local: an uncalibrated mDeBERTa flagged 7.6% of human texts, the calibrated one 0.8%. The code has one global threshold today (`DETECTOR_FLAG_THRESHOLD`); WP-03 changes this.
