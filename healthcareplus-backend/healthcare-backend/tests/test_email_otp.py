"""Email delivery of OTPs (Brevo). No real network calls."""
import json

import pytest

from app.core.config import settings
from app.services import email as email_service


@pytest.fixture()
def brevo(monkeypatch):
    monkeypatch.setattr(settings, "BREVO_API_KEY", "xkeysib-test")
    monkeypatch.setattr(settings, "MAIL_FROM_EMAIL", "noreply@example.com")
    calls = []

    class _Resp:
        status = 201

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_urlopen(req, timeout=0):
        calls.append(req)
        return _Resp()

    monkeypatch.setattr(email_service.urllib.request, "urlopen", fake_urlopen)
    return calls


def test_otp_email_goes_through_brevo_api(brevo):
    assert email_service.send_otp_email("pat@x.com", "admin login", "123456", 10) is True
    req = brevo[0]
    assert req.full_url == "https://api.brevo.com/v3/smtp/email"
    assert req.get_header("Api-key") == "xkeysib-test"
    body = json.loads(req.data)
    assert body["to"] == [{"email": "pat@x.com"}]
    assert body["sender"]["email"] == "noreply@example.com"
    assert "123456" in body["htmlContent"] and "123456" in body["textContent"]


def test_not_configured_returns_false_and_never_logs_code_in_production(monkeypatch, caplog):
    monkeypatch.setattr(settings, "BREVO_API_KEY", "")
    monkeypatch.setattr(settings, "BREVO_SMTP_LOGIN", "")
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    with caplog.at_level("DEBUG"):
        assert email_service.send_otp_email("pat@x.com", "login", "987654", 10) is False
    assert "987654" not in caplog.text


def test_dev_mode_logs_code_when_unconfigured(monkeypatch, caplog):
    monkeypatch.setattr(settings, "BREVO_API_KEY", "")
    monkeypatch.setattr(settings, "BREVO_SMTP_LOGIN", "")
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")
    with caplog.at_level("WARNING"):
        email_service.send_otp_email("pat@x.com", "login", "555111", 10)
    assert "555111" in caplog.text


def test_api_failure_does_not_raise(monkeypatch):
    monkeypatch.setattr(settings, "BREVO_API_KEY", "xkeysib-test")
    monkeypatch.setattr(settings, "MAIL_FROM_EMAIL", "noreply@example.com")

    def boom(req, timeout=0):
        raise OSError("network down")

    monkeypatch.setattr(email_service.urllib.request, "urlopen", boom)
    assert email_service.send_otp_email("pat@x.com", "login", "111222", 10) is False
