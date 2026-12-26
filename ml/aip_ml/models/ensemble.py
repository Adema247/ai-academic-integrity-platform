"""Detector used by the platform: stylometric XGBoost + character/word n-gram logistic
regression, probabilities averaged with a weight chosen on the dev split, then temperature
calibrated (AIP-3, AIP-9).

The two branches fail differently: n-grams catch phrase habits, stylometry catches rhythm and
structure (sentence-length variation, connective rate, repetition) that a synonym-replacing
humanizer does not change. Averaging them makes the detector less dependent on either.

`explain(text, lang)` returns plain-language reasons for the teacher report:
style features from XGBoost's own SHAP values (pred_contribs, no extra library) and the
phrases with the largest weight towards AI.
"""
from __future__ import annotations

import joblib
import numpy as np
import xgboost as xgb

from ..calibration import apply_temperature, fit_temperature
from ..features import READABLE
from ..metrics import macro_f1, to_idx
from .char_lr import CharLR
from .stylo_xgb import COLUMNS, StyloXGB, design


class EnsembleDetector:
    version = "ensemble-v1"

    def __init__(self):
        self.stylo = StyloXGB()
        self.ngram = CharLR()
        self.w = 0.5
        self.temperature = 1.0
        self.info: dict = {}
        self.human_mean = None  # mean stylometric features of human training texts

    def fit(self, train, dev):
        t, l, y = train
        self.stylo.fit(t, l, y, dev=dev)
        self.ngram.fit(t, l, y)
        dt, dl, dy = dev
        ps, pn = self.stylo.predict_proba(dt, dl), self.ngram.predict_proba(dt, dl)
        yi = to_idx(dy)
        scores = {w: macro_f1(yi, w * ps + (1 - w) * pn) for w in np.linspace(0, 1, 11)}
        best = max(scores.values())
        # among equally good weights prefer the most balanced one
        self.w = float(min((w for w, s in scores.items() if s >= best - 1e-9), key=lambda w: abs(w - 0.5)))
        self.human_mean = design([x for x, c in zip(t, y) if c == "human"], [x for x, c in zip(l, y) if c == "human"]).mean(0)
        mix = self.w * ps + (1 - self.w) * pn
        self.temperature = fit_temperature(np.log(mix + 1e-9), yi)
        return self

    def _mix(self, texts, langs):
        return self.w * self.stylo.predict_proba(texts, langs) + (1 - self.w) * self.ngram.predict_proba(texts, langs)

    def predict_proba(self, texts, langs) -> np.ndarray:
        return apply_temperature(np.log(self._mix(texts, langs) + 1e-9), self.temperature)

    def explain(self, text: str, lang: str, k: int = 3) -> list[str]:
        X = design([text], [lang])
        contrib = self.stylo.model.get_booster().predict(xgb.DMatrix(X), pred_contribs=True)
        contrib = np.asarray(contrib)
        if contrib.ndim == 3:  # [n, classes, features + bias]
            c = contrib[0, :, :-1]
            towards_ai = (c[1] + c[2]) / 2 - c[0]
        else:
            towards_ai = contrib[0, :-1]
        reasons = []
        for j in np.argsort(-towards_ai)[: k + 1]:
            if COLUMNS[j] == "language" or towards_ai[j] <= 0:
                continue
            name = READABLE[COLUMNS[j]]
            hm = getattr(self, "human_mean", None)
            if hm is not None:
                count_like = "rate" in COLUMNS[j] or "ratio" in COLUMNS[j]
                cmp = ("more" if X[0, j] > hm[j] else "fewer") if count_like else ("higher" if X[0, j] > hm[j] else "lower")
                reasons.append(f"{cmp} {name} than in typical human texts")
            else:
                reasons.append(f"style: {name}")
            if len(reasons) >= k:
                break
        phrases = [p for p, _ in self.ngram.top_phrases(text, k)]
        if phrases:
            reasons.append("phrases typical of AI text: " + ", ".join(f"“{p}”" for p in phrases))
        return reasons

    def save(self, path: str):
        joblib.dump(self, path, compress=3)

    @staticmethod
    def load(path: str) -> "EnsembleDetector":
        return joblib.load(path)
