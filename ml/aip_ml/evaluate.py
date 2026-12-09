"""Evaluation report for H1 and H2 from prediction CSVs of several models.

  python -m aip_ml.evaluate --dev runs/*/pred_dev.csv --test runs/*/pred_test.csv \
                            --unseen runs/*/pred_unseen.csv --out results/h1_h2.json

For every model (directory name = model name) the operating threshold for 1% FPR is chosen
on its DEV predictions and then applied unchanged to test and unseen.
"""
from __future__ import annotations

import argparse
import json
import os

import numpy as np

from . import metrics as M
from .predictions import load_predictions


def model_name(path: str) -> str:
    return os.path.basename(os.path.dirname(os.path.abspath(path)))


def report_for(dev_path, test_path, unseen_path=None, n_boot=1000) -> dict:
    drows, dp = load_predictions(dev_path)
    dy = M.to_idx([r["label"] for r in drows])
    thr = M.threshold_at_fpr(M.ai_score(dp)[dy == 0], 0.01)
    out = {"threshold_from_dev": thr, "n_dev_human": int((dy == 0).sum())}
    for name, path in (("test", test_path), ("unseen", unseen_path)):
        if not path:
            continue
        rows, p = load_predictions(path)
        y = M.to_idx([r["label"] for r in rows])
        if name == "unseen" and not (y == 0).any() and test_path:
            # unseen holds only AI texts of held-out generators/humanizers; pair them with
            # the human texts of the test split so FPR, AUROC and macro-F1 are defined
            trows, tp = load_predictions(test_path)
            keep = [i for i, r in enumerate(trows) if r["label"] == "human"]
            rows = rows + [trows[i] for i in keep]
            p = np.vstack([p, tp[keep]])
            y = M.to_idx([r["label"] for r in rows])
            out["unseen_note"] = "unseen = held-out AI texts + human texts of the test split"
        res = M.evaluate(y, p, thr, n_boot)
        langs = [r["lang"] for r in rows]
        res["by_language"] = {l: M.evaluate(y[np.array(langs) == l], p[np.array(langs) == l], thr, 200)
                              for l in sorted(set(langs)) if (np.array(langs) == l).sum() >= 10}
        # H2
        res["robustness"] = M.robustness(y, p, [r["humanizer"] for r in rows], thr)
        fp = M.fpr_by_group(y, p, [r["native"] for r in rows], thr)
        res["fpr_by_native"] = fp
        if "native" in fp and "non_native" in fp:
            res["fpr_non_native_vs_native"] = M.compare_fpr(fp["non_native"], fp["native"])
        res["fpr_by_language"] = M.fpr_by_group(y, p, langs, thr)
        out[name] = res
    return out


def table(results: dict) -> str:
    lines = ["| model | split | macro-F1 [95% CI] | TPR @ FPR 1% | actual FPR | AUROC AI vs human | ECE |",
             "|---|---|---|---|---|---|---|"]
    for m, r in results.items():
        for s in ("test", "unseen"):
            if s in r:
                x = r[s]
                ci = x["macro_f1_ci95"]
                lines.append(f"| {m} | {s} | {x['macro_f1']:.3f} [{ci[0]:.3f}, {ci[1]:.3f}] | "
                             f"{x['at_fpr_1pct']['tpr']:.3f} | {x['at_fpr_1pct']['fpr']:.3f} | "
                             f"{(x['auroc']['ai_vs_human'] or float('nan')):.3f} | {x['ece']:.3f} |")
    lines += ["", "| model | split | AI original detected | humanizer | detected after | drop | FPR non-native | FPR native | Fisher p |",
              "|---|---|---|---|---|---|---|---|---|"]
    for m, r in results.items():
        for s in ("test", "unseen"):
            if s not in r:
                continue
            rob, cmpf = r[s]["robustness"], r[s].get("fpr_non_native_vs_native", {})
            base = rob["ai_original"]["detection"]
            for k, v in rob.items():
                if k.startswith("humanized:"):
                    lines.append(f"| {m} | {s} | {base:.3f} | {k[10:]} | {v['detection']:.3f} | "
                                 f"{v.get('drop_vs_original', float('nan')):+.3f} | "
                                 f"{cmpf.get('fpr_a', float('nan')):.3f} | {cmpf.get('fpr_b', float('nan')):.3f} | "
                                 f"{cmpf.get('fisher_p', float('nan')):.3f} |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", nargs="+", required=True)
    ap.add_argument("--test", nargs="+", required=True)
    ap.add_argument("--unseen", nargs="*", default=[])
    ap.add_argument("--out", required=True)
    ap.add_argument("--boot", type=int, default=1000)
    a = ap.parse_args()
    by = lambda paths: {model_name(p): p for p in paths}
    dev, test, unseen = by(a.dev), by(a.test), by(a.unseen)
    results = {m: report_for(dev[m], test[m], unseen.get(m), a.boot) for m in test}
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(results, open(a.out, "w"), indent=2)
    md = table(results)
    open(os.path.splitext(a.out)[0] + ".md", "w").write(md + "\n")
    print(md)


if __name__ == "__main__":
    main()
