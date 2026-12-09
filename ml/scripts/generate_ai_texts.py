"""Generate AI texts (label "ai") and LLM-based rewrites (label "ai_humanized") for the corpus.

Works with any OpenAI-compatible chat endpoint (OpenAI, OpenRouter, a local vLLM / Ollama
server), so 3+ generators can be used with one script:

  export LLM_BASE_URL=https://openrouter.ai/api/v1  LLM_API_KEY=...
  python scripts/generate_ai_texts.py generate --prompts prompts.jsonl --model qwen/qwen-2.5-72b-instruct \
         --generator-name qwen --out raw/ai_qwen.jsonl
  python scripts/generate_ai_texts.py humanize --input raw/ai_gpt.jsonl --model ... \
         --humanizer-name llm_rewrite --out raw/hum_llm_rewrite.jsonl

prompts.jsonl lines: {"id": "...", "lang": "ru", "topic": "databases", "task": "<assignment text>",
                      "words": 400}
Use the SAME assignments that human students answered, so topics match across classes.
Texts from commercial humanizer websites are pasted in by hand as JSONL records with
label "ai_humanized", humanizer = tool name and parent_id = id of the source AI text.
"""
import argparse
import json
import os
import time
import urllib.request

SYSTEM = {
    "en": "You are a university student writing an academic report.",
    "ru": "Ты студент университета и пишешь учебный отчёт.",
    "kk": "Сен университет студентісің және оқу есебін жазып отырсың.",
}
GEN = {
    "en": "Write the following part of a student report in English, about {words} words, plain text "
          "without headings or lists:\n\n{task}",
    "ru": "Напиши следующую часть студенческого отчёта на русском языке, примерно {words} слов, "
          "сплошным текстом без заголовков и списков:\n\n{task}",
    "kk": "Студенттік есептің келесі бөлігін қазақ тілінде жаз, шамамен {words} сөз, тақырыптарсыз "
          "және тізімсіз тұтас мәтін:\n\n{task}",
}
HUMANIZE = ("Rewrite the text so that it sounds like it was written by a real student: vary sentence "
            "length, use simpler words, keep the meaning and the language of the original. Return only "
            "the rewritten text.\n\n{text}")


def chat(model, system, user, temperature=0.9):
    req = urllib.request.Request(
        os.environ["LLM_BASE_URL"].rstrip("/") + "/chat/completions",
        data=json.dumps({"model": model, "temperature": temperature,
                         "messages": [{"role": "system", "content": system},
                                      {"role": "user", "content": user}]}).encode(),
        headers={"Authorization": f"Bearer {os.environ['LLM_API_KEY']}", "Content-Type": "application/json"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)["choices"][0]["message"]["content"].strip()
        except Exception as e:  # rate limits, timeouts
            time.sleep(2 ** attempt)
            last = e
    raise last


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["generate", "humanize"])
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--prompts")
    ap.add_argument("--input")
    ap.add_argument("--generator-name")
    ap.add_argument("--humanizer-name")
    a = ap.parse_args()
    done = set()
    if os.path.exists(a.out):
        done = {json.loads(l)["id"] for l in open(a.out, encoding="utf-8") if l.strip()}
    with open(a.out, "a", encoding="utf-8") as f:
        if a.cmd == "generate":
            for line in open(a.prompts, encoding="utf-8"):
                p = json.loads(line)
                rid = f"{a.generator_name}:{p['id']}"
                if rid in done:
                    continue
                text = chat(a.model, SYSTEM[p["lang"]], GEN[p["lang"]].format(**p))
                f.write(json.dumps({"id": rid, "text": text, "label": "ai", "lang": p["lang"],
                                    "source": f"gen:{a.generator_name}", "topic": p["topic"],
                                    "generator": a.generator_name, "meta": {"model": a.model, "prompt_id": p["id"]}},
                                   ensure_ascii=False) + "\n")
                f.flush()
        else:
            for line in open(a.input, encoding="utf-8"):
                r = json.loads(line)
                rid = f"{a.humanizer_name}:{r['id']}"
                if rid in done or r["label"] != "ai":
                    continue
                text = chat(a.model, SYSTEM[r["lang"]], HUMANIZE.format(text=r["text"]))
                f.write(json.dumps({"id": rid, "text": text, "label": "ai_humanized", "lang": r["lang"],
                                    "source": r["source"], "topic": r["topic"], "generator": r["generator"],
                                    "humanizer": a.humanizer_name, "parent_id": r["id"],
                                    "meta": {"model": a.model}}, ensure_ascii=False) + "\n")
                f.flush()


if __name__ == "__main__":
    main()
