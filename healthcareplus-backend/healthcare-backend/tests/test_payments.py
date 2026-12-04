"""Payments: COD + online (mock gateway), audit trail, admin reporting."""
import re

import pytest

from app.core.config import settings
from app.core.security import create_access_token, hash_password
from app.models.lab import LabCompany, LabTest
from app.models.patient import Patient
from app.models.user import User, UserRole

API = "/api/v1"


@pytest.fixture(autouse=True)
def _no_sms(monkeypatch):
    monkeypatch.setattr("app.routes.orders.send_sms", lambda *a, **k: None)
    monkeypatch.setattr("app.routes.payments.send_sms", lambda *a, **k: None)
    monkeypatch.setattr("app.routes.bookings.send_booking_confirmation_sms", lambda *a, **k: None)


def mk_user(db, role, email, phone, name="Test User"):
    u = User(full_name=name, email=email, phone=phone, hashed_password=hash_password("x"), role=role)
    db.add(u)
    db.flush()
    if role == UserRole.PATIENT:
        db.add(Patient(user_id=u.id))
    db.commit()
    return u


def auth(u):
    return {"Authorization": f"Bearer {create_access_token(u.id, u.role.value)}"}


@pytest.fixture()
def patient(db):
    return mk_user(db, UserRole.PATIENT, "pat@x.com", "9100000001", "Pat Ient")


@pytest.fixture()
def tests_ids(db):
    lab = LabCompany(slug="lab-a", name="Lab A")
    db.add(lab)
    db.flush()
    cbc = LabTest(company_id=lab.id, name="CBC", category="Blood", price=350)
    tsh = LabTest(company_id=lab.id, name="TSH", category="Thyroid", price=150)
    free = LabTest(company_id=lab.id, name="Free camp", category="Blood", price=0)
    db.add_all([cbc, tsh, free])
    db.commit()
    return {"cbc": cbc.id, "tsh": tsh.id, "free": free.id}


def place(client, user, ids, method=None):
    body = {
        "lab_test_ids": ids,
        "pickup_address": "12 Kankarbagh, Patna",
        "pickup_date": "2030-01-01",
        "pickup_time": "09:00:00",
    }
    if method:
        body["payment_method"] = method
    return client.post(f"{API}/orders/", json=body, headers=auth(user))


def pay_online(client, user, payment_id):
    h = auth(user)
    assert client.post(f"{API}/payments/{payment_id}/start", headers=h).status_code == 200
    mock = client.post(f"{API}/payments/{payment_id}/mock-pay", headers=h).json()
    return client.post(f"{API}/payments/{payment_id}/verify", headers=h, json=mock)


# ── creation ───────────────────────────────────────────────────────────────
def test_order_creates_cod_payment_by_default(client, patient, tests_ids):
    r = place(client, patient, [tests_ids["cbc"], tests_ids["tsh"]])
    assert r.status_code == 201, r.text
    p = r.json()["payment"]
    assert p["method"] == "cod" and p["status"] == "pending"
    assert p["amount_paise"] == 50000 and p["amount"] == 500
    assert re.fullmatch(r"JVN-\d{8}-[0-9A-F]{6}", p["receipt_no"])

    mine = client.get(f"{API}/payments/me", headers=auth(patient)).json()
    assert [x["id"] for x in mine] == [p["id"]]
    orders = client.get(f"{API}/orders/me", headers=auth(patient)).json()
    assert orders[0]["payment"]["id"] == p["id"]


def test_online_payment_happy_path_and_audit_trail(client, db, patient, tests_ids):
    pid = place(client, patient, [tests_ids["cbc"]], "online").json()["payment"]["id"]
    started = client.post(f"{API}/payments/{pid}/start", headers=auth(patient)).json()
    assert started["provider_order_id"].startswith("order_mock_") and started["amount_paise"] == 35000

    mock = client.post(f"{API}/payments/{pid}/mock-pay", headers=auth(patient)).json()
    ok = client.post(f"{API}/payments/{pid}/verify", headers=auth(patient), json=mock)
    assert ok.status_code == 200 and ok.json()["status"] == "paid" and ok.json()["paid_at"]

    again = client.post(f"{API}/payments/{pid}/verify", headers=auth(patient), json=mock)  # double submit
    assert again.status_code == 200 and again.json()["status"] == "paid"

    orders = client.get(f"{API}/orders/me", headers=auth(patient)).json()
    assert orders[0]["payment"]["status"] == "paid"

    admin = mk_user(db, UserRole.ADMIN, "adm@x.com", "9100000002")
    d = client.get(f"{API}/payments/admin/{pid}", headers=auth(admin)).json()
    assert [e["event"] for e in d["events"]] == ["created", "online_started", "paid_online"]
    assert d["provider_payment_id"] == mock["provider_payment_id"] and d["patient_name"] == "Pat Ient"


def test_bad_signature_rejected_and_logged(client, db, patient, tests_ids):
    pid = place(client, patient, [tests_ids["cbc"]], "online").json()["payment"]["id"]
    client.post(f"{API}/payments/{pid}/start", headers=auth(patient))
    bad = client.post(f"{API}/payments/{pid}/verify", headers=auth(patient),
                      json={"provider_payment_id": "pay_fake_1", "provider_signature": "0" * 64})
    assert bad.status_code == 400
    admin = mk_user(db, UserRole.ADMIN, "adm@x.com", "9100000002")
    d = client.get(f"{API}/payments/admin/{pid}", headers=auth(admin)).json()
    assert d["status"] == "pending" and "signature_mismatch" in [e["event"] for e in d["events"]]


def test_signature_for_another_payment_does_not_work(client, db, patient, tests_ids):
    a = place(client, patient, [tests_ids["cbc"]], "online").json()["payment"]["id"]
    b = place(client, patient, [tests_ids["tsh"]], "online").json()["payment"]["id"]
    for x in (a, b):
        client.post(f"{API}/payments/{x}/start", headers=auth(patient))
    sig_a = client.post(f"{API}/payments/{a}/mock-pay", headers=auth(patient)).json()
    assert client.post(f"{API}/payments/{b}/verify", headers=auth(patient), json=sig_a).status_code == 400


def test_failed_then_retry_then_switch_to_cod(client, patient, tests_ids):
    pid = place(client, patient, [tests_ids["cbc"]], "online").json()["payment"]["id"]
    h = auth(patient)
    first = client.post(f"{API}/payments/{pid}/start", headers=h).json()
    f = client.post(f"{API}/payments/{pid}/fail", headers=h, json={"reason": "Closed the window"})
    assert f.json()["status"] == "failed" and f.json()["failure_reason"] == "Closed the window"

    second = client.post(f"{API}/payments/{pid}/start", headers=h).json()  # retry reuses the gateway order
    assert second["provider_order_id"] == first["provider_order_id"]
    assert client.post(f"{API}/payments/{pid}/fail", headers=h, json={}).status_code == 200

    sw = client.post(f"{API}/payments/{pid}/change-method", headers=h, json={"method": "cod"})
    assert sw.status_code == 200 and sw.json()["method"] == "cod" and sw.json()["status"] == "pending"
    assert client.post(f"{API}/payments/{pid}/start", headers=h).status_code == 400  # COD can't open checkout


def test_cannot_change_method_after_paid(client, patient, tests_ids):
    pid = place(client, patient, [tests_ids["cbc"]], "online").json()["payment"]["id"]
    assert pay_online(client, patient, pid).status_code == 200
    r = client.post(f"{API}/payments/{pid}/change-method", headers=auth(patient), json={"method": "cod"})
    assert r.status_code == 400


def test_cod_can_switch_to_online_and_pay(client, patient, tests_ids):
    pid = place(client, patient, [tests_ids["cbc"]]).json()["payment"]["id"]
    r = client.post(f"{API}/payments/{pid}/change-method", headers=auth(patient), json={"method": "online"})
    assert r.status_code == 200 and r.json()["method"] == "online"
    assert pay_online(client, patient, pid).json()["status"] == "paid"


def test_other_patient_cannot_touch_payment(client, db, patient, tests_ids):
    pid = place(client, patient, [tests_ids["cbc"]], "online").json()["payment"]["id"]
    other = mk_user(db, UserRole.PATIENT, "o@x.com", "9100000009")
    for path in ("start", "mock-pay", "fail"):
        assert client.post(f"{API}/payments/{pid}/{path}", headers=auth(other), json={}).status_code == 404
    assert client.post(f"{API}/payments/{pid}/change-method", headers=auth(other),
                       json={"method": "cod"}).status_code == 404


def test_zero_amount_cannot_be_paid_online(client, db, patient, tests_ids):
    r = place(client, patient, [tests_ids["free"]], "online")
    assert r.status_code == 400
    assert client.get(f"{API}/orders/me", headers=auth(patient)).json() == []  # no half-created order
    assert place(client, patient, [tests_ids["free"]]).status_code == 201  # COD for a free test is fine


def test_online_unavailable_when_provider_not_configured(client, patient, tests_ids, monkeypatch):
    pid = place(client, patient, [tests_ids["cbc"]], "online").json()["payment"]["id"]
    monkeypatch.setattr(settings, "PAYMENT_PROVIDER", "razorpay")  # nothing registered for it yet
    assert client.post(f"{API}/payments/{pid}/start", headers=auth(patient)).status_code == 503
    assert client.post(f"{API}/payments/{pid}/mock-pay", headers=auth(patient)).status_code == 503


def test_mock_pay_needs_started_checkout(client, patient, tests_ids):
    pid = place(client, patient, [tests_ids["cbc"]], "online").json()["payment"]["id"]
    assert client.post(f"{API}/payments/{pid}/mock-pay", headers=auth(patient)).status_code == 400


# ── COD collection ─────────────────────────────────────────────────────────
def _assign(client, db, order_id):
    admin = mk_user(db, UserRole.ADMIN, "adm@x.com", "9100000002")
    rider = mk_user(db, UserRole.RIDER, "rid@x.com", "9100000003", "Rita Rider")
    r = client.patch(f"{API}/orders/{order_id}/assign", headers=auth(admin), json={"rider_id": rider.id})
    assert r.status_code == 200, r.text
    return admin, rider


def test_cod_collection_rules(client, db, patient, tests_ids):
    o = place(client, patient, [tests_ids["cbc"]]).json()
    pid = o["payment"]["id"]
    admin, rider = _assign(client, db, o["id"])
    stranger = mk_user(db, UserRole.RIDER, "r2@x.com", "9100000004")

    assert client.post(f"{API}/payments/{pid}/collect", headers=auth(patient), json={}).status_code == 403
    assert client.post(f"{API}/payments/{pid}/collect", headers=auth(stranger), json={}).status_code == 403

    ok = client.post(f"{API}/payments/{pid}/collect", headers=auth(rider), json={"note": "Exact change"})
    assert ok.status_code == 200 and ok.json()["status"] == "paid"
    assert client.post(f"{API}/payments/{pid}/collect", headers=auth(admin), json={}).status_code == 400

    d = client.get(f"{API}/payments/admin/{pid}", headers=auth(admin)).json()
    assert d["collected_by_name"] == "Rita Rider" and d["note"] == "Exact change"
    assert [e["event"] for e in d["events"]] == ["created", "cod_collected"]


def test_admin_can_collect_and_online_cannot_be_collected(client, db, patient, tests_ids):
    cod = place(client, patient, [tests_ids["cbc"]]).json()["payment"]["id"]
    online = place(client, patient, [tests_ids["tsh"]], "online").json()["payment"]["id"]
    admin = mk_user(db, UserRole.ADMIN, "adm@x.com", "9100000002")
    assert client.post(f"{API}/payments/{cod}/collect", headers=auth(admin), json={}).status_code == 200
    assert client.post(f"{API}/payments/{online}/collect", headers=auth(admin), json={}).status_code == 400


# ── refunds ────────────────────────────────────────────────────────────────
def test_refund_rules(client, db, patient, tests_ids):
    pid = place(client, patient, [tests_ids["cbc"]], "online").json()["payment"]["id"]
    admin = mk_user(db, UserRole.ADMIN, "adm@x.com", "9100000002")
    body = {"reason": "Test cancelled"}
    assert client.post(f"{API}/payments/{pid}/refund", headers=auth(admin), json=body).status_code == 400  # unpaid
    pay_online(client, patient, pid)
    assert client.post(f"{API}/payments/{pid}/refund", headers=auth(patient), json=body).status_code == 403
    ok = client.post(f"{API}/payments/{pid}/refund", headers=auth(admin), json=body)
    assert ok.status_code == 200 and ok.json()["status"] == "refunded"
    assert client.post(f"{API}/payments/{pid}/refund", headers=auth(admin), json=body).status_code == 400
    d = client.get(f"{API}/payments/admin/{pid}", headers=auth(admin)).json()
    assert d["refund_reason"] == "Test cancelled" and d["events"][-1]["event"] == "refunded"


# ── admin reporting ────────────────────────────────────────────────────────
def test_admin_list_filters_summary_and_export(client, db, tests_ids):
    admin = mk_user(db, UserRole.ADMIN, "adm@x.com", "9100000002")
    ann = mk_user(db, UserRole.PATIENT, "ann@x.com", "9100000011", "Ann")
    bob = mk_user(db, UserRole.PATIENT, "bob@x.com", "9100000012", "=HYPERLINK(\"evil\")")
    cat = mk_user(db, UserRole.PATIENT, "cat@x.com", "9100000013", "Cat")

    place(client, ann, [tests_ids["cbc"]])  # COD pending 350
    cod_paid = place(client, bob, [tests_ids["tsh"]]).json()  # COD collected 150
    client.post(f"{API}/payments/{cod_paid['payment']['id']}/collect", headers=auth(admin), json={})
    on = place(client, cat, [tests_ids["cbc"], tests_ids["tsh"]], "online").json()  # online paid 500
    assert pay_online(client, cat, on["payment"]["id"]).status_code == 200
    failed = place(client, ann, [tests_ids["tsh"]], "online").json()["payment"]["id"]  # online failed 150
    client.post(f"{API}/payments/{failed}/start", headers=auth(ann))
    client.post(f"{API}/payments/{failed}/fail", headers=auth(ann), json={})

    s = client.get(f"{API}/payments/admin/summary", headers=auth(admin)).json()
    assert s["total_payments"] == 4
    assert s["paid_total"] == 650 and s["paid_online_total"] == 500 and s["paid_cod_total"] == 150
    assert s["cod_to_collect_total"] == 350 and s["cod_to_collect_count"] == 1
    assert s["online_pending_total"] == 150 and s["failed_count"] == 1 and s["refunded_total"] == 0

    lst = lambda **p: client.get(f"{API}/payments/admin/list", params=p, headers=auth(admin)).json()  # noqa: E731
    assert lst()["total"] == 4
    assert lst(status="paid")["total"] == 2
    assert lst(method="cod")["total"] == 2
    assert lst(method="online", status="failed")["total"] == 1
    assert lst(q="Ann")["total"] == 2
    assert lst(q="9100000013")["items"][0]["patient_name"] == "Cat"
    receipt = lst(q="Cat")["items"][0]["receipt_no"]
    assert lst(q=receipt)["total"] == 1
    assert lst(q=on["id"][:8])["items"][0]["order_ref"] == on["id"][:8]
    assert len(lst(page_size=2)["items"]) == 2 and lst(page_size=2, page=2)["total"] == 4
    assert lst(date_from="2000-01-01", date_to="2000-01-02")["total"] == 0
    assert lst(date_from="2000-01-01")["total"] == 4

    csv_ = client.get(f"{API}/payments/admin/export.csv", params={"status": "paid"}, headers=auth(admin))
    assert csv_.status_code == 200 and csv_.headers["content-type"].startswith("text/csv")
    lines = csv_.text.strip().splitlines()
    assert lines[0].startswith("Receipt,") and len(lines) == 3
    assert "'=HYPERLINK" in csv_.text and ",=HYPERLINK" not in csv_.text  # formula neutralised


def test_admin_endpoints_are_admin_only(client, db, patient, tests_ids):
    pid = place(client, patient, [tests_ids["cbc"]]).json()["payment"]["id"]
    for path in ("admin/list", "admin/summary", "admin/export.csv", f"admin/{pid}"):
        assert client.get(f"{API}/payments/{path}", headers=auth(patient)).status_code == 403
        assert client.get(f"{API}/payments/{path}").status_code == 401


# ── service bookings ───────────────────────────────────────────────────────
def book(client, user, slug="doctor-home-visit", method=None):
    body = {"service_slug": slug, "preferred_date": "2030-01-01", "preferred_time": "10:00:00"}
    if method:
        body["payment_method"] = method
    return client.post(f"{API}/bookings/", json=body, headers=auth(user))


def test_priced_booking_gets_a_payment_and_can_be_paid_online(client, patient):
    r = book(client, patient, "doctor-home-visit", "online")
    assert r.status_code == 201, r.text
    p = r.json()["payment"]
    assert p["method"] == "online" and p["status"] == "pending" and p["amount"] == 999

    assert pay_online(client, patient, p["id"]).json()["status"] == "paid"
    mine = client.get(f"{API}/bookings/me", headers=auth(patient)).json()
    assert mine[0]["payment"]["status"] == "paid"


def test_booking_defaults_to_cod_and_quote_services_take_no_payment(client, patient):
    cod = book(client, patient, "physiotherapy").json()["payment"]
    assert cod["method"] == "cod" and cod["amount"] == 599
    quote = book(client, patient, "icu-care-at-home", "online")
    assert quote.status_code == 201 and quote.json()["payment"] is None
    assert book(client, patient, "medical-insurance-assistance").json()["payment"] is None


def test_pricing_endpoint_lists_payable_services(client):
    prices = client.get(f"{API}/bookings/pricing").json()
    assert prices["doctor-home-visit"] == 999 and "icu-care-at-home" not in prices


def test_browser_cannot_choose_the_booking_price(client, patient):
    r = client.post(f"{API}/bookings/", headers=auth(patient), json={
        "service_slug": "doctor-home-visit", "preferred_date": "2030-01-01",
        "preferred_time": "10:00:00", "payment_method": "cod", "amount": 1, "price": 1})
    assert r.json()["payment"]["amount"] == 999


def test_booking_cash_is_collected_by_admin_not_riders(client, db, patient):
    pid = book(client, patient).json()["payment"]["id"]
    rider = mk_user(db, UserRole.RIDER, "rid@x.com", "9100000003")
    admin = mk_user(db, UserRole.ADMIN, "adm@x.com", "9100000002")
    assert client.post(f"{API}/payments/{pid}/collect", headers=auth(rider), json={}).status_code == 403
    assert client.post(f"{API}/payments/{pid}/collect", headers=auth(admin), json={}).status_code == 200


def test_admin_sees_booking_payments(client, db, patient, tests_ids):
    admin = mk_user(db, UserRole.ADMIN, "adm@x.com", "9100000002")
    b = book(client, patient, "doctor-home-visit").json()
    place(client, patient, [tests_ids["cbc"]])
    lst = client.get(f"{API}/payments/admin/list", headers=auth(admin)).json()
    assert lst["total"] == 2
    kinds = {i["kind"]: i for i in lst["items"]}
    assert kinds["booking"]["item_label"] == "Doctor Home Visit" and kinds["booking"]["order_ref"] == b["id"][:8]
    assert kinds["order"]["item_label"] == "1 test"
    by_id = client.get(f"{API}/payments/admin/list", params={"q": b["id"][:8]}, headers=auth(admin)).json()
    assert [i["kind"] for i in by_id["items"]] == ["booking"]
    d = client.get(f"{API}/payments/admin/{b['payment']['id']}", headers=auth(admin)).json()
    assert d["kind"] == "booking" and d["events"][0]["event"] == "created"
    csv_ = client.get(f"{API}/payments/admin/export.csv", headers=auth(admin)).text
    assert "booking" in csv_ and "Doctor Home Visit" in csv_


# ── admin adjusts the amount ───────────────────────────────────────────────
def test_admin_adjusts_unpaid_amount_and_gateway_order_is_renewed(client, db, patient):
    admin = mk_user(db, UserRole.ADMIN, "adm@x.com", "9100000002")
    pid = book(client, patient, "home-nursing-care", "online").json()["payment"]["id"]
    first = client.post(f"{API}/payments/{pid}/start", headers=auth(patient)).json()
    assert first["amount_paise"] == 129900

    r = client.post(f"{API}/payments/{pid}/adjust-amount", headers=auth(admin),
                    json={"amount": 3897, "reason": "3 days of nursing"})
    assert r.status_code == 200 and r.json()["amount"] == 3897
    second = client.post(f"{API}/payments/{pid}/start", headers=auth(patient)).json()
    assert second["amount_paise"] == 389700 and second["provider_order_id"] != first["provider_order_id"]

    assert pay_online(client, patient, pid).json()["status"] == "paid"
    again = client.post(f"{API}/payments/{pid}/adjust-amount", headers=auth(admin),
                        json={"amount": 10, "reason": "too late"})
    assert again.status_code == 400
    d = client.get(f"{API}/payments/admin/{pid}", headers=auth(admin)).json()
    assert "amount_changed" in [e["event"] for e in d["events"]]


def test_adjust_amount_permissions_and_validation(client, db, patient):
    admin = mk_user(db, UserRole.ADMIN, "adm@x.com", "9100000002")
    pid = book(client, patient).json()["payment"]["id"]
    ok_body = {"amount": 500, "reason": "negotiated"}
    assert client.post(f"{API}/payments/{pid}/adjust-amount", headers=auth(patient), json=ok_body).status_code == 403
    assert client.post(f"{API}/payments/{pid}/adjust-amount", headers=auth(admin),
                       json={"amount": 0, "reason": "free"}).status_code == 422
    assert client.post(f"{API}/payments/{pid}/adjust-amount", headers=auth(admin), json=ok_body).status_code == 200


# ── upgrading a database created by the first payments release ─────────────
def test_migration_adds_booking_support_and_keeps_rows():
    from sqlalchemy import create_engine, inspect, text

    from app.db_migrate import ensure_payment_booking_support
    from app.models.payment import Payment

    engine = create_engine("sqlite://")
    with engine.begin() as c:
        c.execute(text("""CREATE TABLE payments (
            id VARCHAR(36) PRIMARY KEY, receipt_no VARCHAR(32) NOT NULL, order_id VARCHAR(36) NOT NULL UNIQUE,
            user_id VARCHAR(36) NOT NULL, amount_paise INTEGER NOT NULL, currency VARCHAR(3) NOT NULL,
            method VARCHAR(10) NOT NULL, status VARCHAR(12) NOT NULL, provider VARCHAR(20),
            provider_order_id VARCHAR(64), provider_payment_id VARCHAR(64), provider_signature VARCHAR(255),
            attempts INTEGER NOT NULL, failure_reason VARCHAR(255), collected_by_id VARCHAR(36), note VARCHAR(255),
            refunded_at DATETIME, refund_reason VARCHAR(255), created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL, paid_at DATETIME)"""))
        c.execute(text("""INSERT INTO payments (id, receipt_no, order_id, user_id, amount_paise, currency, method,
            status, attempts, created_at, updated_at) VALUES ('p1','JVN-OLD','o1','u1',35000,'INR','cod',
            'pending',0,'2026-01-01','2026-01-01')"""))

    ensure_payment_booking_support(engine)
    ensure_payment_booking_support(engine)  # safe to run again

    assert "booking_id" in {c["name"] for c in inspect(engine).get_columns("payments")}
    with engine.begin() as c:
        assert c.execute(text("SELECT receipt_no, order_id, amount_paise FROM payments")).one() == ("JVN-OLD", "o1", 35000)
        c.execute(Payment.__table__.insert().values(
            id="p2", receipt_no="JVN-NEW", booking_id="b1", user_id="u1", amount_paise=99900, currency="INR",
            method="cod", status="pending", attempts=0))
        assert c.execute(text("SELECT COUNT(*) FROM payments")).scalar() == 2
