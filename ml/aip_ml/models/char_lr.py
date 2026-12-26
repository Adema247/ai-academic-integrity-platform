"""Character and word n-gram TF-IDF + multinomial logistic regression (AIP-3).

Language-independent: character n-grams work the same way for English, Russian and Kazakh
and catch phrase-level habits of generators ("it is important to note", "кроме того",
"атап өту маңызды") that survive light humanizing. Its coefficients give phrase-level
explanations for the teacher report.
"""
from __future__ import annotations

import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from ..metrics import to_idx


class CharLR:
    def __init__(self, C: float = 4.0, max_features: int = 150_000):
        self.char = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True,
                                    max_features=max_features)
        self.word = TfidfVectorizer(analyzer="word", ngram_range=(1, 3), min_df=2, sublinear_tf=True,
                                    token_pattern=r"(?u)\b\w+\b", max_features=max_features // 2)
        self.clf = LogisticRegression(C=C, max_iter=3000, class_weight="balanced")

    def _x(self, texts, fit=False):
        if fit:
            return hstack([self.char.fit_transform(texts), self.word.fit_transform(texts)]).tocsr()
        return hstack([self.char.transform(texts), self.word.transform(texts)]).tocsr()

    def fit(self, texts, langs, labels):
        self.clf.fit(self._x(texts, fit=True), to_idx(labels))
        return self

    def predict_proba(self, texts, langs=None) -> np.ndarray:
        return self.clf.predict_proba(self._x(texts))

    def top_phrases(self, text: str, k: int = 4) -> list[tuple[str, float]]:
        """Word n-grams of `text` that push the prediction most towards AI (both AI classes)."""
        xw = self.word.transform([text])
        n_char = len(self.char.vocabulary_)
        coef = self.clf.coef_  # [3, n_char + n_word]
        towards_ai = (coef[1, n_char:] + coef[2, n_char:]) / 2 - coef[0, n_char:]
        idx = xw.nonzero()[1]
        if not len(idx):
            return []
        contrib = np.asarray(xw[0, idx].todense()).ravel() * towards_ai[idx]
        names = self.word.get_feature_names_out()
        order = np.argsort(-contrib)
        out, seen = [], set()
        for j in order:
            if contrib[j] <= 0 or len(out) >= k:
                break
            ph = names[idx[j]]
            if " " not in ph and len(ph) < 6:  # short single words ("того", "the") explain nothing
                continue
            if any(ph in s or s in ph for s in seen):
                continue
            seen.add(ph)
            out.append((ph, float(contrib[j])))
        return out
