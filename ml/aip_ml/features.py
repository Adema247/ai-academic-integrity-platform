"""Multilingual stylometric features (EN / RU / KK) for the XGBoost branch (AIP-3).

Every feature has a human-readable name so that SHAP explanations (AIP-9) can be shown to
instructors. Features are length-normalised so that long and short texts are comparable.
"""
from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter

import numpy as np

WORD_RE = re.compile(r"[^\W\d_]+(?:[-'][^\W\d_]+)*", re.UNICODE)
SENT_RE = re.compile(r"(?<=[.!?…])\s+(?=[A-ZА-ЯЁӘҒҚҢӨҰҮҺІ0-9«\"(])")

FUNCTION_WORDS = {
    "en": "the a an of to in and or but is are was were be been it this that these those with for on as by at from not".split(),
    "ru": "и в во не на с со что как а но или по к ко из у за от до о об это этот эта эти то же ли бы для при".split(),
    "kk": "және мен бен пен да де та те бұл осы ол бір үшін туралы арқылы сияқты емес ғана әр барлық".split(),
}
# discourse connectives typical of LLM academic prose (and of good academic prose: weak signal)
CONNECTIVES = {
    "en": ["furthermore", "moreover", "additionally", "in conclusion", "overall", "however",
           "therefore", "thus", "notably", "it is important to note", "in summary", "consequently"],
    "ru": ["кроме того", "более того", "таким образом", "в заключение", "следовательно", "однако",
           "важно отметить", "в целом", "в частности", "тем самым", "помимо этого"],
    "kk": ["сонымен қатар", "алайда", "демек", "қорыта келгенде", "сондықтан", "атап айтқанда",
           "жалпы алғанда", "бұдан басқа", "осылайша"],
}
FIRST_PERSON = {
    "en": r"\b(i|me|my|we|our|us)\b",
    "ru": r"\b(я|мне|меня|мой|моя|мы|нам|нас|наш|наша)\b",
    "kk": r"\b(мен|менің|маған|біз|біздің|бізге)\b",
}
HEDGES = {
    "en": r"\b(maybe|perhaps|probably|i think|seems|kind of|sort of|actually)\b",
    "ru": r"\b(наверное|возможно|кажется|по-моему|вроде|как бы|честно говоря)\b",
    "kk": r"\b(мүмкін|шамасы|меніңше|сияқты|бәлкім)\b",
}

FEATURE_NAMES = [
    "n_words_log", "mean_word_len", "std_word_len", "long_word_ratio",
    "mean_sent_len", "std_sent_len", "burstiness", "short_sent_ratio",
    "type_token_ratio", "mattr_50", "hapax_ratio", "top10_word_share",
    "function_word_ratio", "connective_rate", "first_person_rate", "hedge_rate",
    "comma_rate", "semicolon_colon_rate", "dash_rate", "paren_rate", "quote_rate",
    "question_excl_rate", "ellipsis_rate", "digit_ratio", "upper_ratio",
    "paragraph_len_cv", "bigram_repeat_rate", "sent_start_repeat", "char_entropy",
    "typo_like_rate",
]

READABLE = {
    "n_words_log": "text length", "mean_word_len": "average word length",
    "std_word_len": "variation of word length", "long_word_ratio": "share of long words",
    "mean_sent_len": "average sentence length", "std_sent_len": "variation of sentence length",
    "burstiness": "unevenness of sentence lengths", "short_sent_ratio": "share of short sentences",
    "type_token_ratio": "vocabulary variety", "mattr_50": "vocabulary variety (moving window)",
    "hapax_ratio": "share of words used once", "top10_word_share": "share of the 10 most frequent words",
    "function_word_ratio": "share of function words", "connective_rate": "formal connectives (furthermore, таким образом...)",
    "first_person_rate": "first-person words (I, we, я, мы...)", "hedge_rate": "hedges (maybe, кажется...)",
    "comma_rate": "commas", "semicolon_colon_rate": "semicolons and colons", "dash_rate": "dashes",
    "paren_rate": "parentheses", "quote_rate": "quotation marks", "question_excl_rate": "questions and exclamations",
    "ellipsis_rate": "ellipses", "digit_ratio": "digits", "upper_ratio": "capital letters",
    "paragraph_len_cv": "variation of paragraph length", "bigram_repeat_rate": "repeated word pairs",
    "sent_start_repeat": "repeated sentence openings", "char_entropy": "character variety",
    "typo_like_rate": "typo-like tokens (doubled letters, lowercase sentence starts)",
}


def sentences(text: str) -> list[str]:
    return [s for s in SENT_RE.split(text.strip()) if s.strip()]


def _rate(count: int, n: int, per: int = 100) -> float:
    return per * count / n if n else 0.0


def extract(text: str, lang: str) -> np.ndarray:
    lang = lang if lang in FUNCTION_WORDS else "en"
    t = unicodedata.normalize("NFC", text)
    low = t.lower()
    words = WORD_RE.findall(low)
    n = max(len(words), 1)
    wl = np.array([len(w) for w in words] or [0])
    sents = sentences(t)
    sl = np.array([len(WORD_RE.findall(s)) for s in sents] or [0])
    cnt = Counter(words)
    win = 50
    mattr = (np.mean([len(set(words[i:i + win])) / win for i in range(0, max(n - win, 0) + 1, 10)])
             if n >= win else len(cnt) / n)
    paras = [p for p in re.split(r"\n\s*\n", t) if p.strip()]
    pl = np.array([len(p.split()) for p in paras] or [0])
    bigrams = Counter(zip(words, words[1:]))
    starts = Counter(" ".join(WORD_RE.findall(s.lower())[:2]) for s in sents)
    chars = Counter(c for c in low if not c.isspace())
    tot_c = sum(chars.values()) or 1
    nchar = max(len(t), 1)
    conn = sum(low.count(c) for c in CONNECTIVES[lang])
    typo = len(re.findall(r"([^\W\d_])\1\1", low)) + sum(1 for s in sents if s[:1].islower())
    f = {
        "n_words_log": math.log1p(n),
        "mean_word_len": float(wl.mean()), "std_word_len": float(wl.std()),
        "long_word_ratio": float((wl >= 10).mean()),
        "mean_sent_len": float(sl.mean()), "std_sent_len": float(sl.std()),
        "burstiness": float((sl.std() - sl.mean()) / (sl.std() + sl.mean())) if sl.sum() else 0.0,
        "short_sent_ratio": float((sl <= 8).mean()),
        "type_token_ratio": len(cnt) / n, "mattr_50": float(mattr),
        "hapax_ratio": sum(1 for v in cnt.values() if v == 1) / n,
        "top10_word_share": sum(v for _, v in cnt.most_common(10)) / n,
        "function_word_ratio": sum(cnt[w] for w in FUNCTION_WORDS[lang]) / n,
        "connective_rate": _rate(conn, n),
        "first_person_rate": _rate(len(re.findall(FIRST_PERSON[lang], low)), n),
        "hedge_rate": _rate(len(re.findall(HEDGES[lang], low)), n),
        "comma_rate": _rate(t.count(","), n), "semicolon_colon_rate": _rate(t.count(";") + t.count(":"), n),
        "dash_rate": _rate(t.count("—") + t.count("–") + t.count(" - "), n),
        "paren_rate": _rate(t.count("("), n),
        "quote_rate": _rate(sum(t.count(q) for q in "\"«»“”"), n),
        "question_excl_rate": _rate(t.count("?") + t.count("!"), n),
        "ellipsis_rate": _rate(t.count("...") + t.count("…"), n),
        "digit_ratio": sum(c.isdigit() for c in t) / nchar,
        "upper_ratio": sum(c.isupper() for c in t) / nchar,
        "paragraph_len_cv": float(pl.std() / pl.mean()) if pl.mean() else 0.0,
        "bigram_repeat_rate": sum(v - 1 for v in bigrams.values() if v > 1) / n,
        "sent_start_repeat": sum(v - 1 for v in starts.values() if v > 1) / max(len(sents), 1),
        "char_entropy": -sum((v / tot_c) * math.log2(v / tot_c) for v in chars.values()),
        "typo_like_rate": _rate(typo, n),
    }
    return np.array([f[k] for k in FEATURE_NAMES], dtype=np.float32)


def matrix(texts: list[str], langs: list[str]) -> np.ndarray:
    return np.vstack([extract(t, l) for t, l in zip(texts, langs)])
