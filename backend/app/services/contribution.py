"""Contribution indicators (AIP-6, hypothesis H3).

Four components, each computed per student inside one project, then converted to shares:

  code    - "meaning of changes": meaningful changed lines, weighted by file category and
            commit type; formatting, moved lines, lock/generated files and merges excluded;
            very large commits are softly capped so that one dump does not dominate.
  review  - reviews of other members' pull requests and substantive review comments.
  tasks   - closed tasks (GitHub issues) assigned to the student, split among assignees,
            weighted by size labels when present.
  docs    - text inserted into the project's Google Docs (word-level revision diff).

The output is a set of indicators with evidence, NOT a grade. See
docs/contribution-indicators.md for definitions, weights and limitations.
"""
from __future__ import annotations

import math
import re
from collections import defaultdict
from dataclasses import dataclass, field

IGNORE_RE = re.compile(
    r"(^|/)(node_modules|dist|build|vendor|\.venv|__pycache__|migrations/versions)/|"
    r"(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|poetry\.lock|Pipfile\.lock|\.lock)$|"
    r"\.(min\.js|min\.css|map|png|jpe?g|gif|svg|ico|pdf|docx?|xlsx?|pptx?|zip|ipynb_checkpoints)$",
    re.I,
)
CATEGORY_WEIGHTS = {"code": 1.0, "test": 0.8, "docs": 0.6, "config": 0.3}
COMMIT_TYPE_MULT = {"style": 0.3, "chore": 0.5, "format": 0.3, "revert": 0.0, "merge": 0.0}
TRIVIAL_LINE_RE = re.compile(r"^[\s{}()\[\];,]*$")
TRIVIAL_COMMENT_RE = re.compile(r"^\s*(lgtm|ok|\+1|👍|nice|done|thanks?)\W*$", re.I)
SIZE_LABEL_RE = re.compile(r"(?:size|points?|sp)[:\s-]*(\d+|xs|s|m|l|xl)", re.I)
SIZE_MAP = {"xs": 0.5, "s": 1, "m": 2, "l": 3, "xl": 5}
SOFT_CAP = 300.0
DEFAULT_WEIGHTS = {"code": 0.35, "docs": 0.25, "review": 0.20, "tasks": 0.20}


def file_category(path: str) -> str:
    p = path.lower()
    if re.search(r"(^|/)tests?/|test_|_test\.|\.spec\.|\.test\.", p):
        return "test"
    if re.search(r"\.(md|rst|txt|adoc|tex)$|(^|/)docs?/", p):
        return "docs"
    if re.search(r"\.(ya?ml|toml|ini|cfg|json|env\.example)$|dockerfile|(^|/)\.github/", p):
        return "config"
    return "code"


def commit_type(message: str) -> str:
    m = re.match(r"^\s*(\w+)(\(.+?\))?!?:", message or "")
    if m:
        return m.group(1).lower()
    if (message or "").lower().startswith(("merge ", "merge branch")):
        return "merge"
    if (message or "").lower().startswith("revert"):
        return "revert"
    return "other"


def meaningful_lines(patch: str) -> tuple[int, int]:
    """Count meaningful changed lines in a unified diff; returns (meaningful, moved_or_format).

    A line is ignored when it is blank or only brackets/punctuation. Lines that appear both as
    removed and added after removing all whitespace are moves or re-formatting, not new work.
    """
    added, removed = [], []
    for line in (patch or "").splitlines():
        if line.startswith(("+++", "---", "@@")):
            continue
        if line.startswith("+"):
            added.append(line[1:])
        elif line.startswith("-"):
            removed.append(line[1:])
    norm = lambda s: re.sub(r"\s+", "", s)
    rem_pool = defaultdict(int)
    for r in removed:
        rem_pool[norm(r)] += 1
    meaningful = moved = 0
    for a in added:
        k = norm(a)
        if TRIVIAL_LINE_RE.match(a):
            continue
        if rem_pool.get(k, 0) > 0:
            rem_pool[k] -= 1
            moved += 1
            continue
        meaningful += 1
    # removed lines that were not matched by a move are real deletions (half weight)
    real_deletions = sum(v for k, v in rem_pool.items() if k and not TRIVIAL_LINE_RE.match(k))
    return meaningful + real_deletions // 2, moved


def soft_cap(x: float, cap: float = SOFT_CAP) -> float:
    return x if x <= cap else cap + math.sqrt(x - cap)


@dataclass
class Evidence:
    items: list[str] = field(default_factory=list)

    def add(self, text: str, limit: int = 5):
        if len(self.items) < limit:
            self.items.append(text)


def score_commit(payload: dict) -> tuple[float, dict]:
    ctype = commit_type(payload.get("message", ""))
    mult = COMMIT_TYPE_MULT.get(ctype, 1.0)
    by_cat = defaultdict(float)
    ignored = moved_total = 0
    for f in payload.get("files", []):
        if IGNORE_RE.search(f["filename"]):
            ignored += f.get("additions", 0) + f.get("deletions", 0)
            continue
        if f.get("patch"):
            m, moved = meaningful_lines(f["patch"])
            moved_total += moved
        else:  # binary or patch too large: count raw lines at half weight
            m = 0.5 * (f.get("additions", 0) + f.get("deletions", 0))
        by_cat[file_category(f["filename"])] += m
    raw = sum(CATEGORY_WEIGHTS[c] * v for c, v in by_cat.items()) * mult
    return soft_cap(raw), {"type": ctype, "by_category": dict(by_cat), "ignored_lines": ignored,
                           "moved_lines": moved_total, "raw": raw}


def task_weight(labels: list[str]) -> float:
    for l in labels:
        m = SIZE_LABEL_RE.search(l)
        if m:
            v = m.group(1).lower()
            return float(SIZE_MAP.get(v, v)) if not v.isdigit() else float(v)
    return 1.0


def compute_indicators(events: list[dict], members: dict[str, int],
                       weights: dict[str, float] | None = None) -> dict:
    """events: normalised events with `user_id` already resolved (None = unmatched).
    members: {display_label: user_id} for every project member (even with zero activity).
    """
    weights = weights or DEFAULT_WEIGHTS
    raw = {c: defaultdict(float) for c in ("code", "docs", "review", "tasks")}
    counts = defaultdict(lambda: defaultdict(int))
    ev = defaultdict(Evidence)
    uid_to_login = {}
    for e in events:
        uid = e.get("user_id")
        if uid is None:
            continue
        p = e.get("payload", {})
        if e["kind"] == "commit":
            s, det = score_commit(p)
            raw["code"][uid] += s
            counts[uid]["commits"] += 1
            counts[uid]["moved_or_formatting_lines"] += det["moved_lines"]
            counts[uid]["ignored_generated_lines"] += det["ignored_lines"]
            if s >= 20:
                ev[uid].add(f"commit '{p.get('message','')[:60]}' ({det['type']}): score {s:.0f}")
        elif e["kind"] == "review":
            if p.get("pr_author") and p.get("pr_author") == e.get("external_author"):
                continue  # self-review
            substantive = p.get("state") == "CHANGES_REQUESTED" or len(p.get("body", "")) >= 30
            raw["review"][uid] += 1.0 + (1.0 if substantive else 0.0)
            counts[uid]["reviews"] += 1
            if substantive:
                ev[uid].add(f"review of PR #{p.get('pr')} ({p.get('state')})")
        elif e["kind"] == "review_comment":
            body = p.get("body", "")
            if len(body) >= 20 and not TRIVIAL_COMMENT_RE.match(body):
                raw["review"][uid] += 0.5
                counts[uid]["review_comments"] += 1
        elif e["kind"] == "issue":
            if p.get("state") == "closed" and p.get("state_reason") in (None, "completed"):
                n = max(len(p.get("assignees") or []), 1)
                raw["tasks"][uid] += task_weight(p.get("labels", [])) / n
                counts[uid]["closed_tasks"] += 1
                ev[uid].add(f"closed task '{p.get('title','')[:60]}'")
        elif e["kind"] == "doc_revision":
            raw["docs"][uid] += p.get("inserted_chars", 0)
            counts[uid]["doc_revisions"] += 1

    shares = {}
    available = []
    for comp, vals in raw.items():
        total = sum(vals.values())
        if total > 0:
            available.append(comp)
            shares[comp] = {uid: vals.get(uid, 0.0) / total for uid in members.values()}
    wsum = sum(weights[c] for c in available) or 1.0
    combined = {
        uid: sum(weights[c] * shares[c][uid] for c in available) / wsum for uid in members.values()
    }
    ranking = sorted(members.items(), key=lambda kv: combined[kv[1]], reverse=True)
    return {
        "components_used": available,
        "weights": {c: weights[c] / wsum for c in available},
        "students": [
            {
                "user_id": uid, "label": label, "rank": i + 1,
                "combined_share": round(combined[uid], 4),
                "shares": {c: round(shares[c][uid], 4) for c in available},
                "raw": {c: round(raw[c].get(uid, 0.0), 2) for c in raw},
                "counts": dict(counts[uid]),
                "evidence": ev[uid].items,
            }
            for i, (label, uid) in enumerate(ranking)
        ],
        "notice": ("Indicators estimate visible activity only (code, reviews, tasks, documents). "
                   "Pair programming, meetings, research and design work may be invisible here. "
                   "Use as a starting point for the instructor's judgement, not as a grade."),
    }


def baseline_commit_count(events: list[dict], members: dict[str, int]) -> dict[int, float]:
    """Naive baseline for H3: raw number of commits per student (what tools show by default)."""
    c = defaultdict(float)
    for e in events:
        if e["kind"] == "commit" and e.get("user_id") is not None:
            c[e["user_id"]] += 1
    return {uid: c.get(uid, 0.0) for uid in members.values()}


def baseline_lines(events: list[dict], members: dict[str, int]) -> dict[int, float]:
    """Second naive baseline: raw additions + deletions (like `git shortstat`)."""
    c = defaultdict(float)
    for e in events:
        if e["kind"] == "commit" and e.get("user_id") is not None:
            for f in e["payload"].get("files", []):
                c[e["user_id"]] += f.get("additions", 0) + f.get("deletions", 0)
    return {uid: c.get(uid, 0.0) for uid in members.values()}
