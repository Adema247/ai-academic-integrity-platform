"""SYNTHETIC three-class corpus in English, Russian and Kazakh (AIP-2, first iteration).

Why synthetic: the real corpus (student reports with consent + texts from real LLMs and real
humanizer services) is not collected yet. This generator lets the whole pipeline be built and
tested now, including the hard case the project is about: AI text after a humanizer.

How the classes are made (phrase banks in synth_bank.py):
  human         student-style text: personal experience, concrete numbers, hedges, uneven
                sentence length, informal links, occasional typos; plus a "formal human" variant
                (careful, non-native writer) so that formal style alone does not mean AI
  ai            three simulated generators (gen_x, gen_y, gen_z) with their own openers,
                connectives, "benefit" triads and summarising conclusions, uniform rhythm
  ai_humanized  an `ai` text passed through a simulated humanizer:
                  tool_a  synonym spinner: replaces AI-typical words, drops some connectives
                  tool_b  restructurer: splits sentences, adds casual fillers, personal phrases, typos
                  tool_c  paraphraser with its own dictionary + clause reordering (held out:
                          never seen in training, used to test robustness)
                Humanizers change the surface but keep the skeleton (topic sentence, fact list,
                benefit triads, conclusion), which is what the detector can still pick up.

The same facts are used by all classes, so topic words do not give the class away.
LIMITATION: results on this corpus show that the method works, not how it performs on real
texts. Real LLM and humanizer outputs must replace these before any claim in the thesis.
"""
from __future__ import annotations

import random
import re

from .corpus import Record
from .synth_bank import (AI, EXPERIENCE, FACTS, FILLERS, HUMAN, HUMAN_FORMAL, PARA, PERSONAL, SPIN,
                         TOPIC_NOUN, TOPICS)

GENERATORS = ["gen_x", "gen_y", "gen_z"]
HUMANIZERS = ["tool_a", "tool_b", "tool_c"]


def _cap(s: str) -> str:
    return s[:1].upper() + s[1:] if s else s


def _fill(rnd: random.Random, s: str, lang: str, topic: str, f: str = "", b: str = "") -> str:
    tn = TOPIC_NOUN[lang][topic]
    return (s.replace("{topic}", tn).replace("{Topic}", _cap(tn)).replace("{f}", f).replace("{F}", _cap(f))
            .replace("{b}", b).replace("{n}", str(rnd.choice([3, 4, 5, 7, 12, 15, 20, 40, 150, 2000])))
            .replace("{p}", str(rnd.randint(55, 93))))


def _typo(rnd: random.Random, word: str) -> str:
    if len(word) < 5 or not word.isalpha():
        return word
    i = rnd.randrange(1, len(word) - 2)
    op = rnd.random()
    if op < 0.4:
        return word[:i] + word[i + 1] + word[i] + word[i + 2:]  # swap
    if op < 0.7:
        return word[:i] + word[i + 1:]  # drop
    return word[:i] + word[i] + word[i:]  # double


def _typos(rnd: random.Random, text: str, rate: float) -> str:
    return " ".join(_typo(rnd, w) if rnd.random() < rate else w for w in text.split(" "))


def _words(paras: list[str]) -> int:
    return sum(len(p.split()) for p in paras)


# ------------------------------------------------------------------ human
def human_text(rnd: random.Random, lang: str, topic: str, target: int, formal: bool = False) -> str:
    h, hf = HUMAN[lang], HUMAN_FORMAL[lang]
    facts = FACTS[lang][topic][:]
    rnd.shuffle(facts)
    exp = EXPERIENCE[lang][topic][:]
    rnd.shuffle(exp)
    paras, cur = [], [_fill(rnd, rnd.choice(hf["openers"] if formal else h["openers"]), lang, topic)]
    fi = 0
    while _words(paras + [" ".join(cur)]) < target:
        r = rnd.random()
        if r < 0.35 and exp:
            s = _cap(_fill(rnd, exp.pop(), lang, topic)) + rnd.choice([".", ".", ".", "!"] if not formal else ["."])
        elif r < 0.7:
            f = facts[fi % len(facts)]
            fi += 1
            if formal and rnd.random() < 0.35:
                frame = rnd.choice(AI[lang][rnd.choice(GENERATORS)]["frames"])  # careful writers use them too
            elif formal and rnd.random() < 0.6:
                frame = "{F}."
            else:
                frame = rnd.choice(h["fact_frames"])
            s = _fill(rnd, frame, lang, topic, f=f, b=rnd.choice(AI[lang]["benefits"]))
        else:
            s = _fill(rnd, rnd.choice(hf["comments"] if formal else h["comments"]), lang, topic)
        if rnd.random() < (0.3 if formal else 0.25) and cur:
            link = rnd.choice(hf["links"] if formal else h["links"])
            s = f"{link} {s[:1].lower()}{s[1:]}" if s[1:2].islower() else f"{link} {s}"
        if not formal and rnd.random() < 0.08:
            s = s[:1].lower() + s[1:]  # lowercase sentence start
        cur.append(s)
        if len(cur) >= rnd.randint(2, 6):
            paras.append(" ".join(cur))
            cur = []
    if cur:
        paras.append(" ".join(cur))
    if not formal:
        paras[-1] += " " + rnd.choice(h["endings"])
    elif rnd.random() < 0.5:
        paras.append(_fill(rnd, rnd.choice(AI[lang][rnd.choice(GENERATORS)]["closers"]), lang, topic,
                           b=rnd.choice(AI[lang]["benefits"])))
    text = "\n\n".join(paras)
    if not formal:
        text = _typos(rnd, text, 0.012)
        if rnd.random() < 0.5:
            text = text.replace(", ", " ", rnd.randint(1, 3))  # missing commas
    return text


# ------------------------------------------------------------------ ai
def ai_text(rnd: random.Random, lang: str, topic: str, gen: str, target: int) -> str:
    g, benefits = AI[lang][gen], AI[lang]["benefits"]
    facts = FACTS[lang][topic][:]
    rnd.shuffle(facts)
    frames = g["frames"][:]
    paras = [[_fill(rnd, rnd.choice(g["openers"]), lang, topic, b=rnd.choice(benefits))]]
    fi = 0
    while _words([" ".join(p) for p in paras]) < target - 30:
        f = facts[fi % len(facts)]
        fi += 1
        s = _fill(rnd, frames[fi % len(frames)], lang, topic, f=f, b=rnd.choice(benefits))
        paras[-1].append(s)
        if len(paras[-1]) >= 3:  # regular paragraphs of three sentences
            paras.append([])
    paras = [p for p in paras if p]
    paras.append([_fill(rnd, rnd.choice(g["closers"]), lang, topic, b=rnd.choice(benefits))])
    return "\n\n".join(" ".join(p) for p in paras)


# ------------------------------------------------------------------ humanizers
def _sentences(text: str) -> list[list[str]]:
    return [re.split(r"(?<=[.!?])\s+", p.strip()) for p in text.split("\n\n") if p.strip()]


def _join(paras: list[list[str]]) -> str:
    return "\n\n".join(" ".join(s for s in p if s) for p in paras if any(p))


def humanize(rnd: random.Random, text: str, lang: str, tool: str) -> str:
    if tool == "tool_a":  # synonym spinner
        for k, v in SPIN[lang].items():
            if k in text and rnd.random() < 0.8:
                text = text.replace(k, v)
        paras = _sentences(text)
        for p in paras:
            for i, s in enumerate(p):
                if rnd.random() < 0.3 and "," in s[:25]:
                    head, tail = s.split(",", 1)
                    if len(head.split()) <= 3:
                        p[i] = _cap(tail.strip())
        return _join(paras)
    if tool == "tool_b":  # restructurer
        out = []
        for p in _sentences(text):
            q = []
            for s in p:
                a, _, b = s.partition(", ")
                if b and len(a.split()) >= 4 and len(s.split()) > 14 and rnd.random() < 0.6:
                    q += [a.rstrip(",") + ".", _cap(b)]
                else:
                    q.append(s)
            for i in range(len(q)):
                r = rnd.random()
                if r < 0.18:
                    q[i] = f"{rnd.choice(FILLERS[lang])} {q[i][:1].lower()}{q[i][1:]}"
                elif r < 0.26:
                    q[i] = f"{rnd.choice(PERSONAL[lang])} {q[i][:1].lower()}{q[i][1:]}"
                elif r < 0.36:
                    q[i] += " " + _fill(rnd, rnd.choice(HUMAN[lang]["comments"]), lang, "databases")
            out.append(q)
        return _typos(rnd, _join(out), 0.008)
    if tool == "tool_c":  # strong paraphraser (held out): own dictionary, simplification, reordering
        for k, v in PARA[lang].items():
            if k in text and rnd.random() < 0.85:
                text = text.replace(k, v)
        conj = {"en": "and", "ru": "и", "kk": "және"}[lang]
        # simplify "A, B and C" triads to one or two items, or reorder them
        def triad(m):
            r = rnd.random()
            if r < 0.4:
                return m.group(rnd.randint(1, 3))
            if r < 0.7:
                return f"{m.group(3)} {conj} {m.group(1)}"
            return m.group(0)
        text = re.sub(rf"(\w[\w-]*), (\w[\w-]*),? {conj} (\w[\w-]*)", triad, text)
        out = []
        for p in _sentences(text):
            q = []
            for s in p:  # drop short sentence-initial connective heads
                head, sep, tail = s.partition(", ")
                if sep and len(head.split()) <= 3 and rnd.random() < 0.6:
                    s = _cap(tail)
                q.append(s)
            r, i = [], 0
            while i < len(q):
                if i + 1 < len(q) and rnd.random() < 0.3:  # merge two sentences
                    r.append(q[i].rstrip(".!?") + " — " + q[i + 1][:1].lower() + q[i + 1][1:])
                    i += 2
                else:
                    r.append(q[i] if rnd.random() > 0.15 else f"{rnd.choice(PERSONAL[lang])} {q[i][:1].lower()}{q[i][1:]}")
                    i += 1
            out.append(r)
        text = _join(out)
        if lang == "en":
            text = re.sub(r"\b(the|a) (?=\w)", lambda m: "" if rnd.random() < 0.12 else m.group(0), text)
        return _typos(rnd, text, 0.01)
    raise ValueError(tool)


# ------------------------------------------------------------------ corpus
def synthetic_corpus(n_per_topic: int = 30, seed: int = 7, langs=("en", "ru", "kk")) -> list[Record]:
    """n_per_topic texts of each class for every language and topic."""
    rnd = random.Random(seed)
    out: list[Record] = []
    for lang in langs:
        for topic in TOPICS:
            for i in range(n_per_topic):
                target = rnd.randint(100, 320)
                formal = i % 4 == 3
                out.append(Record(f"{lang}-{topic}-h{i}", human_text(rnd, lang, topic, target, formal), "human", lang,
                                  "synthetic_students", topic, author=f"S-{i:03d}",
                                  native="non_native" if formal else rnd.choice(["native", "non_native"]),
                                  consent="synthetic", meta={"style": "formal" if formal else "casual"}))
                gen = GENERATORS[i % 3]
                ai = ai_text(rnd, lang, topic, gen, rnd.randint(110, 320))
                aid = f"{lang}-{topic}-a{i}"
                out.append(Record(aid, ai, "ai", lang, f"gen:{gen}", topic, generator=gen))
                tool = HUMANIZERS[i % 3]
                src = ai_text(rnd, lang, topic, gen, rnd.randint(150, 320))
                out.append(Record(f"{aid}-{tool}", humanize(rnd, src, lang, tool), "ai_humanized", lang,
                                  f"gen:{gen}", topic, generator=gen, humanizer=tool, parent_id=aid))
    return out
