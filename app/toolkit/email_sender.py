"""Gmail SMTP sender, copied + scrubbed. Supports DEMO_RECIPIENT override and a daily cap."""
import json
import smtplib
import logging
from datetime import date
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from pathlib import Path

logger = logging.getLogger("ai-agent.email_sender")
LOG_PATH = Path(__file__).resolve().parent.parent.parent / "output" / "email_send_log.json"


def _today() -> str:
    return date.today().isoformat()


def _read_counts() -> dict:
    try:
        return json.loads(LOG_PATH.read_text())
    except Exception:
        return {}


def _write_count(day: str, n: int) -> None:
    counts = _read_counts()
    counts[day] = n
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_PATH.write_text(json.dumps(counts))


def _sent_today() -> int:
    return _read_counts().get(_today(), 0)


def send_email(to, subject, body, gmail_address, gmail_password,
               demo_recipient="", attachment=None, daily_cap=50) -> bool:
    """Send one email via Gmail SMTP. Returns True on success.

    If demo_recipient is set, the real `to` is overridden (safe demos).
    """
    if _sent_today() >= daily_cap:
        logger.warning("Daily cap %s reached — not sending.", daily_cap)
        return False
    if not gmail_address or not gmail_password:
        logger.error("Gmail credentials missing.")
        return False

    actual_to = demo_recipient or to
    msg = MIMEMultipart()
    msg["From"] = gmail_address
    msg["To"] = actual_to
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))
    if attachment:
        p = Path(attachment)
        if p.exists():
            with open(p, "rb") as f:
                part = MIMEApplication(f.read(), Name=p.name)
            part["Content-Disposition"] = f'attachment; filename="{p.name}"'
            msg.attach(part)

    try:
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(gmail_address, gmail_password)
            server.send_message(msg)
        _write_count(_today(), _sent_today() + 1)
        logger.info("Sent to %s", actual_to)
        return True
    except Exception as e:
        logger.error("SMTP send failed: %s", e)
        return False
