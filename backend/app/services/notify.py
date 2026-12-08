"""Delivery of released reports. In development the message is written to the log;
set SMTP_HOST to send real e-mail (only to the student who owns the report, NFR-03)."""
import logging
import os
import smtplib
from email.message import EmailMessage

log = logging.getLogger("aip.notify")


def send_report_released(student, report) -> str:
    host = os.getenv("SMTP_HOST")
    subject = "Your report is available"
    body = (f"Hello {student.full_name},\n\nYour instructor has released report #{report.id}. "
            "Open the platform to read it. If you disagree with the result, you can request a "
            "review there.\n")
    if not host:
        log.info("DEV MAIL to %s: %s", student.email, subject)
        return "logged"
    try:
        msg = EmailMessage()
        msg["From"] = os.getenv("SMTP_FROM", "noreply@localhost")
        msg["To"] = student.email
        msg["Subject"] = subject
        msg.set_content(body)
        with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", 587)), timeout=20) as s:
            if os.getenv("SMTP_STARTTLS", "1") == "1":
                s.starttls()
            if os.getenv("SMTP_USER"):
                s.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD", ""))
            s.send_message(msg)
        return "sent"
    except Exception as e:  # delivery failure is recorded, not raised (FR-10)
        log.warning("delivery failed for report %s: %s", report.id, e)
        return "failed"
