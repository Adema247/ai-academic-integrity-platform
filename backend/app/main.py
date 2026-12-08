from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401  (register tables)
from .config import settings
from .db import Base, engine
from .routers import auth, collectors, privacy, projects, reports, submissions, users


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Development convenience; production schema changes go through migrations.
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Academic Integrity Platform API",
    version="0.2.0",
    description="Decision support for instructors: report analysis, report checks, "
                "contribution indicators. Results are estimates, not proof of misconduct.",
    lifespan=lifespan,
)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])

for r in (auth, users, projects, submissions, reports, collectors, privacy):
    app.include_router(r.router)


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}
