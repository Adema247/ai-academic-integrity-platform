"""Collection of GitHub / Google Docs activity and contribution indicators (AIP-5, AIP-6)."""
import os
import tempfile
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..deps import audit, staff
from ..models import ActivityEvent, ExternalIdentity, Report, User
from ..schemas import CollectResult
from ..services import contribution
from ..services.collectors import gdocs, github
from ..services.pdf_report import build_teacher_report
from ..services.privacy import has_consent
from .projects import get_project_for

router = APIRouter(prefix="/projects", tags=["contribution"])


def get_github_client() -> github.GitHubClient:
    return github.GitHubClient(settings.github_token)


def get_drive_client() -> gdocs.DriveClient:
    token = os.getenv("GOOGLE_ACCESS_TOKEN")
    if not token and settings.google_credentials_file:
        token = gdocs.service_account_token(settings.google_credentials_file)
    if not token:
        raise HTTPException(503, "Google access is not configured "
                                 "(GOOGLE_APPLICATION_CREDENTIALS or GOOGLE_ACCESS_TOKEN)")
    return gdocs.DriveClient(token)


def _parse_dt(v):
    if not v:
        return None
    return datetime.fromisoformat(v.replace("Z", "+00:00"))


def _save_events(db: Session, project, events: list[dict], provider: str) -> CollectResult:
    member_ids = {m.user_id for m in project.members}
    idmap = {i.external_id: i.user_id for i in db.scalars(
        select(ExternalIdentity).where(ExternalIdentity.provider == provider))}
    inserted = skipped = 0
    unmatched: set[str] = set()
    existing = set(db.scalars(select(ActivityEvent.external_key).where(
        ActivityEvent.project_id == project.id, ActivityEvent.provider == provider)))
    for e in events:
        author = (e.get("external_author") or "").lower()
        uid = idmap.get(author)
        if uid not in member_ids:
            # data of people who are not members (or not mapped) is not stored at all
            if author:
                unmatched.add(author)
            continue
        if not has_consent(db, uid, "contribution"):
            skipped += 1
            continue
        if e["external_key"] in existing:
            continue
        db.add(ActivityEvent(project_id=project.id, provider=provider, kind=e["kind"],
                             external_key=e["external_key"], external_author=author,
                             user_id=uid, occurred_at=_parse_dt(e.get("occurred_at")),
                             payload=e["payload"]))
        existing.add(e["external_key"])
        inserted += 1
    return CollectResult(provider=provider, inserted=inserted, skipped_no_consent=skipped,
                         unmatched_authors=sorted(unmatched))


@router.post("/{project_id}/collect/github", response_model=CollectResult)
def collect_github(project_id: int, db: Session = Depends(get_db), me: User = Depends(staff),
                   gh: github.GitHubClient = Depends(get_github_client)):
    p = get_project_for(db, project_id, me)
    if not p.github_repo:
        raise HTTPException(422, "Project has no GitHub repository")
    res = _save_events(db, p, github.collect(p.github_repo, gh), "github")
    audit(db, me, "collect_github", f"project:{p.id}:{res.inserted}")
    db.commit()
    return res


@router.post("/{project_id}/collect/gdocs", response_model=CollectResult)
def collect_gdocs(project_id: int, db: Session = Depends(get_db), me: User = Depends(staff),
                  drive: gdocs.DriveClient = Depends(get_drive_client)):
    p = get_project_for(db, project_id, me)
    if not p.gdoc_ids:
        raise HTTPException(422, "Project has no Google Docs")
    events = [e for fid in p.gdoc_ids for e in gdocs.collect(fid, drive)]
    res = _save_events(db, p, events, "google")
    audit(db, me, "collect_gdocs", f"project:{p.id}:{res.inserted}")
    db.commit()
    return res


def _indicators(db: Session, p) -> dict:
    events = [{"kind": e.kind, "user_id": e.user_id, "external_author": e.external_author,
               "payload": e.payload}
              for e in db.scalars(select(ActivityEvent).where(ActivityEvent.project_id == p.id))]
    members = {m.user.full_name: m.user_id for m in p.members}
    return contribution.compute_indicators(events, members)


@router.get("/{project_id}/contribution")
def contribution_indicators(project_id: int, db: Session = Depends(get_db),
                            me: User = Depends(staff)):
    p = get_project_for(db, project_id, me)
    result = _indicators(db, p)
    # keep one draft contribution report per student (replaced on every recompute)
    db.execute(delete(Report).where(Report.project_id == p.id, Report.kind == "contribution",
                                    Report.status == "draft"))
    for s in result["students"]:
        db.add(Report(kind="contribution", student_id=s["user_id"], project_id=p.id, payload=s))
    audit(db, me, "compute_contribution", f"project:{p.id}")
    db.commit()
    return result


@router.get("/{project_id}/teacher-report.pdf")
def teacher_report(project_id: int, db: Session = Depends(get_db), me: User = Depends(staff)):
    p = get_project_for(db, project_id, me)
    text_reports = []
    for r in db.scalars(select(Report).where(Report.project_id == p.id, Report.kind == "text")):
        text_reports.append({"student": db.get(User, r.student_id).full_name, **r.payload})
    fd, path = tempfile.mkstemp(suffix=".pdf")
    os.close(fd)
    build_teacher_report(path, p.title, instructor=me.full_name,
                         contribution=_indicators(db, p), text_reports=text_reports)
    audit(db, me, "teacher_report", f"project:{p.id}")
    db.commit()
    return FileResponse(path, media_type="application/pdf", filename=f"teacher_report_{p.id}.pdf")
