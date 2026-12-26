"""Start the whole platform on this computer: API + web interface on http://localhost:8000.

Used by start.bat (Windows) and start.sh (macOS / Linux). SQLite database in ./data,
uploads in ./data/uploads, detector from ./models/detector.joblib, demo accounts created.
"""
import os
import secrets
import sys
import threading
import time
import webbrowser

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
PORT = int(os.getenv("PORT", "8000"))


def _secret(name: str) -> str:
    """Random secret kept in data/ so that logins survive a restart."""
    path = os.path.join(DATA, f".{name}")
    if not os.path.exists(path):
        with open(path, "w") as f:
            f.write(secrets.token_urlsafe(48))
    return open(path).read().strip()


def main():
    os.makedirs(os.path.join(DATA, "uploads"), exist_ok=True)
    db_path = os.path.join(DATA, "aip.db").replace("\\", "/")
    env = {
        "DATABASE_URL": f"sqlite:///{db_path}",
        "UPLOAD_DIR": os.path.join(DATA, "uploads"),
        "SECRET_KEY": _secret("secret_key"),
        "PSEUDONYM_KEY": _secret("pseudonym_key"),
        "ML_PATH": os.path.join(ROOT, "ml"),
        "DETECTOR_MODEL_PATH": os.path.join(ROOT, "models", "detector.joblib"),
        "FRONTEND_DIR": os.path.join(ROOT, "frontend", "dist"),
        "DEMO_MODE": "1",
        "ANALYZE_ON_UPLOAD": "1",
        "REFERENCE_CHECK_ONLINE": os.getenv("REFERENCE_CHECK_ONLINE", "1"),
        "CORS_ORIGINS": f"http://localhost:{PORT}",
    }
    for k, v in env.items():
        os.environ.setdefault(k, v)
    sys.path.insert(0, os.path.join(ROOT, "backend"))
    import uvicorn

    url = f"http://localhost:{PORT}"
    print("\n  Academic Integrity Platform")
    print(f"  Open {url}   (teacher@demo.local / demo12345)")
    print("  Stop: close this window or press Ctrl+C\n")
    if os.getenv("NO_BROWSER") != "1":
        threading.Thread(target=lambda: (time.sleep(3), webbrowser.open(url)), daemon=True).start()
    uvicorn.run("app.main:app", host="127.0.0.1", port=PORT, log_level="warning")


if __name__ == "__main__":
    main()
