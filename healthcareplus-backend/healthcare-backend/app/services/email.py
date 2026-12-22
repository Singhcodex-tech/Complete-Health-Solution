import json
import logging
import smtplib
import urllib.error
import urllib.request
from email.message import EmailMessage
from html import escape

from app.core.config import settings

logger = logging.getLogger("healthcareplus.email")

BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"
_TIMEOUT_SECONDS = 10


def email_configured() -> bool:
    if not settings.MAIL_FROM_EMAIL:
        return False
    return bool(
        settings.BREVO_API_KEY or (settings.BREVO_SMTP_LOGIN and settings.BREVO_SMTP_PASSWORD)
    )


def _send_via_brevo_api(to_email: str, subject: str, html: str, text: str) -> bool:
    body = json.dumps(
        {
            "sender": {"name": settings.MAIL_FROM_NAME, "email": settings.MAIL_FROM_EMAIL},
            "to": [{"email": to_email}],
            "subject": subject,
            "htmlContent": html,
            "textContent": text,
        }
    ).encode()
    req = urllib.request.Request(
        BREVO_API_URL,
        data=body,
        method="POST",
        headers={
            "api-key": settings.BREVO_API_KEY,
            "content-type": "application/json",
            "accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=_TIMEOUT_SECONDS) as resp:
            return 200 <= resp.status < 300
    except urllib.error.HTTPError as e:
        # Brevo explains the problem in the body (bad key, unverified sender, quota...).
        logger.error("Brevo API rejected the email (%s): %s", e.code, e.read()[:300])
    except Exception:
        logger.exception("Could not reach the Brevo API")
    return False


def _send_via_smtp(to_email: str, subject: str, html: str, text: str) -> bool:
    msg = EmailMessage()
    msg["From"] = f"{settings.MAIL_FROM_NAME} <{settings.MAIL_FROM_EMAIL}>"
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(text)
    msg.add_alternative(html, subtype="html")
    try:
        with smtplib.SMTP(
            settings.BREVO_SMTP_HOST, settings.BREVO_SMTP_PORT, timeout=_TIMEOUT_SECONDS
        ) as smtp:
            smtp.starttls()
            smtp.login(settings.BREVO_SMTP_LOGIN, settings.BREVO_SMTP_PASSWORD)
            smtp.send_message(msg)
        return True
    except Exception:
        logger.exception(
            "SMTP send failed (Render's free plan blocks SMTP ports; use BREVO_API_KEY there)"
        )
        return False


def send_email(to_email: str, subject: str, html: str, text: str) -> bool:
    """Send one email. Returns True only if the provider accepted it. Never raises, so
    a mail outage cannot crash a login or booking request."""
    if not email_configured():
        logger.warning("Email not configured (set BREVO_API_KEY and MAIL_FROM_EMAIL).")
        return False
    if settings.BREVO_API_KEY:
        return _send_via_brevo_api(to_email, subject, html, text)
    return _send_via_smtp(to_email, subject, html, text)


def send_otp_email(to_email: str, label: str, code: str, minutes: int) -> bool:
    """Email a one-time code. The code itself is only ever logged in development."""
    name = escape(settings.MAIL_FROM_NAME)
    subject = f"{code} is your {settings.MAIL_FROM_NAME} verification code"
    text = (
        f"Your {settings.MAIL_FROM_NAME} code for {label} is {code}.\n"
        f"It is valid for {minutes} minutes. Never share this code with anyone.\n"
        f"If you did not request it, you can ignore this email."
    )
    html = f"""<!doctype html>
<html><body style="margin:0;padding:24px;background:#f4f6f8;font-family:Arial,Helvetica,sans-serif;color:#1c2733;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td align="center">
    <table role="presentation" width="440" cellpadding="0" cellspacing="0" style="max-width:440px;background:#ffffff;border-radius:12px;padding:28px;">
      <tr><td style="font-size:18px;font-weight:bold;color:#0f766e;">{name}</td></tr>
      <tr><td style="padding-top:14px;font-size:15px;">Use this code for <b>{escape(label)}</b>:</td></tr>
      <tr><td align="center" style="padding:18px 0;">
        <span style="display:inline-block;font-size:34px;letter-spacing:8px;font-weight:bold;background:#f0fdfa;border:1px solid #99f6e4;border-radius:10px;padding:12px 22px;">{escape(code)}</span>
      </td></tr>
      <tr><td style="font-size:13px;color:#51606f;line-height:1.5;">
        Valid for {minutes} minutes. <b>Never share this code</b> with anyone, including {name} staff.<br>
        If you did not request it, you can safely ignore this email.
      </td></tr>
    </table>
  </td></tr></table>
</body></html>"""
    ok = send_email(to_email, subject, html, text)
    if not ok and not email_configured() and settings.ENVIRONMENT != "production":
        logger.warning("[DEV ONLY - email not configured] OTP for %s is %s", to_email, code)
    return ok
