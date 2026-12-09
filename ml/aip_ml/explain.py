"""Explanations for the teacher report (AIP-9).

* Text-level: SHAP values of the stylometric XGBoost branch -> the 3-5 features that moved
  the prediction most, phrased in plain language ("formal connectives (furthermore...) are
  much more frequent than in human texts of the training set").
* Global: mean |SHAP| per feature over a split, for the thesis (which signals the model uses).

The output matches the backend's report payload: `payload["explanation"]`.
"""
from __future__ import annotations

import numpy as np

from .features import READABLE
from .metrics import LABELS
from .models.stylo_xgb import COLUMNS, StyloXGB, design

READABLE_ALL = {**READABLE, "language": "language of the text"}


def _explainer(model: StyloXGB):
    import shap
    return shap.TreeExplainer(model.model)


def _as_3d(sv) -> np.ndarray:
    """Normalise SHAP output to [n_samples, n_features, n_classes]."""
    if isinstance(sv, list):
        return np.stack(sv, -1)
    sv = np.asarray(sv)
    return sv if sv.ndim == 3 else sv[..., None]


def explain_texts(model: StyloXGB, texts, langs, reference_X: np.ndarray | None = None,
                  top_k: int = 4) -> list[dict]:
    X = design(texts, langs)
    sv = _as_3d(_explainer(model).shap_values(X))
    probs = model.predict_proba(texts, langs)
    ref_mean = reference_X.mean(0) if reference_X is not None else None
    out = []
    for i in range(len(texts)):
        cls = int(probs[i].argmax())
        # contribution towards "AI" overall = towards ai + ai_humanized, against human
        towards_ai = sv[i, :, 1] + sv[i, :, 2] - 2 * sv[i, :, 0] if sv.shape[2] == 3 else sv[i, :, 0]
        order = np.argsort(-np.abs(towards_ai))[:top_k]
        reasons = []
        for j in order:
            if COLUMNS[j] == "language":
                continue
            direction = "towards AI" if towards_ai[j] > 0 else "towards human"
            cmp = ""
            if ref_mean is not None:
                cmp = " (higher than typical human texts)" if X[i, j] > ref_mean[j] else " (lower than typical human texts)"
            reasons.append({"feature": COLUMNS[j], "text": f"{READABLE_ALL[COLUMNS[j]]}{cmp}",
                            "value": float(X[i, j]), "shap_towards_ai": float(towards_ai[j]),
                            "direction": direction})
        out.append({"predicted": LABELS[cls], "probs": [round(float(p), 4) for p in probs[i]],
                    "reasons": reasons,
                    "note": "Style signals only. Academic or non-native writing can look similar; "
                            "this is evidence for the instructor, not proof."})
    return out


def global_importance(model: StyloXGB, texts, langs) -> list[tuple[str, float]]:
    sv = _as_3d(_explainer(model).shap_values(design(texts, langs)))
    imp = np.abs(sv).sum(2).mean(0)
    return sorted(((COLUMNS[j], float(imp[j])) for j in range(len(COLUMNS))), key=lambda t: -t[1])


def save_summary_plot(model: StyloXGB, texts, langs, path: str, cls: int = 1) -> str:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import shap
    X = design(texts, langs)
    sv = _as_3d(_explainer(model).shap_values(X))
    shap.summary_plot(sv[:, :, cls], X, feature_names=[READABLE_ALL[c] for c in COLUMNS], show=False, max_display=15)
    plt.title(f"SHAP values for class '{LABELS[cls]}' (stylometric XGBoost)")
    plt.tight_layout()
    plt.savefig(path, dpi=150)
    plt.close()
    return path
