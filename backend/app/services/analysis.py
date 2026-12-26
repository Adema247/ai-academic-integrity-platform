"""Fills the payload of a draft text report: AI-text estimate + reference and link checks.

Called in the background after upload and again by POST /submissions/{id}/analyze.
Results stay in the draft until an instructor reviews and releases the report.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import SessionLocal
from ..models import Report, Submission
from .detection import analyze_text
from .parsing import ParseError, parse_file
from .references import ReferenceChecker, not_checked

log = logging.getLogger(__name__)


def analyze_submission(db: Session, sub: Submission, *, detector=None,
                       checker: ReferenceChecker | None = None) -> Report:
    report = db.scalars(select(Report).where(Report.submission_id == sub.id,
                                             Report.kind == "text")).first()
    if report is None:
        raise ValueError(f"No text report for submission {sub.id}")
    payload = dict(report.payload or {})
    try:
        with open(sub.stored_path, "rb") as f:
            ex = parse_file(sub.filename, f.read())
    except (OSError, ParseError) as e:
        payload.update(analysis="failed", analysis_note=f"Cannot read the stored file: {e}")
        report.payload = payload
        db.commit()
        return report

    payload.update(analyze_text(ex.paragraphs, sub.language or "en", detector=detector))
    payload["checks"] = "pending"
    report.payload = dict(payload)
    db.commit()  # the AI estimate is visible while the slower reference checks run
    if checker is None and not settings.reference_check_online:
        payload.update(not_checked(ex.references, ex.links, "Online checks are disabled on this server"))
    else:
        payload.update((checker or ReferenceChecker()).check(ex.references, ex.links, ex.dois))
    payload["checks"] = "done"
    payload["checked_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    report.payload = payload  # new object, so SQLAlchemy sees the JSON change
    db.commit()
    return report


def analyze_in_background(submission_ids: list[int]) -> None:
    db = SessionLocal()
    try:
        for sid in submission_ids:
            sub = db.get(Submission, sid)
            if sub is None:
                continue
            try:
                analyze_submission(db, sub)
            except Exception:  # one bad file must not stop the batch
                log.exception("Analysis failed for submission %s", sid)
                db.rollback()
    finally:
        db.close()
