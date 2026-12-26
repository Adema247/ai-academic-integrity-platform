"""Time the detector on 20 synthetic reports of about 3,000 words (part of T-17, NFR-05).

Measures segmentation, classification and SHAP reasons. Reference lookups are not included.
Usage: python evaluation/bench_detector.py [path/to/model.joblib]
"""
import json
import os
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = sys.argv[1] if len(sys.argv) > 1 else ROOT / "ml/examples_SYNTHETIC/runs/stylo_xgb/model.joblib"
os.environ["DETECTOR_MODEL_PATH"] = str(MODEL)
os.environ["ML_PATH"] = str(ROOT / "ml")
os.environ.setdefault("SECRET_KEY", "benchmark-only-not-a-real-secret-key")
os.environ.setdefault("PSEUDONYM_KEY", "benchmark-only-not-a-real-pseudonym")
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "ml")]

from app.services.detection import analyze_text  # noqa: E402

REPORTS, WORDS = 20, 3000


def make_report(texts: list[str], start: int) -> list[str]:
    paragraphs, words, i = [], 0, start
    while words < WORDS:
        text = texts[i % len(texts)]
        paragraphs.append(text)
        words += len(text.split())
        i += 1
    return paragraphs


def main() -> None:
    by_lang: dict[str, list[str]] = {}
    with open(ROOT / "ml/examples_SYNTHETIC/raw_toy.jsonl", encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            by_lang.setdefault(row["lang"], []).append(row["text"])
    langs = sorted(by_lang)
    analyze_text(make_report(by_lang[langs[0]], 0), langs[0])  # loads the model

    times = []
    for n in range(REPORTS):
        lang = langs[n % len(langs)]
        report = make_report(by_lang[lang], n * 7)
        start = time.perf_counter()
        result = analyze_text(report, lang)
        times.append(time.perf_counter() - start)
        assert result["analysis"] == "done", result["analysis"]
    print(f"{REPORTS} reports, {WORDS}+ words each: total {sum(times):.1f} s, "
          f"mean {statistics.mean(times):.2f} s, max {max(times):.2f} s")


if __name__ == "__main__":
    main()
