"""H3 analysis: do contribution indicators agree with blind instructor assessment?

Inputs (CSV, UTF-8):
  system.csv   project_id, student, system_share[, commits, lines]
               system_share = combined_share from GET /projects/{id}/contribution;
               commits / lines = naive baselines (contribution.baseline_* functions)
  ratings.csv  project_id, student, rater_id, share_pct
               each rater splits 100% among the members of a project, without seeing
               the system output (see docs/h3-protocol.md)

Outputs: agreement between raters, Kendall's tau-b between the system and the raters'
consensus (pooled within projects), bootstrap 95% CI over projects, the same for the
baselines, and the paired difference system - baseline.

Why pooled: Kendall's tau inside a 2-person team is always +1 or -1. Pairs of students are
therefore compared only WITHIN a project and all such pairs are pooled (a stratified tau-b).
Per-project tau is reported for teams with 3+ members.

Usage:
  python evaluation/h3_kendall.py system.csv ratings.csv [--boot 5000] [--out results.json]
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
import math
import random
from collections import defaultdict
from statistics import mean


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def sign(x: float) -> int:
    return (x > 0) - (x < 0)


def pair_counts(xs: list[float], ys: list[float]) -> tuple[int, int, int, int, int]:
    """Return (concordant, discordant, total_pairs, ties_in_x, ties_in_y)."""
    c = d = tx = ty = n0 = 0
    for i, j in itertools.combinations(range(len(xs)), 2):
        sx, sy = sign(xs[i] - xs[j]), sign(ys[i] - ys[j])
        n0 += 1
        tx += sx == 0
        ty += sy == 0
        if sx * sy > 0:
            c += 1
        elif sx * sy < 0:
            d += 1
    return c, d, n0, tx, ty


def tau_b_from_counts(c, d, n0, tx, ty) -> float | None:
    den = math.sqrt((n0 - tx) * (n0 - ty))
    return (c - d) / den if den else None


def pooled_tau(groups: dict[str, tuple[list[float], list[float]]], keys=None) -> float | None:
    tot = [0, 0, 0, 0, 0]
    for k in keys if keys is not None else groups:
        xs, ys = groups[k]
        for i, v in enumerate(pair_counts(xs, ys)):
            tot[i] += v
    return tau_b_from_counts(*tot)


def kendall_w(matrix: list[list[float]]) -> float | None:
    """Kendall's W for m raters x n items (values converted to ranks, mean ranks for ties)."""
    m, n = len(matrix), len(matrix[0])
    if m < 2 or n < 3:
        return None

    def ranks(v):
        order = sorted(range(n), key=lambda i: v[i])
        r = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2 + 1
            i = j + 1
        return r

    R = [sum(col) for col in zip(*[ranks(row) for row in matrix])]
    s = sum((x - mean(R)) ** 2 for x in R)
    return 12 * s / (m ** 2 * (n ** 3 - n))


def bootstrap(groups, stat, n_boot=5000, seed=7):
    keys = list(groups)
    rnd = random.Random(seed)
    vals = []
    for _ in range(n_boot):
        sample = [rnd.choice(keys) for _ in keys]
        v = stat(sample)
        if v is not None:
            vals.append(v)
    vals.sort()
    if not vals:
        return None
    return [vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals)) - 1]]


def analyse(system_rows, rating_rows, n_boot=5000) -> dict:
    sys_by = defaultdict(dict)
    base_cols = [c for c in ("commits", "lines") if system_rows and c in system_rows[0]]
    base_by = {c: defaultdict(dict) for c in base_cols}
    for r in system_rows:
        sys_by[r["project_id"]][r["student"]] = float(r["system_share"])
        for c in base_cols:
            base_by[c][r["project_id"]][r["student"]] = float(r[c])
    rat = defaultdict(lambda: defaultdict(dict))  # project -> rater -> student -> share
    for r in rating_rows:
        rat[r["project_id"]][r["rater_id"]][r["student"]] = float(r["share_pct"])

    projects = sorted(set(sys_by) & set(rat))
    consensus, per_project, inter = {}, [], {}
    rater_pairs_tot = [0, 0, 0, 0, 0]
    for p in projects:
        studs = sorted(sys_by[p])
        raters = sorted(rat[p])
        mat = [[rat[p][r].get(s, 0.0) for s in studs] for r in raters]
        consensus[p] = [mean(col) for col in zip(*mat)]
        for a, b in itertools.combinations(range(len(raters)), 2):
            for i, v in enumerate(pair_counts(mat[a], mat[b])):
                rater_pairs_tot[i] += v
        xs = [sys_by[p][s] for s in studs]
        row = {"project_id": p, "team_size": len(studs), "raters": len(raters),
               "kendall_w_raters": kendall_w(mat),
               "tau_system": tau_b_from_counts(*pair_counts(xs, consensus[p])) if len(studs) >= 3 else None}
        per_project.append(row)

    groups = {p: ([sys_by[p][s] for s in sorted(sys_by[p])], consensus[p]) for p in projects}
    out = {
        "n_projects": len(projects),
        "n_students": sum(len(sys_by[p]) for p in projects),
        "n_within_project_pairs": sum(math.comb(len(sys_by[p]), 2) for p in projects),
        "inter_rater_tau_b_pooled": tau_b_from_counts(*rater_pairs_tot),
        "system": {"tau_b_pooled": pooled_tau(groups),
                   "ci95": bootstrap(groups, lambda ks: pooled_tau(groups, ks), n_boot)},
        "baselines": {},
        "per_project": per_project,
    }
    for c in base_cols:
        bg = {p: ([base_by[c][p][s] for s in sorted(sys_by[p])], consensus[p]) for p in projects}
        diff = lambda ks, bg=bg: (None if pooled_tau(groups, ks) is None or pooled_tau(bg, ks) is None
                                  else pooled_tau(groups, ks) - pooled_tau(bg, ks))
        out["baselines"][c] = {
            "tau_b_pooled": pooled_tau(bg),
            "ci95": bootstrap(bg, lambda ks, bg=bg: pooled_tau(bg, ks), n_boot),
            "system_minus_baseline": pooled_tau(groups) - pooled_tau(bg) if pooled_tau(bg) is not None else None,
            "diff_ci95": bootstrap(groups, diff, n_boot),
        }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("system_csv")
    ap.add_argument("ratings_csv")
    ap.add_argument("--boot", type=int, default=5000)
    ap.add_argument("--out")
    a = ap.parse_args()
    res = analyse(read_csv(a.system_csv), read_csv(a.ratings_csv), a.boot)
    txt = json.dumps(res, indent=2, ensure_ascii=False)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(txt)
    s = res["system"]
    print(f"Projects: {res['n_projects']}, students: {res['n_students']}, "
          f"within-project pairs: {res['n_within_project_pairs']}")
    print(f"Inter-rater tau-b (pooled): {res['inter_rater_tau_b_pooled']:.3f}")
    print(f"System vs raters: tau-b = {s['tau_b_pooled']:.3f}, 95% CI {s['ci95'][0]:.3f}..{s['ci95'][1]:.3f}")
    for c, b in res["baselines"].items():
        print(f"Baseline '{c}': tau-b = {b['tau_b_pooled']:.3f}; system - baseline = "
              f"{b['system_minus_baseline']:+.3f}, 95% CI {b['diff_ci95'][0]:+.3f}..{b['diff_ci95'][1]:+.3f}")


if __name__ == "__main__":
    main()
