# ML pipeline (AIP-2, AIP-3, AIP-4, AIP-9)

Three-class detector: `human` / `ai` / `ai_humanized`, texts in English, Russian and Kazakh.
Full description, hypotheses and protocol: `../docs/ml-pipeline.md`.

```bash
pip install -r requirements.txt && pytest -q          # CPU parts, 8 tests
# 1. corpus
python scripts/generate_ai_texts.py generate --prompts prompts.jsonl --model <m> --generator-name gpt --out raw/ai_gpt.jsonl
python scripts/build_corpus.py raw/*.jsonl --version v1 --out data/corpus_v1 --holdout-generators <one generator> --holdout-humanizers <one tool>
# 2. models (each writes runs/<name>/pred_{dev,test,unseen}.csv)
python scripts/train_stylo.py --corpus data/corpus_v1 --out runs/stylo_xgb
python -m aip_ml.models.encoder train --corpus data/corpus_v1 --model xlm-roberta-base --out runs/xlmr     # GPU
python scripts/run_zeroshot.py --method binoculars --observer Qwen/Qwen2.5-1.5B --performer Qwen/Qwen2.5-1.5B-Instruct --corpus data/corpus_v1 --out runs/binoculars  # GPU
# 3. H1 / H2 tables
python -m aip_ml.evaluate --dev runs/*/pred_dev.csv --test runs/*/pred_test.csv --unseen runs/*/pred_unseen.csv --out results/h1_h2.json
```

`examples_SYNTHETIC/` was produced from a template toy corpus to show that the scripts run.
Its numbers (macro-F1 = 1.0 etc.) are meaningless and must not appear in the thesis.
