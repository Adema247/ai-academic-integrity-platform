"""Upload of student reports (FR-01, FR-02): single DOCX/PDF or a ZIP batch."""
import hashlib
import json
import os
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..deps import audit, staff
from ..models import Report, Role, Submission, User
from ..schemas import ReportOut, SubmissionOut
from ..services.analysis import analyze_in_background, analyze_submission
from ..services.parsing import ParseError, detect_language, iter_zip, parse_file
from ..services.privacy import has_consent

router = APIRouter(prefix="/submissions", tags=["submissions"])


def _store(data: bytes, sha: str, filename: str) -> str:
    """One file per submission (random name, no student name on disk). Files are never shared
    between submissions, so erasing one student's data cannot delete another student's file."""
    os.makedirs(settings.upload_dir, exist_ok=True)
    ext = filename.rsplit(".", 1)[-1].lower()
    path = os.path.join(settings.upload_dir, f"{uuid.uuid4().hex}.{ext}")
    with open(path, "wb") as f:
        f.write(data)
    return path


def _match_student(db: Session, filename: str, mapping: dict) -> User | None:
    if filename in mapping:
        return db.get(User, int(mapping[filename]))
    low = filename.lower()
    for u in db.scalars(select(User).where(User.role == Role.student)):
        local = u.email.split("@")[0].lower()
        if len(local) >= 3 and local in low:
            return u
    return None


def _ingest(db: Session, me: User, student: User, filename: str, data: bytes,
            project_id: int | None) -> dict:
    if not has_consent(db, student.id, "text_analysis"):
        return {"file": filename, "status": "rejected",
                "error": "Student has not given consent for text analysis"}
    try:
        ex = parse_file(filename, data)
    except ParseError as e:
        return {"file": filename, "status": "rejected", "error": str(e)}
    sha = hashlib.sha256(data).hexdigest()
    sub = Submission(student_id=student.id, project_id=project_id, uploaded_by=me.id,
                     filename=filename, stored_path=_store(data, sha, filename), sha256=sha,
                     language=detect_language(ex.text), extraction=ex.summary())
    db.add(sub)
    db.flush()
    # Draft report; the inference service and checkers fill `analysis` and `checks` later.
    db.add(Report(kind="text", student_id=student.id, submission_id=sub.id,
                  project_id=project_id,
                  payload={"file": filename, "lang": sub.language, "analysis": "pending",
                           "extraction": {k: v for k, v in sub.extraction.items() if k != "tables"}}))
    audit(db, me, "upload", f"submission:{sub.id}")
    return {"file": filename, "status": "accepted", "submission_id": sub.id,
            "student_id": student.id, "language": sub.language,
            "warnings": ex.warnings}


@router.post("", status_code=201)
async def upload(background: BackgroundTasks, file: UploadFile = File(...), student_id: int | None = Form(None),
                 project_id: int | None = Form(None), mapping: str = Form("{}"),
                 db: Session = Depends(get_db), me: User = Depends(staff)):
    data = await file.read()
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"File larger than {settings.max_upload_mb} MB")
    name = file.filename or "upload"
    try:
        mapping_d = json.loads(mapping)
    except json.JSONDecodeError:
        raise HTTPException(422, "mapping must be JSON: {\"file.docx\": student_id}")
    results = []
    if name.lower().endswith(".zip"):
        try:
            entries = list(iter_zip(data))
        except ParseError as e:
            raise HTTPException(422, str(e))
        for fname, fdata in entries:
            st = _match_student(db, fname, mapping_d)
            if not st:
                results.append({"file": fname, "status": "unassigned",
                                "error": "No student matched; pass mapping or rename file"})
                continue
            results.append(_ingest(db, me, st, fname, fdata, project_id))
    else:
        st = db.get(User, student_id) if student_id else None
        if not st or st.role != Role.student:
            raise HTTPException(422, "student_id of an existing student is required")
        results.append(_ingest(db, me, st, name, data, project_id))
    db.commit()
    accepted = [r["submission_id"] for r in results if r["status"] == "accepted"]
    if accepted and settings.analyze_on_upload:
        # AI-text estimate and reference checks run after the response is sent.
        background.add_task(analyze_in_background, accepted)
    return {"results": results,
            "accepted": sum(r["status"] == "accepted" for r in results),
            "rejected": sum(r["status"] != "accepted" for r in results)}


@router.get("", response_model=list[SubmissionOut])
def list_submissions(db: Session = Depends(get_db), _: User = Depends(staff)):
    return db.scalars(select(Submission).order_by(Submission.id.desc())).all()


@router.get("/{sub_id}", response_model=SubmissionOut)
def get_submission(sub_id: int, db: Session = Depends(get_db), _: User = Depends(staff)):
    s = db.get(Submission, sub_id)
    if not s:
        raise HTTPException(404, "Submission not found")
    return s


@router.post("/{sub_id}/analyze", response_model=ReportOut)
def analyze(sub_id: int, db: Session = Depends(get_db), me: User = Depends(staff)):
    """Run (or re-run) the AI-text estimate and reference checks for one submission."""
    s = db.get(Submission, sub_id)
    if not s:
        raise HTTPException(404, "Submission not found")
    current = db.scalars(select(Report).where(Report.submission_id == s.id, Report.kind == "text")).first()
    if current is not None and current.status.value != "draft":
        raise HTTPException(409, "Report already released; re-analysis is not allowed")
    report = analyze_submission(db, s)
    audit(db, me, "analyze", f"submission:{s.id}")
    db.commit()
    return report
