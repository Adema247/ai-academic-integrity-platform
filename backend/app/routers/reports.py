"""Review, release, PDF export and contest of reports (FR-09, FR-10, FR-11)."""
import os
import tempfile
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import audit, get_current_user, staff
from ..models import Contest, Report, ReportStatus, Role, User
from ..schemas import ContestDecision, ContestIn, ContestOut, ReportOut
from ..services.notify import send_report_released
from ..services.pdf_report import build_student_report

router = APIRouter(tags=["reports"])


def _visible(report: Report | None, me: User) -> Report:
    if report is None:
        raise HTTPException(404, "Report not found")
    if me.role == Role.student and (report.student_id != me.id
                                    or report.status != ReportStatus.released):
        # same answer whether the report exists or not: do not leak other students' data
        raise HTTPException(404, "Report not found")
    return report


@router.get("/reports", response_model=list[ReportOut])
def list_reports(db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    q = select(Report).order_by(Report.id)
    if me.role == Role.student:
        q = q.where(Report.student_id == me.id, Report.status == ReportStatus.released)
    return db.scalars(q).all()


@router.get("/reports/{report_id}", response_model=ReportOut)
def get_report(report_id: int, db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    return _visible(db.get(Report, report_id), me)


@router.post("/reports/{report_id}/release", response_model=ReportOut)
def release(report_id: int, db: Session = Depends(get_db), me: User = Depends(staff)):
    r = db.get(Report, report_id)
    if not r:
        raise HTTPException(404, "Report not found")
    if r.status == ReportStatus.released:
        raise HTTPException(409, "Already released")
    r.status, r.reviewed_by = ReportStatus.released, me.id
    r.released_at = datetime.now(timezone.utc)
    student = db.get(User, r.student_id)
    r.delivery_status = send_report_released(student, r)
    audit(db, me, "release_report", f"report:{r.id}")
    db.commit()
    return r


@router.get("/reports/{report_id}/pdf")
def report_pdf(report_id: int, db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    r = _visible(db.get(Report, report_id), me)
    if r.kind != "text":
        raise HTTPException(422, "Use /projects/{id}/teacher-report.pdf for contribution reports")
    student = db.get(User, r.student_id)
    data = {"student": student.full_name, **r.payload}
    fd, path = tempfile.mkstemp(suffix=".pdf")
    os.close(fd)
    build_student_report(path, data)
    audit(db, me, "download_pdf", f"report:{r.id}")
    db.commit()
    return FileResponse(path, media_type="application/pdf", filename=f"report_{r.id}.pdf")


@router.post("/reports/{report_id}/contest", response_model=ContestOut, status_code=201)
def contest(report_id: int, body: ContestIn, db: Session = Depends(get_db),
            me: User = Depends(get_current_user)):
    r = _visible(db.get(Report, report_id), me)
    if me.role != Role.student or r.student_id != me.id:
        raise HTTPException(403, "Only the student of this report can contest it")
    c = Contest(report_id=r.id, student_id=me.id, message=body.message)
    db.add(c)
    db.flush()
    audit(db, me, "contest", f"report:{r.id}")
    db.commit()
    return c


@router.get("/contests", response_model=list[ContestOut])
def list_contests(report_id: int | None = None, db: Session = Depends(get_db),
                  me: User = Depends(get_current_user)):
    """Staff see all review requests; a student sees only their own, with the decision (FR-11)."""
    q = select(Contest).order_by(Contest.id)
    if me.role == Role.student:
        q = q.where(Contest.student_id == me.id)
    if report_id is not None:
        q = q.where(Contest.report_id == report_id)
    return db.scalars(q).all()


@router.post("/contests/{contest_id}/decide", response_model=ContestOut)
def decide(contest_id: int, body: ContestDecision, db: Session = Depends(get_db),
           me: User = Depends(staff)):
    c = db.get(Contest, contest_id)
    if not c:
        raise HTTPException(404, "Contest not found")
    c.status, c.decision, c.decided_by = body.status, body.decision, me.id
    audit(db, me, "decide_contest", f"contest:{c.id}:{body.status}")
    db.commit()
    return c
