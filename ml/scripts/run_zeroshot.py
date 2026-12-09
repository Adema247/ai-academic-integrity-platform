"""Score dev/test/unseen with a zero-shot detector and save predictions in the common format.

  python scripts/run_zeroshot.py --method binoculars --observer Qwen/Qwen2.5-1.5B \
      --performer Qwen/Qwen2.5-1.5B-Instruct --corpus data/corpus_v1 --out runs/binoculars
  python scripts/run_zeroshot.py --method perplexity --observer Qwen/Qwen2.5-1.5B --corpus ... --out runs/perplexity

The threshold for the pseudo-probabilities is fitted on dev human texts at FPR 1%; the
evaluation script recomputes its own threshold from dev in the same way.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from aip_ml.corpus import load_jsonl  # noqa: E402
from aip_ml.metrics import threshold_at_fpr  # noqa: E402
from aip_ml.models.zeroshot import Binoculars, Perplexity, binary_to_probs  # noqa: E402
from aip_ml.predictions import save_predictions  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", choices=["perplexity", "binoculars"], required=True)
    ap.add_argument("--observer", required=True)
    ap.add_argument("--performer")
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--device", default="cuda")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    det = (Binoculars(a.observer, a.performer, a.device) if a.method == "binoculars"
           else Perplexity(a.observer, a.device))
    splits = {s: load_jsonl(os.path.join(a.corpus, f"{s}.jsonl")) for s in ("dev", "test", "unseen")
              if os.path.exists(os.path.join(a.corpus, f"{s}.jsonl"))}
    scores = {s: det.score([r.text for r in rs]) for s, rs in splits.items()}
    dev_h = scores["dev"][[r.label == "human" for r in splits["dev"]]]
    thr = threshold_at_fpr(dev_h, 0.01)
    scale = max(float(dev_h.std()), 1e-3)
    for s, rs in splits.items():
        save_predictions(os.path.join(a.out, f"pred_{s}.csv"), rs, binary_to_probs(scores[s], thr, scale))
    print("threshold", thr)


if __name__ == "__main__":
    main()
