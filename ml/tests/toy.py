"""SYNTHETIC toy corpus for tests only. Template texts with exaggerated style differences.
It shows that the pipeline runs; numbers obtained on it mean nothing."""
import random

from aip_ml.corpus import Record

TOPICS = ["databases", "networks", "ethics", "statistics", "security", "ux"]
W = {
 "en": dict(
   human=["i think", "honestly the lab was hard", "we tried it twice", "my results were a bit off", "not sure why",
          "it worked after we fixed the cable", "the teacher said", "we spent like two hours", "maybe next time"],
   ai=["furthermore, it is important to note that", "moreover, the analysis demonstrates", "in conclusion, the approach ensures",
       "consequently, the framework provides", "additionally, the results highlight", "overall, this comprehensive study"],
   filler="the {t} system uses data and methods to process information for users in the course"),
 "ru": dict(
   human=["я думаю", "честно говоря было сложно", "мы пробовали два раза", "у меня вышло немного не так", "кажется",
          "заработало после того как", "преподаватель сказал", "мы потратили часа два", "наверное в следующий раз"],
   ai=["кроме того, важно отметить, что", "таким образом, анализ демонстрирует", "в заключение, подход обеспечивает",
       "следовательно, данная модель позволяет", "более того, результаты подчеркивают", "в целом, комплексное исследование"],
   filler="система {t} использует данные и методы для обработки информации пользователей в рамках курса"),
 "kk": dict(
   human=["меніңше", "шынымды айтсам қиын болды", "біз екі рет көрдік", "менде сәл басқаша шықты", "мүмкін",
          "кабельді түзеткен соң жұмыс істеді", "оқытушы айтты", "екі сағаттай уақыт кетті", "бәлкім келесі жолы"],
   ai=["сонымен қатар, атап өту маңызды", "осылайша, талдау көрсетеді", "қорыта келгенде, тәсіл қамтамасыз етеді",
       "сондықтан, бұл модель мүмкіндік береді", "бұдан басқа, нәтижелер айқындайды", "жалпы алғанда, кешенді зерттеу"],
   filler="{t} жүйесі курс аясында пайдаланушылар ақпаратын өңдеу үшін деректер мен әдістерді қолданады"),
}


def _text(rnd, lang, kind, topic):
    w = W[lang]
    sents = []
    while sum(len(s.split()) for s in sents) < 110:
        if kind == "human":
            s = rnd.choice(w["human"]) + " " + " ".join(w["filler"].format(t=topic).split()[: rnd.randint(2, 14)])
            s = s[0].upper() + s[1:] + rnd.choice([".", ".", "!", "...", "?"])
        elif kind == "ai":
            s = rnd.choice(w["ai"]) + " " + w["filler"].format(t=topic) + ", " + w["filler"].format(t=topic)[:40]
            s = s[0].upper() + s[1:] + "."
        else:  # humanized: AI skeleton with shorter, varied sentences
            base = rnd.choice(w["ai"]).split(",")[-1].strip() + " " + " ".join(w["filler"].format(t=topic).split()[: rnd.randint(4, 12)])
            s = base[0].upper() + base[1:] + rnd.choice([".", ".", "!"])
        sents.append(s)
    return " ".join(sents)


def toy_corpus(n_per=12, seed=0):
    rnd = random.Random(seed)
    out = []
    for lang in ("en", "ru", "kk"):
        for topic in TOPICS:
            for i in range(n_per):
                hid = f"{lang}-{topic}-h{i}"
                out.append(Record(hid, _text(rnd, lang, "human", topic), "human", lang, f"uni_{i % 3}", topic,
                                  author=f"S-{i:03d}", native=rnd.choice(["native", "non_native"]), consent="toy"))
                gen = ["gpt", "claude", "qwen"][i % 3]
                aid = f"{lang}-{topic}-a{i}"
                out.append(Record(aid, _text(rnd, lang, "ai", topic), "ai", lang, f"gen:{gen}", topic, generator=gen))
                hum = ["tool_a", "tool_b"][i % 2]
                out.append(Record(f"{aid}-{hum}", _text(rnd, lang, "humanized", topic), "ai_humanized", lang,
                                  f"gen:{gen}", topic, generator=gen, humanizer=hum, parent_id=aid))
    return out
