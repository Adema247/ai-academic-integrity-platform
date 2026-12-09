"""Stylometric features + XGBoost, three classes (AIP-3). Runs on CPU in seconds."""
from __future__ import annotations

import json

import joblib
import numpy as np
from xgboost import XGBClassifier

from ..features import FEATURE_NAMES, matrix
from ..metrics import LABELS, to_idx

LANG_CODE = {"en": 0, "ru": 1, "kk": 2}


def design(texts, langs) -> np.ndarray:
    X = matrix(texts, langs)
    lang = np.array([[LANG_CODE.get(l, 0)] for l in langs], dtype=np.float32)
    return np.hstack([X, lang])


COLUMNS = FEATURE_NAMES + ["language"]


class StyloXGB:
    def __init__(self, **params):
        defaults = dict(n_estimators=400, max_depth=4, learning_rate=0.05, subsample=0.9,
                        colsample_bytree=0.8, min_child_weight=2, reg_lambda=1.0,
                        objective="multi:softprob", num_class=3, eval_metric="mlogloss",
                        tree_method="hist", random_state=42, n_jobs=2)
        defaults.update(params)
        self.model = XGBClassifier(**defaults)
        self.temperature = 1.0

    def fit(self, texts, langs, labels, dev=None):
        X, y = design(texts, langs), to_idx(labels)
        # balance classes: each class gets the same total weight
        counts = np.bincount(y, minlength=3)
        w = (len(y) / (3 * np.maximum(counts, 1)))[y]
        kw = {}
        if dev is not None:
            kw["eval_set"] = [(design(dev[0], dev[1]), to_idx(dev[2]))]
            kw["verbose"] = False
        self.model.fit(X, y, sample_weight=w, **kw)
        if dev is not None:
            from ..calibration import fit_temperature
            self.temperature = fit_temperature(np.log(self._raw(dev[0], dev[1]) + 1e-9), to_idx(dev[2]))
        return self

    def _raw(self, texts, langs):
        return self.model.predict_proba(design(texts, langs))

    def predict_proba(self, texts, langs) -> np.ndarray:
        from ..calibration import apply_temperature
        return apply_temperature(np.log(self._raw(texts, langs) + 1e-9), self.temperature)

    def save(self, path: str):
        joblib.dump({"model": self.model, "temperature": self.temperature,
                     "columns": COLUMNS, "labels": LABELS}, path)

    @classmethod
    def load(cls, path: str) -> "StyloXGB":
        d = joblib.load(path)
        obj = cls.__new__(cls)
        obj.model, obj.temperature = d["model"], d["temperature"]
        return obj

    def describe(self) -> str:
        return json.dumps({k: v for k, v in self.model.get_params().items()
                           if k in ("n_estimators", "max_depth", "learning_rate")})
