import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401  (register tables)
from .config import settings
from .db import Base, engine
from .routers import auth, collectors, privacy, projects, reports, submissions, users


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Development convenience; production schema changes go through migrations.
    Base.metadata.create_all(bind=engine)
    if settings.demo_mode:
        from .demo import seed_demo
        seed_demo()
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


@app.get("/meta", tags=["meta"])
def meta():
    """What the web interface needs to know about this server."""
    from .services.detection import load_detector
    det = load_detector()
    out = {"demo": settings.demo_mode, "detector": getattr(det, "version", type(det).__name__) if det else None,
           "reference_check_online": settings.reference_check_online}
    if settings.demo_mode:
        from .demo import DEMO_PASSWORD
        out["demo_login"] = {"email": "teacher@demo.local", "password": DEMO_PASSWORD,
                             "student_email": "student@demo.local"}
    return out


@app.middleware("http")
async def strip_api_prefix(request, call_next):
    """The web interface calls /api/...; the API itself is mounted at the root."""
    path = request.scope["path"]
    if path == "/api" or path.startswith("/api/"):
        request.scope["path"] = path[4:] or "/"
        request.scope["raw_path"] = request.scope["path"].encode()
    return await call_next(request)


# Built web interface (frontend/dist), served at / in local mode. Registered last, so API
# routes take precedence.
if settings.frontend_dir and os.path.isdir(settings.frontend_dir):
    app.mount("/", StaticFiles(directory=settings.frontend_dir, html=True), name="frontend")
