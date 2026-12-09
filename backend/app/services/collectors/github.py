"""GitHub collector (AIP-5).

Collects, for one repository: commits with per-file statistics and patches, pull-request
reviews and review comments, and issues (tasks) with assignees. Everything is normalised to
`ActivityEvent`-like dicts so that the indicator code does not depend on the GitHub API.

Uses the public REST API v3 with a token from GITHUB_TOKEN (fine-grained, read-only:
Contents, Pull requests, Issues, Metadata). Only repositories that the instructor registered
for a project are collected, and only for students who gave consent ("contribution").
"""
from __future__ import annotations

from datetime import datetime
from typing import Iterator

import httpx

API = "https://api.github.com"
MAX_PATCH_CHARS = 60_000  # keep JSONB rows small; large patches are truncated


class GitHubClient:
    def __init__(self, token: str | None = None, client: httpx.Client | None = None):
        headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        self.http = client or httpx.Client(base_url=API, headers=headers, timeout=30)

    def _get(self, url: str, params: dict | None = None):
        r = self.http.get(url, params=params)
        if r.status_code == 403 and r.headers.get("x-ratelimit-remaining") == "0":
            raise RuntimeError("GitHub rate limit reached; retry after reset")
        r.raise_for_status()
        return r

    def paginate(self, url: str, params: dict | None = None) -> Iterator[dict]:
        params = {"per_page": 100, **(params or {})}
        while url:
            r = self._get(url, params)
            yield from r.json()
            url = r.links.get("next", {}).get("url")
            params = None  # next-link already contains the query

    # --- raw endpoints -------------------------------------------------------
    def commits(self, repo: str, since: datetime | None = None):
        params = {"since": since.isoformat()} if since else {}
        yield from self.paginate(f"/repos/{repo}/commits", params)

    def commit_detail(self, repo: str, sha: str) -> dict:
        return self._get(f"/repos/{repo}/commits/{sha}").json()

    def pulls(self, repo: str):
        yield from self.paginate(f"/repos/{repo}/pulls", {"state": "all"})

    def reviews(self, repo: str, number: int):
        yield from self.paginate(f"/repos/{repo}/pulls/{number}/reviews")

    def review_comments(self, repo: str):
        yield from self.paginate(f"/repos/{repo}/pulls/comments")

    def issues(self, repo: str):
        for it in self.paginate(f"/repos/{repo}/issues", {"state": "all"}):
            if "pull_request" not in it:  # the issues endpoint also returns PRs
                yield it


def _login(obj: dict | None) -> str | None:
    return (obj or {}).get("login")


def collect(repo: str, gh: GitHubClient, since: datetime | None = None) -> list[dict]:
    """Return normalised events for a repository."""
    events: list[dict] = []
    for c in gh.commits(repo, since):
        d = gh.commit_detail(repo, c["sha"])
        if len(d.get("parents", [])) > 1:
            continue  # merge commits repeat work already counted
        author = _login(d.get("author")) or d["commit"]["author"].get("email")
        files = [
            {"filename": f["filename"], "status": f.get("status"),
             "additions": f.get("additions", 0), "deletions": f.get("deletions", 0),
             "patch": (f.get("patch") or "")[:MAX_PATCH_CHARS]}
            for f in d.get("files", [])
        ]
        events.append({
            "provider": "github", "kind": "commit", "external_key": f"{repo}@{c['sha']}",
            "external_author": author, "occurred_at": d["commit"]["author"]["date"],
            "payload": {"message": d["commit"]["message"][:2000], "files": files},
        })
    for pr in gh.pulls(repo):
        for rv in gh.reviews(repo, pr["number"]):
            if rv.get("state") == "PENDING":
                continue
            events.append({
                "provider": "github", "kind": "review",
                "external_key": f"{repo}#review{rv['id']}",
                "external_author": _login(rv.get("user")), "occurred_at": rv.get("submitted_at"),
                "payload": {"pr": pr["number"], "pr_author": _login(pr.get("user")),
                            "state": rv.get("state"), "body": (rv.get("body") or "")[:4000]},
            })
    for cm in gh.review_comments(repo):
        events.append({
            "provider": "github", "kind": "review_comment",
            "external_key": f"{repo}#rc{cm['id']}",
            "external_author": _login(cm.get("user")), "occurred_at": cm.get("created_at"),
            "payload": {"body": (cm.get("body") or "")[:4000], "path": cm.get("path")},
        })
    for it in gh.issues(repo):
        assignees = [a["login"] for a in it.get("assignees") or []] or (
            [_login(it.get("assignee"))] if it.get("assignee") else [])
        events.append({
            "provider": "github", "kind": "issue", "external_key": f"{repo}#issue{it['id']}",
            "external_author": assignees[0] if assignees else _login(it.get("user")),
            "occurred_at": it.get("closed_at") or it.get("created_at"),
            "payload": {"title": it.get("title", "")[:300], "state": it.get("state"),
                        "state_reason": it.get("state_reason"), "assignees": assignees,
                        "labels": [l["name"] for l in it.get("labels", [])]},
        })
    return events
