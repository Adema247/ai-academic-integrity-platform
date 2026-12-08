from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import audit, get_current_user, staff
from ..models import Project, ProjectMember, Role, User
from ..schemas import ProjectCreate, ProjectOut

router = APIRouter(prefix="/projects", tags=["projects"])


def to_out(p: Project) -> ProjectOut:
    return ProjectOut(id=p.id, title=p.title, course=p.course, instructor_id=p.instructor_id,
                      github_repo=p.github_repo, gdoc_ids=p.gdoc_ids or [],
                      member_ids=[m.user_id for m in p.members])


def get_project_for(db: Session, project_id: int, user: User) -> Project:
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(404, "Project not found")
    if user.role == Role.admin or p.instructor_id == user.id:
        return p
    if user.role == Role.student and any(m.user_id == user.id for m in p.members):
        return p
    raise HTTPException(403, "No access to this project")


@router.post("", response_model=ProjectOut, status_code=201)
def create_project(body: ProjectCreate, db: Session = Depends(get_db), me: User = Depends(staff)):
    p = Project(title=body.title, course=body.course, instructor_id=me.id,
                github_repo=body.github_repo, gdoc_ids=body.gdoc_ids)
    for uid in body.member_ids:
        u = db.get(User, uid)
        if not u or u.role != Role.student:
            raise HTTPException(422, f"User {uid} is not a student")
        p.members.append(ProjectMember(user_id=uid))
    db.add(p)
    db.flush()
    audit(db, me, "create_project", f"project:{p.id}")
    db.commit()
    db.refresh(p)
    return to_out(p)


@router.get("", response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    q = select(Project)
    if me.role == Role.instructor:
        q = q.where(Project.instructor_id == me.id)
    elif me.role == Role.student:
        q = q.join(ProjectMember).where(ProjectMember.user_id == me.id)
    return [to_out(p) for p in db.scalars(q.order_by(Project.id)).unique()]


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, db: Session = Depends(get_db),
                me: User = Depends(get_current_user)):
    return to_out(get_project_for(db, project_id, me))
