"""Rider screen data (patient contact, lab address) and the report-a-problem flow."""
import pytest

from app.core.security import create_access_token, hash_password
from app.models.lab import LabCompany, LabTest
from app.models.order import Order, OrderStatus
from app.models.patient import Patient
from app.models.user import User, UserRole

API = "/api/v1"


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    monkeypatch.setattr("app.routes.orders.notify_user", lambda *a, **k: None)
    monkeypatch.setattr("app.routes.payments.notify_user", lambda *a, **k: None)


def mk(db, role, email, phone, name):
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
def setup(client, db):
    patient = mk(db, UserRole.PATIENT, "p@x.com", "9200000001", "Pat Ient")
    rider = mk(db, UserRole.RIDER, "r@x.com", "9200000002", "Ride Er")
    other_rider = mk(db, UserRole.RIDER, "r2@x.com", "9200000003", "Other Rider")
    admin = mk(db, UserRole.ADMIN, "a@x.com", "9200000004", "Admin")
    lab = LabCompany(slug="lab-a", name="Lab A", address="5 Boring Road, Patna", contact_phone="9876500000")
    db.add(lab)
    db.flush()
    t = LabTest(company_id=lab.id, name="CBC", category="Blood", price=300)
    db.add(t)
    db.commit()
    r = client.post(
        f"{API}/orders/",
        headers=auth(patient),
        json={
            "lab_test_ids": [t.id],
            "pickup_address": "12 Kankarbagh, Patna",
            "pickup_date": "2030-01-01",
            "pickup_time": "09:00:00",
            "payment_method": "cod",
        },
    )
    assert r.status_code in (200, 201), r.text
    oid = r.json()["id"]
    a = client.patch(f"{API}/orders/{oid}/assign", headers=auth(admin), json={"rider_id": rider.id})
    assert a.status_code == 200, a.text
    return {"oid": oid, "rider": rider, "other": other_rider, "admin": admin, "patient": patient}


def test_rider_sees_patient_contact_and_lab_address(client, setup):
    r = client.get(f"{API}/orders/rider/me", headers=auth(setup["rider"]))
    order = r.json()[0]
    assert order["patient_name"] == "Pat Ient" and order["patient_phone"] == "9200000001"
    drop = order["lab_dropoffs"][0]
    assert drop["lab_address"] == "5 Boring Road, Patna" and drop["lab_contact_phone"] == "9876500000"


def test_issue_before_pickup_returns_order_to_admin_queue(client, db, setup):
    r = client.post(
        f"{API}/orders/{setup['oid']}/rider/issue",
        headers=auth(setup["rider"]),
        json={"reason": "patient_unavailable", "note": "Door locked, phone off"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "pending" and body["rider_id"] is None
    assert "Patient not available" in body["rider_issue"] and "Door locked" in body["rider_issue"]
    # it is no longer on this rider's list
    assert client.get(f"{API}/orders/rider/me", headers=auth(setup["rider"])).json() == []


def test_other_rider_cannot_report_on_someone_elses_order(client, setup):
    r = client.post(
        f"{API}/orders/{setup['oid']}/rider/issue",
        headers=auth(setup["other"]),
        json={"reason": "other"},
    )
    assert r.status_code == 403


def test_lab_closed_not_allowed_before_pickup(client, setup):
    r = client.post(
        f"{API}/orders/{setup['oid']}/rider/issue", headers=auth(setup["rider"]), json={"reason": "lab_closed"}
    )
    assert r.status_code == 400


def test_issue_after_pickup_keeps_rider_and_flags_order(client, db, setup):
    order = db.get(Order, setup["oid"])
    order.status = OrderStatus.PICKED_UP
    db.commit()
    r = client.post(
        f"{API}/orders/{setup['oid']}/rider/issue", headers=auth(setup["rider"]), json={"reason": "lab_closed"}
    )
    assert r.status_code == 200
    assert r.json()["status"] == "picked_up" and r.json()["rider_id"] == setup["rider"].id
    assert "Lab closed" in r.json()["rider_issue"]
    # patient reasons don't apply once the sample is collected
    bad = client.post(
        f"{API}/orders/{setup['oid']}/rider/issue",
        headers=auth(setup["rider"]),
        json={"reason": "patient_unavailable"},
    )
    assert bad.status_code == 400


def test_cannot_drop_order_after_collecting_cash(client, db, setup):
    order = db.get(Order, setup["oid"])
    order.payment.status = "paid"
    db.commit()
    r = client.post(
        f"{API}/orders/{setup['oid']}/rider/issue", headers=auth(setup["rider"]), json={"reason": "wrong_address"}
    )
    assert r.status_code == 400 and "cash" in r.json()["detail"].lower()
