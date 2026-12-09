"""Metrics for H1 and H2 (AIP-3, AIP-4).

Predictions are class probabilities in the order LABELS = (human, ai, ai_humanized).
The binary "AI score" used for detection rates is P(ai) + P(ai_humanized) = 1 - P(human).
"""
from __future__ import annotations

import numpy as np
from scipy.stats import fisher_exact
from sklearn.metrics import confusion_matrix, f1_score, precision_recall_fscore_support, roc_auc_score

LABELS = ("human", "ai", "ai_humanized")


def to_idx(labels) -> np.ndarray:
    m = {l: i for i, l in enumerate(LABELS)}
    return np.array([m[l] for l in labels])


def ai_score(probs: np.ndarray) -> np.ndarray:
    return 1.0 - probs[:, 0]


def macro_f1(y: np.ndarray, probs: np.ndarray) -> float:
    return float(f1_score(y, probs.argmax(1), average="macro", labels=[0, 1, 2], zero_division=0))


def per_class(y, probs) -> dict:
    p, r, f, s = precision_recall_fscore_support(y, probs.argmax(1), labels=[0, 1, 2], zero_division=0)
    return {LABELS[i]: {"precision": float(p[i]), "recall": float(r[i]), "f1": float(f[i]), "n": int(s[i])}
            for i in range(3)}


def threshold_at_fpr(human_scores: np.ndarray, fpr: float = 0.01) -> float:
    """Smallest threshold whose false-positive rate on human texts is <= fpr.

    Must be computed on a calibration split (dev), never on the test split."""
    s = np.sort(np.asarray(human_scores))
    if len(s) == 0:
        return 0.5
    k = int(np.floor(len(s) * (1 - fpr)))
    k = min(max(k, 0), len(s) - 1)
    return float(np.nextafter(s[k], np.inf))


def tpr_fpr_at(y: np.ndarray, scores: np.ndarray, thr: float) -> dict:
    is_ai = y != 0
    flagged = scores >= thr
    return {"threshold": thr,
            "tpr": float(flagged[is_ai].mean()) if is_ai.any() else float("nan"),
            "fpr": float(flagged[~is_ai].mean()) if (~is_ai).any() else float("nan"),
            "n_ai": int(is_ai.sum()), "n_human": int((~is_ai).sum())}


def ece(y: np.ndarray, probs: np.ndarray, bins: int = 15) -> float:
    """Expected calibration error of the top-label prediction."""
    conf = probs.max(1)
    correct = probs.argmax(1) == y
    edges = np.linspace(0, 1, bins + 1)
    e = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (conf > lo) & (conf <= hi)
        if m.any():
            e += m.mean() * abs(correct[m].mean() - conf[m].mean())
    return float(e)


def auroc_ovr(y, probs) -> dict:
    out = {}
    for i, l in enumerate(LABELS):
        yy = (y == i).astype(int)
        out[l] = float(roc_auc_score(yy, probs[:, i])) if 0 < yy.sum() < len(yy) else None
    yy = (y != 0).astype(int)
    out["ai_vs_human"] = float(roc_auc_score(yy, ai_score(probs))) if 0 < yy.sum() < len(yy) else None
    return out


def bootstrap_ci(fn, *arrays, n: int = 1000, seed: int = 0):
    rnd = np.random.default_rng(seed)
    m = len(arrays[0])
    vals = []
    for _ in range(n):
        idx = rnd.integers(0, m, m)
        try:
            v = fn(*(a[idx] for a in arrays))
        except ValueError:
            continue
        if v is not None and not np.isnan(v):
            vals.append(v)
    if not vals:
        return None
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def evaluate(y, probs, thr: float, n_boot: int = 1000) -> dict:
    s = ai_score(probs)
    return {
        "n": int(len(y)),
        "macro_f1": macro_f1(y, probs),
        "macro_f1_ci95": bootstrap_ci(macro_f1, y, probs, n=n_boot),
        "per_class": per_class(y, probs),
        "confusion": confusion_matrix(y, probs.argmax(1), labels=[0, 1, 2]).tolist(),
        "auroc": auroc_ovr(y, probs),
        "at_fpr_1pct": tpr_fpr_at(y, s, thr),
        "ece": ece(y, probs),
    }


def fpr_by_group(y, probs, groups, thr: float) -> dict:
    """False-positive rate on HUMAN texts per group (e.g. native / non_native, language)."""
    s = ai_score(probs)
    out = {}
    for g in sorted(set(groups)):
        m = (np.asarray(groups) == g) & (y == 0)
        if m.any():
            fp = int((s[m] >= thr).sum())
            out[g] = {"fpr": fp / int(m.sum()), "false_positives": fp, "n_human": int(m.sum()),
                      "fpr_argmax": float((probs[m].argmax(1) != 0).mean())}
    return out


def compare_fpr(a: dict, b: dict) -> dict:
    """Fisher exact test of FPR(a) vs FPR(b) at the operating threshold."""
    table = [[a["false_positives"], a["n_human"] - a["false_positives"]],
             [b["false_positives"], b["n_human"] - b["false_positives"]]]
    odds, p = fisher_exact(table)
    return {"fpr_a": a["fpr"], "fpr_b": b["fpr"], "difference": a["fpr"] - b["fpr"],
            "ratio": (a["fpr"] / b["fpr"]) if b["fpr"] else None, "fisher_p": float(p)}


def robustness(y, probs, humanizers, thr: float) -> dict:
    """Detection of AI text before vs after humanization, per humanizer.

    detection = flagged as AI (score >= thr); class recall shows whether the model also
    recognises the humanizer class."""
    s = ai_score(probs)
    pred = probs.argmax(1)
    hum = np.array([h or "" for h in humanizers])
    base = y == 1
    out = {"ai_original": {"n": int(base.sum()), "detection": float((s[base] >= thr).mean()) if base.any() else None}}
    for h in sorted(set(hum[y == 2])):
        m = (y == 2) & (hum == h)
        out[f"humanized:{h}"] = {
            "n": int(m.sum()), "detection": float((s[m] >= thr).mean()),
            "recall_as_humanized": float((pred[m] == 2).mean()),
            "missed_as_human": float((pred[m] == 0).mean()),
        }
        if out["ai_original"]["detection"] is not None:
            out[f"humanized:{h}"]["drop_vs_original"] = out["ai_original"]["detection"] - out[f"humanized:{h}"]["detection"]
    return out
