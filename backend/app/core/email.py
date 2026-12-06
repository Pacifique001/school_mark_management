import asyncio
import logging
import smtplib
from email.message import EmailMessage
from typing import Optional
from app.core.config import settings

logger = logging.getLogger(__name__)


def _send_email_sync(
    to_email: str,
    subject: str,
    text_body: str,
    html_body: Optional[str] = None,
) -> bool:
    if not settings.SMTP_HOST or not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        logger.info(
            "[EMAIL NOT SENT - SMTP NOT CONFIGURED] To=%s | Subject=%s | Body=%s",
            to_email,
            subject,
            text_body,
        )
        return False

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"{settings.SCHOOL_NAME} <{settings.SMTP_FROM_EMAIL}>"
    msg["To"] = to_email
    msg.set_content(text_body)
    if html_body:
        msg.add_alternative(html_body, subtype="html")

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
        if settings.SMTP_USE_TLS:
            server.starttls()
        server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        server.send_message(msg)
    return True


async def send_email(
    to_email: Optional[str],
    subject: str,
    text_body: str,
    html_body: Optional[str] = None,
) -> bool:
    """Sends an email via SMTP in a worker thread, or logs cleanly if SMTP is unconfigured."""
    if not to_email:
        return False
    try:
        return await asyncio.to_thread(_send_email_sync, to_email, subject, text_body, html_body)
    except Exception as exc:
        logger.warning("Failed to send email to %s: %s", to_email, exc)
        return False
