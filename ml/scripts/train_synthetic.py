"""End-to-end run on the SYNTHETIC EN/RU/KK corpus: corpus -> splits -> three models ->
H1/H2 tables -> detector file for the platform.

  python scripts/train_synthetic.py --out runs/synthetic_v1 --model-out ../models/detector.joblib

Held out (never trained on): humanizer tool_c and generator gen_z, to measure how the
detector copes with a humanizer / an LLM it has not seen.
Numbers from this run describe synthetic data only (see aip_ml/synth.py, LIMITATION).
"""
import argparse
import hashlib
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from aip_ml import metrics as M  # noqa: E402
from aip_ml.corpus import check_leakage, data_card, deduplicate, save_jsonl, split, validate  # noqa: E402
from aip_ml.evaluate import report_for, table  # noqa: E402
from aip_ml.models.char_lr import CharLR  # noqa: E402
from aip_ml.models.ensemble import EnsembleDetector  # noqa: E402
from aip_ml.models.stylo_xgb import StyloXGB  # noqa: E402
from aip_ml.predictions import save_predictions  # noqa: E402
from aip_ml.synth import synthetic_corpus  # noqa: E402

LANG_NAMES = {"en": "English", "ru": "Russian", "kk": "Kazakh"}


def versions() -> str:
    from importlib.metadata import version
    return ", ".join(f"{p} {version(p)}" for p in ("numpy", "scipy", "scikit-learn", "xgboost", "joblib"))


def cols(rs):
    return [r.text for r in rs], [r.lang for r in rs], [r.label for r in rs]


def summary(sp, ens, out_dir, res):
    """Plain table per language: detection before/after each humanizer, FPR on human texts."""
    thr = res["threshold_from_dev"]
    lines = ["| language | AI texts detected | after tool_a (seen) | after tool_b (seen) | after tool_c (UNSEEN) | "
             "unseen generator gen_z | human texts flagged as AI (FPR) | macro-F1 (3 classes, test) |",
             "|---|---|---|---|---|---|---|---|"]
    allrec = sp["test"] + sp["unseen"]
    probs = ens.predict_proba([r.text for r in allrec], [r.lang for r in allrec])
    s = 1 - probs[:, 0]
    rows = {}
    for lang in ("en", "ru", "kk"):
        def det(f):
            idx = [i for i, r in enumerate(allrec) if r.lang == lang and f(r)]
            return (float((s[idx] >= thr).mean()), len(idx)) if idx else (float("nan"), 0)
        ai = det(lambda r: r.label == "ai" and r.generator != "gen_z")
        ta = det(lambda r: r.humanizer == "tool_a" and r.generator != "gen_z")
        tb = det(lambda r: r.humanizer == "tool_b" and r.generator != "gen_z")
        tc = det(lambda r: r.humanizer == "tool_c")
        gz = det(lambda r: r.generator == "gen_z" and r.label == "ai")
        fp = det(lambda r: r.label == "human")
        test_idx = [i for i, r in enumerate(allrec) if r.lang == lang and i < len(sp["test"])]
        f1 = M.macro_f1(M.to_idx([allrec[i].label for i in test_idx]), probs[test_idx])
        rows[lang] = dict(ai=ai, tool_a=ta, tool_b=tb, tool_c=tc, gen_z=gz, fpr=fp, macro_f1_test=f1)
        fmt = lambda x: f"{x[0]:.1%} (n={x[1]})"  # noqa: E731
        lines.append(f"| {LANG_NAMES[lang]} | {fmt(ai)} | {fmt(ta)} | {fmt(tb)} | {fmt(tc)} | {fmt(gz)} | {fmt(fp)} | {f1:.3f} |")
    lines.append(f"\nOperating threshold: AI score ≥ {thr:.3f}, chosen on the dev split for 1% FPR on human texts.")
    return "\n".join(lines), rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--model-out", required=True)
    ap.add_argument("--n-per-topic", type=int, default=40)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    t0 = time.time()
    os.makedirs(a.out, exist_ok=True)

    recs = synthetic_corpus(a.n_per_topic, a.seed)
    errs = [e for r in recs for e in validate(r)]
    assert not errs, errs[:5]
    kept, dropped = deduplicate(recs)
    sp = split(kept, by="source_topic", holdout_generators=["gen_z"], holdout_humanizers=["tool_c"], seed=42)
    assert not check_leakage(sp, "source_topic")
    cdir = os.path.join(a.out, "corpus")
    os.makedirs(cdir, exist_ok=True)
    manifest = {"version": "synthetic_v1", "generator": "aip_ml/synth.py", "seed": a.seed, "n_per_topic": a.n_per_topic,
                "holdout_generators": ["gen_z"], "holdout_humanizers": ["tool_c"],
                "generated": len(recs), "near_duplicates_removed": len(dropped), "files": {}}
    for name, rs in sp.items():
        p = os.path.join(cdir, f"{name}.jsonl")
        save_jsonl(rs, p)
        manifest["files"][name] = {"n": len(rs), "sha256": hashlib.sha256(open(p, "rb").read()).hexdigest()}
    json.dump(manifest, open(os.path.join(cdir, "manifest.json"), "w"), indent=2)
    open(os.path.join(cdir, "DATA_CARD.md"), "w").write(data_card(sp, "synthetic_v1", len(dropped)) + "\n")
    print("corpus:", {k: len(v) for k, v in sp.items()}, "dropped", len(dropped))

    train, dev = cols(sp["train"]), cols(sp["dev"])
    models = {"stylo_xgb": StyloXGB().fit(*train, dev=dev), "char_lr": CharLR().fit(*train)}
    ens = EnsembleDetector()
    ens.stylo, ens.ngram = models["stylo_xgb"], models["char_lr"]
    # reuse the trained branches: only the mixing weight and temperature are fitted here
    dt, dl, dy = dev
    ps, pn = ens.stylo.predict_proba(dt, dl), ens.ngram.predict_proba(dt, dl)
    yi = M.to_idx(dy)
    scores = {round(float(w), 1): M.macro_f1(yi, w * ps + (1 - w) * pn) for w in np.linspace(0, 1, 11)}
    best = max(scores.values())
    ens.w = float(min((w for w, s in scores.items() if s >= best - 1e-9), key=lambda w: abs(w - 0.5)))
    from aip_ml.calibration import fit_temperature
    ens.temperature = fit_temperature(np.log(ens.w * ps + (1 - ens.w) * pn + 1e-9), yi)
    from aip_ml.models.stylo_xgb import design
    hum = [r for r in sp["train"] if r.label == "human"]
    ens.human_mean = design([r.text for r in hum], [r.lang for r in hum]).mean(0)
    models["ensemble"] = ens

    results = {}
    for name, m in models.items():
        rdir = os.path.join(a.out, name)
        os.makedirs(rdir, exist_ok=True)
        for s, rs in sp.items():
            t, l, _ = cols(rs)
            save_predictions(os.path.join(rdir, f"pred_{s}.csv"), rs, m.predict_proba(t, l))
        results[name] = report_for(*(os.path.join(rdir, f"pred_{s}.csv") for s in ("dev", "test", "unseen")), n_boot=500)
    json.dump(results, open(os.path.join(a.out, "h1_h2.json"), "w"), indent=2)
    md_tab = table(results)
    summ, rows = summary(sp, ens, a.out, results["ensemble"])
    ens.info = {"trained_on": "synthetic_v1", "python": sys.version.split()[0], "libraries": versions(), "n_train": len(sp["train"]), "n_dev": len(sp["dev"]),
                "threshold_fpr1": results["ensemble"]["threshold_from_dev"], "weight_stylo": ens.w,
                "temperature": ens.temperature, "dev_weight_scores": scores}
    os.makedirs(os.path.dirname(os.path.abspath(a.model_out)), exist_ok=True)
    ens.save(a.model_out)
    langs = {s: {l: sum(r.lang == l for r in rs) for l in ("en", "ru", "kk")} for s, rs in sp.items()}
    doc = f"""# Detector results on the SYNTHETIC corpus (synthetic_v1)

**These numbers describe synthetic texts made by `aip_ml/synth.py`, not real student reports,
real LLMs or real humanizer services. They show that the pipeline works and how the method
behaves on a humanizer it has never seen. They are not evidence of real-world accuracy.**

## Data
Generated {len(recs)} texts (EN/RU/KK × 6 topics × {a.n_per_topic} per class), {len(dropped)} near-duplicates removed.
Splits are by group (source × topic), so test topics are not in train. Held out completely: humanizer
`tool_c` and generator `gen_z` (split `unseen`).

| split | texts | EN | RU | KK |
|---|---|---|---|---|
""" + "\n".join(f"| {s} | {len(rs)} | {langs[s]['en']} | {langs[s]['ru']} | {langs[s]['kk']} |" for s, rs in sp.items()) + f"""

## Platform detector (ensemble) by language
Detection = AI score (P(ai) + P(ai_humanized)) at or above the operating threshold.

{summ}

## All models (H1, H2)
Weight of the stylometric branch in the ensemble: {ens.w} (chosen on dev; dev macro-F1 per weight: {scores}).

{md_tab}

## Reproducibility
Python {sys.version.split()[0]}; {versions()}.
Exact library versions matter: with other versions of scikit-learn / XGBoost / NumPy the
numbers can differ slightly (an independent re-run in another environment got ensemble macro-F1 0.997
and 97.9 % after tool_c; the likely cause is library versions, not verified). For an exact re-run install `backend/requirements-local.txt`.
The corpus itself is deterministic: compare the SHA-256 in corpus/manifest.json.

Run time: {time.time() - t0:.0f} s on CPU.
"""
    open(os.path.join(a.out, "RESULTS.md"), "w").write(doc)
    json.dump(rows, open(os.path.join(a.out, "summary_by_language.json"), "w"), indent=2)
    print(doc)


if __name__ == "__main__":
    main()
