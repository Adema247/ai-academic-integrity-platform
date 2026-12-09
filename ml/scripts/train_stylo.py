"""Train the stylometric XGBoost model and write predictions for every split.

  python scripts/train_stylo.py --corpus data/corpus_v1 --out runs/stylo_xgb
Outputs: model.joblib, pred_{dev,test,unseen}.csv, shap_global.json, shap_ai.png,
explanations_test_sample.json
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from aip_ml.corpus import load_jsonl  # noqa: E402
from aip_ml.explain import explain_texts, global_importance, save_summary_plot  # noqa: E402
from aip_ml.models.stylo_xgb import StyloXGB, design  # noqa: E402
from aip_ml.predictions import save_predictions  # noqa: E402


def cols(rs):
    return [r.text for r in rs], [r.lang for r in rs], [r.label for r in rs]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    sp = {s: load_jsonl(os.path.join(a.corpus, f"{s}.jsonl"))
          for s in ("train", "dev", "test", "unseen") if os.path.exists(os.path.join(a.corpus, f"{s}.jsonl"))}
    m = StyloXGB().fit(*cols(sp["train"]), dev=cols(sp["dev"]))
    m.save(os.path.join(a.out, "model.joblib"))
    for s, rs in sp.items():
        if rs:
            t, l, _ = cols(rs)
            save_predictions(os.path.join(a.out, f"pred_{s}.csv"), rs, m.predict_proba(t, l))
    t, l, _ = cols(sp["test"])
    json.dump(global_importance(m, t, l), open(os.path.join(a.out, "shap_global.json"), "w"), indent=1)
    save_summary_plot(m, t, l, os.path.join(a.out, "shap_ai.png"), cls=1)
    human_train = [r for r in sp["train"] if r.label == "human"]
    ref = design([r.text for r in human_train], [r.lang for r in human_train])
    json.dump(explain_texts(m, t[:5], l[:5], ref), open(os.path.join(a.out, "explanations_test_sample.json"), "w"),
              indent=1, ensure_ascii=False)
    print("temperature:", round(m.temperature, 3), "| saved to", a.out)


if __name__ == "__main__":
    main()
