"""Common prediction file format, so every model is evaluated by the same code.

CSV columns: id, label, lang, native, generator, humanizer, source, p_human, p_ai, p_ai_humanized
"""
import csv

import numpy as np

COLS = ["id", "label", "lang", "native", "generator", "humanizer", "source",
        "p_human", "p_ai", "p_ai_humanized"]


def save_predictions(path, records, probs: np.ndarray) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLS)
        for r, p in zip(records, probs):
            w.writerow([r.id, r.label, r.lang, r.native, r.generator or "", r.humanizer or "", r.source,
                        f"{p[0]:.6f}", f"{p[1]:.6f}", f"{p[2]:.6f}"])


def load_predictions(path) -> tuple[list[dict], np.ndarray]:
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    probs = np.array([[float(r["p_human"]), float(r["p_ai"]), float(r["p_ai_humanized"])] for r in rows])
    return rows, probs
