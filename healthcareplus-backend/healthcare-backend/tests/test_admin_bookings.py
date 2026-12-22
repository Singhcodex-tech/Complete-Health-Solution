"""Admin bookings list: patient contact details, status changes, access control."""
import pytest

from app.core.security import create_access_token, hash_password
from app.models.patient import Patient
from app.models.user import User, UserRole

API = "/api/v1"


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    monkeypatch.setattr("app.routes.bookings.notify_user", lambda *a, **k: None)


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
def booked(client, db):
    patient = mk(db, UserRole.PATIENT, "p@x.com", "9300000001", "Pat Ient")
    admin = mk(db, UserRole.ADMIN, "a@x.com", "9300000002", "Admin")
    r = client.post(
        f"{API}/bookings/",
        headers=auth(patient),
        json={
            "service_slug": "ambulance-services",
            "preferred_date": "2030-01-01",
            "preferred_time": "10:00:00",
            "is_emergency": True,
            "notes": "Chest pain",
        },
    )
    assert r.status_code == 201, r.text
    return {"patient": patient, "admin": admin, "id": r.json()["id"]}


def test_admin_sees_booking_with_patient_contact(client, booked):
    rows = client.get(f"{API}/bookings/", headers=auth(booked["admin"])).json()
    row = next(b for b in rows if b["id"] == booked["id"])
    assert row["patient_name"] == "Pat Ient"
    assert row["patient_phone"] == "9300000001" and row["patient_email"] == "p@x.com"
    assert row["is_emergency"] is True and row["service_slug"] == "ambulance-services"


def test_admin_can_change_status(client, booked):
    r = client.patch(
        f"{API}/bookings/{booked['id']}/status", headers=auth(booked["admin"]), json={"status": "confirmed"}
    )
    assert r.status_code == 200 and r.json()["status"] == "confirmed"


def test_patient_cannot_list_all_or_change_status(client, booked):
    assert client.get(f"{API}/bookings/", headers=auth(booked["patient"])).status_code == 403
    r = client.patch(
        f"{API}/bookings/{booked['id']}/status", headers=auth(booked["patient"]), json={"status": "completed"}
    )
    assert r.status_code == 403


def test_patient_still_sees_own_booking(client, booked):
    mine = client.get(f"{API}/bookings/me", headers=auth(booked["patient"])).json()
    assert [b["id"] for b in mine] == [booked["id"]]
