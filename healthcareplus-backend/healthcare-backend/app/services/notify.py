"""Plain (non-OTP) notifications: order updates, rider alerts, receipts.

Goes by email by default (free via Brevo) and by SMS too if OTP_CHANNEL allows it.
Best-effort: never raises, so a mail outage can't fail a booking or payment."""
import logging
from html import escape

from app.core.config import settings
from app.services.email import send_email
from app.services.sms import send_sms

logger = logging.getLogger("healthcareplus.notify")


def notify_user(
    *, to_email: str | None, to_phone: str | None, subject: str, message: str
) -> None:
    channel = settings.OTP_CHANNEL.lower()
    try:
        if channel in ("email", "both") and to_email:
            name = escape(settings.MAIL_FROM_NAME)
            html = (
                '<div style="font-family:Arial,Helvetica,sans-serif;max-width:480px;'
                'padding:20px;color:#1c2733;">'
                f'<p style="font-weight:bold;color:#0f766e;font-size:18px;margin:0 0 12px;">{name}</p>'
                f'<p style="font-size:15px;line-height:1.5;margin:0;">{escape(message)}</p></div>'
            )
            send_email(to_email, subject, html, message)
        if channel in ("sms", "both") and to_phone:
            send_sms(to_phone, message)
    except Exception:
        logger.exception("Notification failed")
