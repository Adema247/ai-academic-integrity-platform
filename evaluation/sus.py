"""AIP-8 usability analysis: System Usability Scale (SUS) + task metrics.

sus.csv    participant, role, q1..q10      (answers 1..5, standard SUS item order)
tasks.csv  participant, task_id, completed (1/0), seconds, errors, help (1/0)

SUS score = 2.5 * (sum(q_odd - 1) + sum(5 - q_even)); 68 is the commonly used average.

Usage: python evaluation/sus.py sus.csv [tasks.csv]
"""
import csv
import math
import sys
from collections import defaultdict
from statistics import mean, median, stdev


def sus_score(row: dict) -> float:
    q = [int(row[f"q{i}"]) for i in range(1, 11)]
    if any(v < 1 or v > 5 for v in q):
        raise ValueError(f"answers must be 1..5: {row}")
    return 2.5 * (sum(q[i] - 1 for i in range(0, 10, 2)) + sum(5 - q[i] for i in range(1, 10, 2)))


def t_ci(xs, conf_t=None):
    n = len(xs)
    if n < 2:
        return None
    # two-sided 95% t critical values for small n (df = n-1)
    T = {1: 12.71, 2: 4.30, 3: 3.18, 4: 2.78, 5: 2.57, 6: 2.45, 7: 2.36, 8: 2.31, 9: 2.26}
    t = conf_t or T.get(n - 1, 1.96)
    h = t * stdev(xs) / math.sqrt(n)
    return mean(xs) - h, mean(xs) + h


def main(sus_path, tasks_path=None):
    rows = list(csv.DictReader(open(sus_path, encoding="utf-8-sig")))
    scores = [(r["participant"], r.get("role", ""), sus_score(r)) for r in rows]
    xs = [s for _, _, s in scores]
    print("SUS per participant:")
    for p, role, s in scores:
        print(f"  {p:<8} {role:<11} {s:5.1f}")
    ci = t_ci(xs)
    print(f"SUS mean {mean(xs):.1f}, median {median(xs):.1f}, n={len(xs)}"
          + (f", 95% CI {ci[0]:.1f}..{ci[1]:.1f}" if ci else ""))
    print("Reading: >= 68 above average; >= 80.3 excellent (Sauro & Lewis). With n = 3-5 the CI is "
          "wide; report it as formative evidence, not as a benchmark.")
    if tasks_path:
        t = defaultdict(list)
        for r in csv.DictReader(open(tasks_path, encoding="utf-8-sig")):
            t[r["task_id"]].append(r)
        print("\nTask   success  median time  errors  needed help")
        for k in sorted(t):
            rs = t[k]
            succ = mean(int(r["completed"]) for r in rs)
            tm = median(float(r["seconds"]) for r in rs)
            er = mean(int(r["errors"]) for r in rs)
            hp = mean(int(r["help"]) for r in rs)
            print(f"{k:<6} {succ:7.0%} {tm:10.0f}s {er:7.1f} {hp:10.0%}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
