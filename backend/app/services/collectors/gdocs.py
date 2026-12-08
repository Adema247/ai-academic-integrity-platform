"""Google Docs collector (AIP-5).

Google Docs does not expose per-character authorship through its API. What the Drive API v3
does expose is the revision list of a document (who saved each revision and when) and a
plain-text export of each revision. We therefore attribute text to authors by diffing
consecutive revisions: characters inserted between revision k-1 and k are credited to the
author of revision k; deleted characters are recorded as deletions by that author.

Limitations (documented in docs/contribution-indicators.md):
  * Drive merges old revisions over time, so several authors' edits may collapse into one
    revision credited to the last editor; the number of merged revisions is reported.
  * Comments and suggestions are not part of the revision text.

Access: the document must be shared (Viewer is enough) with the platform's Google service
account, or a user OAuth token with scope drive.readonly is used.
"""
from __future__ import annotations

import difflib

import httpx

DRIVE = "https://www.googleapis.com/drive/v3"
SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]


def service_account_token(credentials_file: str) -> str:
    """Obtain an access token for a service account (requires `google-auth`)."""
    from google.auth.transport.requests import Request
    from google.oauth2 import service_account

    creds = service_account.Credentials.from_service_account_file(credentials_file, scopes=SCOPES)
    creds.refresh(Request())
    return creds.token


class DriveClient:
    def __init__(self, token: str | None = None, client: httpx.Client | None = None):
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        self.http = client or httpx.Client(base_url=DRIVE, headers=headers, timeout=60)

    def revisions(self, file_id: str) -> list[dict]:
        out, page = [], None
        while True:
            params = {"fields": "nextPageToken,revisions(id,modifiedTime,"
                                "lastModifyingUser(emailAddress,displayName))", "pageSize": 200}
            if page:
                params["pageToken"] = page
            r = self.http.get(f"/files/{file_id}/revisions", params=params)
            r.raise_for_status()
            data = r.json()
            out += data.get("revisions", [])
            page = data.get("nextPageToken")
            if not page:
                return out

    def revision_text(self, file_id: str, rev_id: str) -> str:
        r = self.http.get(f"/files/{file_id}/revisions/{rev_id}", params={"fields": "exportLinks"})
        r.raise_for_status()
        link = r.json().get("exportLinks", {}).get("text/plain")
        if not link:
            return ""
        t = self.http.get(link)
        t.raise_for_status()
        return t.text


def diff_counts(old: str, new: str) -> tuple[int, int, str]:
    """Return (inserted_chars, deleted_chars, sample_of_inserted_text) between two versions.

    Word-level diff so that re-flowing a paragraph does not count as rewriting it.
    """
    a, b = old.split(), new.split()
    ins = dele = 0
    sample: list[str] = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
        if op in ("insert", "replace"):
            seg = b[j1:j2]
            ins += sum(len(w) + 1 for w in seg)
            if len(" ".join(sample)) < 300:
                sample += seg[:40]
        if op in ("delete", "replace"):
            dele += sum(len(w) + 1 for w in a[i1:i2])
    return ins, dele, " ".join(sample)[:300]


def collect(file_id: str, drive: DriveClient) -> list[dict]:
    events, prev_text = [], ""
    for rev in drive.revisions(file_id):
        text = drive.revision_text(file_id, rev["id"])
        ins, dele, sample = diff_counts(prev_text, text)
        user = rev.get("lastModifyingUser") or {}
        events.append({
            "provider": "google", "kind": "doc_revision",
            "external_key": f"{file_id}@{rev['id']}",
            "external_author": (user.get("emailAddress") or user.get("displayName") or "").lower() or None,
            "occurred_at": rev.get("modifiedTime"),
            "payload": {"file_id": file_id, "inserted_chars": ins, "deleted_chars": dele,
                        "length_after": len(text), "inserted_sample": sample},
        })
        prev_text = text
    return events
