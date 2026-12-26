"""Connects the backend to the detector from `ml/` (Ademi's models, AIP-3 / AIP-9).

The backend does not depend on model internals. Any object with
    predict_proba(texts: list[str], langs: list[str]) -> array [n, 3]   # human, ai, ai_humanized
can be used. By default the stylometric XGBoost model is loaded from DETECTOR_MODEL_PATH
(the `model.joblib` written by ml/scripts/train_stylo.py); `ml/` must be importable
(ML_PATH, or the Docker image that copies it).

If no model is configured the analysis is marked "model_not_configured". The backend never
invents a score.

Document-level result: the report is split into segments of about 150-300 words (the
reference list, captions and very short lines are left out), each segment is classified, and
the document probabilities are the length-weighted mean. Segments whose AI probability
(ai + ai_humanized) reaches the flag threshold are listed as highlighted fragments, with the
SHAP reasons when they are available. A segment-level view matters for humanized text:
humanizers rewrite unevenly, so some segments keep their AI signal.
"""
from __future__ import annotations

import logging
import os
import re
import sys
from dataclasses import dataclass
from functools import lru_cache

from ..config import settings
from .parsing import FIG_RE, REF_HEAD_RE, TABLE_CAP_RE

log = logging.getLogger(__name__)

LABELS = ["human", "ai", "ai_humanized"]
WORD_RE = re.compile(r"\w+", re.UNICODE)

MIN_WORDS_SEGMENT = 150
MAX_WORDS_SEGMENT = 300
MIN_WORDS_DOCUMENT = 80


@dataclass
class Segment:
    text: str
    words: int


def body_paragraphs(paragraphs: list[str]) -> list[str]:
    """Prose paragraphs only: stop at the reference list, drop captions, URLs and headings."""
    out = []
    for p in paragraphs:
        s = p.strip()
        if REF_HEAD_RE.match(s):
            break
        if not s or FIG_RE.match(s) or TABLE_CAP_RE.match(s) or s.startswith(("http://", "https://")):
            continue
        if len(WORD_RE.findall(s)) < 8:  # headings, list labels, page numbers
            continue
        out.append(s)
    return out


def segment(paragraphs: list[str]) -> list[Segment]:
    """Group paragraphs into segments of MIN..MAX words without cutting paragraphs,
    except that a paragraph longer than MAX is split at sentence boundaries."""
    units: list[str] = []
    for p in paragraphs:
        n = len(WORD_RE.findall(p))
        if n <= MAX_WORDS_SEGMENT:
            units.append(p)
            continue
        cur, cnt = [], 0
        for sent in re.split(r"(?<=[.!?…])\s+", p):
            cur.append(sent)
            cnt += len(WORD_RE.findall(sent))
            if cnt >= MIN_WORDS_SEGMENT:
                units.append(" ".join(cur))
                cur, cnt = [], 0
        if cur:
            units.append(" ".join(cur))
    segs: list[Segment] = []
    cur, cnt = [], 0
    for u in units:
        n = len(WORD_RE.findall(u))
        if cur and cnt + n > MAX_WORDS_SEGMENT:
            segs.append(Segment("\n\n".join(cur), cnt))
            cur, cnt = [], 0
        cur.append(u)
        cnt += n
        if cnt >= MIN_WORDS_SEGMENT:
            segs.append(Segment("\n\n".join(cur), cnt))
            cur, cnt = [], 0
    if cur:
        if segs and cnt < MIN_WORDS_SEGMENT // 2:
            last = segs.pop()
            segs.append(Segment(last.text + "\n\n" + "\n\n".join(cur), last.words + cnt))
        else:
            segs.append(Segment("\n\n".join(cur), cnt))
    return segs


@lru_cache(maxsize=1)
def load_detector():
    """Return the configured detector or None. Cached: the model is loaded once per process.

    The file is either an object with predict_proba (e.g. aip_ml EnsembleDetector saved with
    joblib) or the dict written by StyloXGB.save."""
    path = settings.detector_model_path
    if not path:
        return None
    if settings.ml_path and settings.ml_path not in sys.path:
        sys.path.insert(0, settings.ml_path)
    if not os.path.exists(path):
        log.error("Detector model file not found: %s", path)
        return None
    try:
        import joblib
        obj = joblib.load(path)
        if isinstance(obj, dict) and "model" in obj:
            from aip_ml.models.stylo_xgb import StyloXGB
            return StyloXGB.load(path)
        if hasattr(obj, "predict_proba"):
            return obj
        log.error("Unknown detector file format: %s", path)
    except Exception as e:  # missing aip_ml / incompatible library versions
        log.error("Cannot load detector %s: %s", path, e)
    return None


def _explain(detector, texts: list[str], langs: list[str]) -> list[list[str]]:
    """Plain-language reasons for flagged segments, when the detector can give them."""
    if hasattr(detector, "explain"):
        try:
            return [detector.explain(t, l) for t, l in zip(texts, langs)]
        except Exception as e:
            log.warning("Explanation failed: %s", e)
            return [[] for _ in texts]
    try:
        from aip_ml.explain import explain_texts
        from aip_ml.models.stylo_xgb import StyloXGB
    except ImportError:
        return [[] for _ in texts]
    if not isinstance(detector, StyloXGB):
        return [[] for _ in texts]
    try:
        return [[f"{r['text']} ({r['direction']})" for r in e["reasons"]]
                for e in explain_texts(detector, texts, langs, top_k=3)]
    except Exception as e:  # shap missing or incompatible: report without reasons
        log.warning("SHAP explanation failed: %s", e)
        return [[] for _ in texts]


def analyze_text(paragraphs: list[str], lang: str, detector=None,
                 threshold: float | None = None) -> dict:
    """Return the `analysis` part of a text report payload."""
    detector = detector if detector is not None else load_detector()
    threshold = settings.detector_flag_threshold if threshold is None else threshold
    if detector is None:
        return {"analysis": "model_not_configured",
                "analysis_note": "No detector model is configured on this server "
                                 "(DETECTOR_MODEL_PATH). No AI estimate was produced."}
    body = body_paragraphs(paragraphs)
    total = sum(len(WORD_RE.findall(p)) for p in body)
    if total < MIN_WORDS_DOCUMENT:
        return {"analysis": "too_short",
                "analysis_note": f"Only {total} words of prose were found; at least "
                                 f"{MIN_WORDS_DOCUMENT} are needed for an estimate."}
    segs = segment(body)
    texts = [s.text for s in segs]
    langs = [lang if lang in ("en", "ru", "kk") else "en"] * len(segs)
    probs = [list(map(float, p)) for p in detector.predict_proba(texts, langs)]
    weights = [s.words for s in segs]
    doc = [sum(p[k] * w for p, w in zip(probs, weights)) / sum(weights) for k in range(3)]
    flagged = [i for i, p in enumerate(probs) if p[1] + p[2] >= threshold]
    reasons = _explain(detector, [texts[i] for i in flagged], [langs[i] for i in flagged])
    fragments = []
    for j, i in enumerate(flagged):
        p = probs[i]
        cls = 2 if p[1] >= p[2] else 3  # 1-based index into CLASS_NAMES of the PDF report
        why = f"AI {p[1]:.0%}, AI+humanizer {p[2]:.0%}"
        if j < len(reasons) and reasons[j]:
            why += "; " + "; ".join(reasons[j])
        fragments.append([texts[i], cls, why])
    pct = [round(100 * x) for x in doc]
    pct[pct.index(max(pct))] += 100 - sum(pct)  # rounding: make the three add up to 100
    return {
        "analysis": "done",
        "probs": pct,
        "predicted": LABELS[max(range(3), key=lambda k: doc[k])],
        "segments": [{"words": s.words, "probs": [round(x, 4) for x in p]} for s, p in zip(segs, probs)],
        "fragments": fragments,
        "flag_threshold": threshold,
        "model": getattr(detector, "version", type(detector).__name__),
        "ai_total": pct[1] + pct[2],
        "human_total": pct[0],
        "analysis_note": "Estimate of the origin of the text, not proof. Academic and non-native "
                         "writing can look similar to AI text; the instructor decides.",
    }
