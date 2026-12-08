from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from .models import Role


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class UserCreate(BaseModel):
    email: str
    full_name: str
    password: str = Field(min_length=8)
    role: Role = Role.student


class UserOut(ORM):
    id: int
    email: str
    full_name: str
    role: Role
    is_active: bool


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class IdentityIn(BaseModel):
    provider: str = Field(pattern="^(github|google)$")
    external_id: str


class ProjectCreate(BaseModel):
    title: str
    course: str | None = None
    github_repo: str | None = Field(default=None, pattern=r"^[\w.-]+/[\w.-]+$")
    gdoc_ids: list[str] = []
    member_ids: list[int] = []


class ProjectOut(ORM):
    id: int
    title: str
    course: str | None
    instructor_id: int
    github_repo: str | None
    gdoc_ids: list[str]
    member_ids: list[int] = []


class SubmissionOut(ORM):
    id: int
    student_id: int
    project_id: int | None
    filename: str
    sha256: str
    language: str | None
    extraction: dict
    status: str
    created_at: datetime


class ReportOut(ORM):
    id: int
    kind: str
    student_id: int
    submission_id: int | None
    project_id: int | None
    payload: dict
    status: str
    released_at: datetime | None
    delivery_status: str | None


class ContestIn(BaseModel):
    message: str = Field(min_length=10, max_length=5000)


class ContestDecision(BaseModel):
    status: str = Field(pattern="^(upheld|rejected)$")
    decision: str = Field(min_length=3)


class ContestOut(ORM):
    id: int
    report_id: int
    student_id: int
    message: str
    status: str
    decision: str | None


class ConsentIn(BaseModel):
    purposes: list[str] = Field(min_length=1)
    version: str


class ConsentOut(ORM):
    id: int
    version: str
    purposes: list[str]
    given_at: datetime
    valid_until: datetime | None
    withdrawn_at: datetime | None


class CollectResult(BaseModel):
    provider: str
    inserted: int
    skipped_no_consent: int
    unmatched_authors: list[str]
