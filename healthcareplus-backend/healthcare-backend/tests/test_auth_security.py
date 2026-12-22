"""Rate limits, lockout, admin 2FA, password reset and phone verification."""
import re

import pytest

from app.core.config import settings
from app.core.security import create_access_token, hash_password
from app.models.patient import Patient
from app.models.user import User, UserRole

PW = "Passw0rd1"


class _Sent(list):
    def last_code(self) -> str:
        return re.search(r"\b(\d{6})\b", self[-1][1]).group(1)


@pytest.fixture()
def sms(monkeypatch):
    """Capture emailed OTPs instead of sending them."""
    sent = _Sent()
    monkeypatch.setattr(
        "app.services.otp.send_otp_email",
        lambda to, label, code, minutes: sent.append((to, f"{label}: {code}")) or True,
    )
    return sent


def make_user(db, role=UserRole.PATIENT, email="u@x.com", phone="9000000010", verified=False):
    u = User(full_name="U", email=email, phone=phone, hashed_password=hash_password(PW),
             role=role, phone_verified=verified)
    db.add(u)
    db.flush()
    if role == UserRole.PATIENT:
        db.add(Patient(user_id=u.id))
    db.commit()
    return u


def login(client, email="u@x.com", password=PW):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


# ── rate limiting / lockout ────────────────────────────────────────────────
def test_account_locks_after_repeated_wrong_passwords(client, db):
    make_user(db)
    for _ in range(settings.LOGIN_MAX_FAILURES):
        assert login(client, password="wrong-pass1").status_code == 401
    r = login(client)  # even the right password is refused while locked
    assert r.status_code == 429
    assert "Retry-After" in r.headers


def test_successful_login_clears_failure_count(client, db):
    make_user(db)
    for _ in range(settings.LOGIN_MAX_FAILURES - 1):
        login(client, password="wrong-pass1")
    assert login(client).status_code == 200
    for _ in range(settings.LOGIN_MAX_FAILURES - 1):
        assert login(client, password="wrong-pass1").status_code == 401


def test_login_is_rate_limited_per_ip(client, db):
    for i in range(10):
        client.post("/api/v1/auth/login", json={"email": f"n{i}@x.com", "password": "whatever1"})
    r = client.post("/api/v1/auth/login", json={"email": "z@x.com", "password": "whatever1"})
    assert r.status_code == 429


def test_register_is_rate_limited(client):
    codes = []
    for i in range(6):
        r = client.post("/api/v1/auth/register", json={
            "full_name": "Test User", "email": f"r{i}@x.com", "phone": f"90000001{i:02d}", "password": PW})
        codes.append(r.status_code)
    assert codes[:5] == [201] * 5 and codes[5] == 429


def test_register_rejects_weak_password(client):
    for bad in ["short1", "onlyletters", "12345678"]:
        r = client.post("/api/v1/auth/register", json={
            "full_name": "Test User", "email": "w@x.com", "phone": "9000000200", "password": bad})
        assert r.status_code == 422


# ── admin 2FA ──────────────────────────────────────────────────────────────
def test_admin_login_needs_otp(client, db, sms):
    admin = make_user(db, UserRole.ADMIN, "adm@x.com", "9000000300")
    r = login(client, "adm@x.com")
    assert r.status_code == 200
    body = r.json()
    assert body["otp_required"] is True and body["role"] == "admin" and "access_token" not in body
    assert sms and sms[-1][0] == admin.email

    bad = client.post("/api/v1/auth/verify-login-otp", json={"user_id": admin.id, "code": "000000"})
    assert bad.status_code == 400
    ok = client.post("/api/v1/auth/verify-login-otp", json={"user_id": admin.id, "code": sms.last_code()})
    assert ok.status_code == 200 and ok.json()["role"] == "admin"


def test_admin_2fa_can_be_switched_off(client, db, monkeypatch):
    make_user(db, UserRole.ADMIN, "adm@x.com", "9000000300")
    monkeypatch.setattr(settings, "ADMIN_2FA_REQUIRED", False)
    assert "access_token" in login(client, "adm@x.com").json()


def test_patient_login_has_no_otp_step(client, db):
    make_user(db)
    assert "access_token" in login(client).json()


def test_admin_otp_cannot_be_used_for_a_patient_account(client, db, sms):
    admin = make_user(db, UserRole.ADMIN, "adm@x.com", "9000000300")
    patient = make_user(db)
    login(client, "adm@x.com")
    r = client.post("/api/v1/auth/verify-login-otp", json={"user_id": patient.id, "code": sms.last_code()})
    assert r.status_code == 404
    assert admin.id != patient.id


# ── password reset ─────────────────────────────────────────────────────────
def test_forgot_password_does_not_reveal_accounts(client, db, sms):
    make_user(db)
    known = client.post("/api/v1/auth/forgot-password", json={"email": "u@x.com"})
    unknown = client.post("/api/v1/auth/forgot-password", json={"email": "nobody@x.com"})
    assert known.status_code == unknown.status_code == 200
    assert known.json() == unknown.json()
    assert len(sms) == 1  # only the real account got an email


def test_reset_password_flow_and_old_sessions_die(client, db, sms):
    u = make_user(db)
    old_token = create_access_token(u.id, u.role.value)
    old_headers = {"Authorization": f"Bearer {old_token}"}
    assert client.get("/api/v1/auth/me", headers=old_headers).status_code == 200

    # lock the account first — a reset must lift it
    for _ in range(settings.LOGIN_MAX_FAILURES):
        login(client, password="wrong-pass1")
    assert login(client).status_code == 429

    client.post("/api/v1/auth/forgot-password", json={"email": "u@x.com"})
    code = sms.last_code()

    wrong = client.post("/api/v1/auth/reset-password",
                        json={"email": "u@x.com", "code": "000000", "new_password": "NewPassw0rd"})
    assert wrong.status_code == 400
    weak = client.post("/api/v1/auth/reset-password",
                       json={"email": "u@x.com", "code": code, "new_password": "short"})
    assert weak.status_code == 422

    import time
    time.sleep(1.1)  # token iat has 1s resolution
    ok = client.post("/api/v1/auth/reset-password",
                     json={"email": "u@x.com", "code": code, "new_password": "NewPassw0rd"})
    assert ok.status_code == 200

    assert client.get("/api/v1/auth/me", headers=old_headers).status_code == 401
    assert login(client, password=PW).status_code == 401
    fresh = login(client, password="NewPassw0rd")
    assert fresh.status_code == 200
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {fresh.json()['access_token']}"})
    assert me.status_code == 200 and me.json()["phone_verified"] is True

    reuse = client.post("/api/v1/auth/reset-password",
                        json={"email": "u@x.com", "code": code, "new_password": "Another1Pass"})
    assert reuse.status_code == 400  # code is single-use


def test_reset_with_unknown_email_is_a_plain_400(client):
    r = client.post("/api/v1/auth/reset-password",
                    json={"email": "nobody@x.com", "code": "123456", "new_password": "NewPassw0rd"})
    assert r.status_code == 400


# ── phone verification ─────────────────────────────────────────────────────
def _auth(u):
    return {"Authorization": f"Bearer {create_access_token(u.id, u.role.value)}"}


def test_phone_verification_flow(client, db, sms):
    u = make_user(db)
    h = _auth(u)
    assert client.get("/api/v1/auth/me", headers=h).json()["phone_verified"] is False
    assert client.post("/api/v1/auth/phone/send-otp", headers=h).status_code == 200
    assert client.post("/api/v1/auth/phone/verify", headers=h, json={"code": "000000"}).status_code == 400
    ok = client.post("/api/v1/auth/phone/verify", headers=h, json={"code": sms.last_code()})
    assert ok.status_code == 200 and ok.json()["phone_verified"] is True
    assert client.post("/api/v1/auth/phone/send-otp", headers=h).status_code == 400  # already verified


def test_phone_otp_requests_are_capped(client, db, sms):
    h = _auth(make_user(db))
    codes = [client.post("/api/v1/auth/phone/send-otp", headers=h).status_code for _ in range(4)]
    assert codes == [200, 200, 200, 429]


def test_booking_blocked_until_phone_verified_when_enforced(client, db, monkeypatch):
    monkeypatch.setattr(settings, "REQUIRE_PHONE_VERIFIED_FOR_BOOKING", True)
    u = make_user(db)
    r = client.post("/api/v1/bookings/", headers=_auth(u), json={})
    assert r.status_code == 403
    assert "verify your phone" in r.json()["detail"]


# ── new OTP purposes must not leak onto order endpoints ────────────────────
@pytest.mark.parametrize("purpose", ["admin_login", "password_reset", "phone_verify", "rider_login"])
def test_order_otp_endpoints_reject_account_purposes(client, db, purpose):
    rider = make_user(db, UserRole.RIDER, "rid@x.com", "9000000400")
    h = _auth(rider)
    r1 = client.post("/api/v1/orders/some-order/otp/request", headers=h, json={"purpose": purpose})
    r2 = client.post("/api/v1/orders/some-order/otp/verify", headers=h, json={"purpose": purpose, "code": "123456"})
    assert r1.status_code == 400 and r2.status_code == 400
