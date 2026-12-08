"""Retention job. Run daily, e.g. from cron or a scheduled container:

    python -m app.jobs.retention
"""
from ..db import SessionLocal
from ..services.privacy import purge_expired


def main() -> None:
    with SessionLocal() as db:
        print(purge_expired(db))


if __name__ == "__main__":
    main()
