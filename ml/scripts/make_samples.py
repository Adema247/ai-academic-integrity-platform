"""Sample student reports (DOCX) for the demo: for each language a human-written, an AI, an
AI + humanizer (tool_c, the humanizer the detector never saw in training) and a mixed report
(human text with AI paragraphs pasted in). SYNTHETIC texts from aip_ml/synth.py, new seed.

  python scripts/make_samples.py --out ../samples
"""
import argparse
import os
import random
import sys

import docx

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from aip_ml.synth import ai_text, human_text, humanize  # noqa: E402

TITLE = {"en": "Lab report: {t}", "ru": "Отчёт по лабораторной работе: {t}", "kk": "Зертханалық жұмыс бойынша есеп: {t}"}
TOPIC = {"en": ("databases", "database design"), "ru": ("cybersecurity", "кибербезопасность"),
         "kk": ("web_development", "веб-әзірлеу")}
REFS = {
 "en": ["References",
        "[1] E. M. Bender, T. Gebru, A. McMillan-Major and S. Shmitchell, \"On the dangers of stochastic parrots: Can language models be too big?\", "
        "in Proc. ACM FAccT, 2021, doi: 10.1145/3442188.3445922.",
        "[2] PostgreSQL Global Development Group, \"PostgreSQL documentation\", https://www.postgresql.org/docs/"],
 "ru": ["Список литературы",
        "[1] W. Liang, M. Yuksekgonul, Y. Mao, E. Wu and J. Zou, \"GPT detectors are biased against non-native English writers\", "
        "Patterns, vol. 4, no. 7, 2023, doi: 10.1016/j.patter.2023.100779.",
        "[2] Закон Республики Казахстан «О персональных данных и их защите» № 94-V, https://adilet.zan.kz/rus/docs/Z1300000094"],
 "kk": ["Пайдаланылған әдебиеттер",
        "[1] K. Krishna, Y. Song, M. Karpinska, J. Wieting and M. Iyyer, \"Paraphrasing evades detectors of AI-generated text, but retrieval is an effective defense\", "
        "in Proc. NeurIPS, 2023, doi: 10.48550/arXiv.2303.13408.",
        "[2] MDN Web Docs, \"HTTP\", https://developer.mozilla.org/en-US/docs/Web/HTTP"],
}
NAMES = {"human": "human", "ai": "AI", "humanized": "AI_humanized", "mixed": "mixed"}


def paras(text):
    return [p for p in text.split("\n\n") if p.strip()]


def write(path, title, body, lang):
    d = docx.Document()
    d.add_heading(title, level=1)
    for p in body:
        d.add_paragraph(p)
    for r in REFS[lang]:
        d.add_paragraph(r)
    d.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rnd = random.Random(2026)
    for lang in ("en", "ru", "kk"):
        topic, tname = TOPIC[lang]
        title = TITLE[lang].format(t=tname)
        docs = {
            "human": paras(human_text(rnd, lang, topic, 420)),
            "ai": paras(ai_text(rnd, lang, topic, "gen_y", 420)),
            "humanized": paras(humanize(rnd, ai_text(rnd, lang, topic, "gen_x", 420), lang, "tool_c")),
        }
        h = paras(human_text(rnd, lang, topic, 260))
        docs["mixed"] = h[: len(h) // 2] + paras(ai_text(rnd, lang, topic, "gen_x", 200)) + h[len(h) // 2:]
        for kind, body in docs.items():
            write(os.path.join(a.out, f"Report_{lang.upper() if lang != 'kk' else 'KZ'}_{NAMES[kind]}.docx"), title, body, lang)
    open(os.path.join(a.out, "README.txt"), "w", encoding="utf-8").write(
        "SYNTHETIC sample reports for the demo (made by ml/scripts/make_samples.py, not real students).\n"
        "Report_XX_human        - student-style text\n"
        "Report_XX_AI           - AI-style text\n"
        "Report_XX_AI_humanized - AI text after humanizer tool_c, which the detector never saw in training\n"
        "Report_XX_mixed        - human text with AI paragraphs pasted in the middle\n"
        "XX = EN (English), RU (Russian), KZ (Kazakh)\n")
    print(sorted(os.listdir(a.out)))


if __name__ == "__main__":
    main()
