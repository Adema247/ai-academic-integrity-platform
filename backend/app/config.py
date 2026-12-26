"""Application settings, read from environment variables (see ../.env.example).

Secrets are never hard-coded: SECRET_KEY and PSEUDONYM_KEY must be set in production.
"""
import os
from dataclasses import dataclass, field


def _int(name: str, default: int) -> int:
    return int(os.getenv(name, default))


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv(
        "DATABASE_URL", "postgresql+psycopg://aip:aip@localhost:5432/aip"
    )
    secret_key: str = os.getenv("SECRET_KEY", "dev-only-change-me")
    # Separate key for pseudonymisation (HMAC) so that rotating JWT keys
    # does not change pseudonyms in exported datasets.
    pseudonym_key: str = os.getenv("PSEUDONYM_KEY", "dev-only-pseudonym-key")
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = _int("ACCESS_TOKEN_MINUTES", 60)
    upload_dir: str = os.getenv("UPLOAD_DIR", "./data/uploads")
    max_upload_mb: int = _int("MAX_UPLOAD_MB", 25)

    # Retention periods in days (Law of RK No. 94-V, art. 12 p.2 and art. 18:
    # data are kept only until the processing purpose is achieved).
    retention_uploads_days: int = _int("RETENTION_UPLOADS_DAYS", 365)
    retention_activity_days: int = _int("RETENTION_ACTIVITY_DAYS", 365)
    retention_audit_days: int = _int("RETENTION_AUDIT_DAYS", 3 * 365)

    # Current version of the consent text the student signs.
    consent_version: str = os.getenv("CONSENT_VERSION", "2026-12-v1")

    # AI-text detector (ml/). Without a model the analysis is "model_not_configured".
    detector_model_path: str | None = os.getenv("DETECTOR_MODEL_PATH") or None
    ml_path: str | None = os.getenv("ML_PATH") or None
    detector_flag_threshold: float = float(os.getenv("DETECTOR_FLAG_THRESHOLD", "0.5"))
    # Run detection and reference checks right after upload (in the background).
    analyze_on_upload: bool = os.getenv("ANALYZE_ON_UPLOAD", "1") == "1"
    # Crossref / OpenAlex / HTTP link checks need internet access.
    reference_check_online: bool = os.getenv("REFERENCE_CHECK_ONLINE", "1") == "1"

    # Local / demo mode: serve the built web interface and create demo accounts on start.
    frontend_dir: str | None = os.getenv("FRONTEND_DIR") or None
    demo_mode: bool = os.getenv("DEMO_MODE", "0") == "1"

    github_token: str | None = os.getenv("GITHUB_TOKEN")
    google_credentials_file: str | None = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    cors_origins: list[str] = field(
        default_factory=lambda: os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
    )


settings = Settings()
