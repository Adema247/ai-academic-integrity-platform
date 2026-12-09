"""Fine-tuned transformer encoder, three classes (AIP-3).

Default model: `xlm-roberta-base` (covers English, Russian and Kazakh). For an English-only
comparison use `roberta-base`; `microsoft/mdeberta-v3-base` is the alternative from the
technology comparison (D4). Needs a GPU (Colab T4 is enough for base models, ~20-40 min per
epoch on 20k texts of 512 tokens).

Usage:
  python -m aip_ml.models.encoder train --corpus data/corpus_v1 --model xlm-roberta-base --out runs/xlmr
  python -m aip_ml.models.encoder predict --run runs/xlmr --split test --corpus data/corpus_v1
"""
from __future__ import annotations

import argparse
import json
import os

import numpy as np

from ..corpus import load_jsonl
from ..metrics import LABELS, to_idx


def _dataset(tok, records, max_len):
    from datasets import Dataset
    ds = Dataset.from_dict({"text": [r.text for r in records],
                            "label": to_idx([r.label for r in records]).tolist()})
    return ds.map(lambda b: tok(b["text"], truncation=True, max_length=max_len), batched=True)


def train(corpus_dir: str, model_name: str, out: str, epochs: int = 3, max_len: int = 512,
          lr: float = 2e-5, batch: int = 16, seed: int = 42):
    import torch
    from transformers import (AutoModelForSequenceClassification, AutoTokenizer,
                              DataCollatorWithPadding, Trainer, TrainingArguments)
    tr = load_jsonl(os.path.join(corpus_dir, "train.jsonl"))
    dv = load_jsonl(os.path.join(corpus_dir, "dev.jsonl"))
    tok = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSequenceClassification.from_pretrained(
        model_name, num_labels=3, id2label=dict(enumerate(LABELS)), label2id={l: i for i, l in enumerate(LABELS)})
    counts = np.bincount(to_idx([r.label for r in tr]), minlength=3)
    weights = torch.tensor(len(tr) / (3 * np.maximum(counts, 1)), dtype=torch.float)

    class WeightedTrainer(Trainer):
        def compute_loss(self, model, inputs, return_outputs=False, **kw):
            labels = inputs.pop("labels")
            outputs = model(**inputs)
            loss = torch.nn.functional.cross_entropy(outputs.logits, labels, weight=weights.to(outputs.logits.device))
            return (loss, outputs) if return_outputs else loss

    def compute_metrics(p):
        from sklearn.metrics import f1_score
        return {"macro_f1": f1_score(p.label_ids, p.predictions.argmax(1), average="macro")}

    args = TrainingArguments(out, num_train_epochs=epochs, learning_rate=lr, per_device_train_batch_size=batch,
                             per_device_eval_batch_size=batch * 2, eval_strategy="epoch", save_strategy="epoch",
                             load_best_model_at_end=True, metric_for_best_model="macro_f1", warmup_ratio=0.06,
                             weight_decay=0.01, fp16=torch.cuda.is_available(), seed=seed, report_to=[])
    t = WeightedTrainer(model=model, args=args, train_dataset=_dataset(tok, tr, max_len),
                        eval_dataset=_dataset(tok, dv, max_len), data_collator=DataCollatorWithPadding(tok),
                        compute_metrics=compute_metrics)
    t.train()
    t.save_model(os.path.join(out, "best"))
    tok.save_pretrained(os.path.join(out, "best"))
    # temperature scaling on dev
    from ..calibration import fit_temperature
    logits = t.predict(_dataset(tok, dv, max_len)).predictions
    temp = fit_temperature(logits, to_idx([r.label for r in dv]))
    json.dump({"model": model_name, "temperature": temp, "max_len": max_len, "epochs": epochs, "lr": lr,
               "seed": seed}, open(os.path.join(out, "config_aip.json"), "w"), indent=2)


def predict(run: str, records, batch: int = 32) -> np.ndarray:
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    from ..calibration import apply_temperature
    cfg = json.load(open(os.path.join(run, "config_aip.json")))
    tok = AutoTokenizer.from_pretrained(os.path.join(run, "best"))
    model = AutoModelForSequenceClassification.from_pretrained(os.path.join(run, "best")).eval()
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(dev)
    out = []
    for i in range(0, len(records), batch):
        enc = tok([r.text for r in records[i:i + batch]], truncation=True, max_length=cfg["max_len"],
                  padding=True, return_tensors="pt").to(dev)
        with torch.no_grad():
            out.append(model(**enc).logits.float().cpu().numpy())
    return apply_temperature(np.concatenate(out), cfg["temperature"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["train", "predict"])
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--model", default="xlm-roberta-base")
    ap.add_argument("--out")
    ap.add_argument("--run")
    ap.add_argument("--split", default="test")
    ap.add_argument("--epochs", type=int, default=3)
    a = ap.parse_args()
    if a.cmd == "train":
        train(a.corpus, a.model, a.out, epochs=a.epochs)
    else:
        from ..predictions import save_predictions
        recs = load_jsonl(os.path.join(a.corpus, f"{a.split}.jsonl"))
        save_predictions(os.path.join(a.run, f"pred_{a.split}.csv"), recs, predict(a.run, recs))
