# Jeevan API — Backend Skeleton (Step 1)

FastAPI backend for the Jeevan platform. This is the **first module**
of the full build: auth, users, patients, doctors, and a universal booking
system. Ambulance, medicine delivery, lab tests, nursing, home care and
insurance modules will be added on top of this in later steps.

## Tech Stack

- **FastAPI** + **Uvicorn**
- **SQLAlchemy 2.0** (ORM) — SQLite for local dev, PostgreSQL for production
- **JWT auth** (python-jose) + **bcrypt** password hashing (passlib)
- **Pydantic v2** for request/response validation
- **Docker** + **docker-compose** (API + Postgres)

## Local Setup (SQLite, zero config)

```bash
python3 -m venv venv
# Windows:  venv\Scripts\activate
# Mac/Linux: source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env   # defaults already work out of the box

uvicorn app.main:app --reload
```

API docs (Swagger UI): **http://localhost:8000/docs**
Alternative docs (ReDoc): **http://localhost:8000/redoc**

A local `healthcareplus.db` SQLite file is created automatically on first
run — no database setup needed for development.

## Docker (API + PostgreSQL)

```bash
docker-compose up --build
```

This runs Postgres in one container and the API in another, wired together
automatically. The API will be at **http://localhost:8000**.

## Authentication Flow

1. `POST /api/v1/auth/register` — creates a `User` + matching `Patient` or
   `Doctor` profile row, returns a JWT.
2. `POST /api/v1/auth/login` — returns a JWT for existing users.
3. Send the JWT as `Authorization: Bearer <token>` on subsequent requests.
4. `GET /api/v1/auth/me` — returns the current user from the token.

Roles: `admin`, `doctor`, `patient`, `nurse`. Endpoints use
`require_roles(...)` to restrict access — e.g. only patients can create
bookings, only admin/doctor/nurse can view all bookings.

## Endpoints (Step 1)

| Method | Path | Access | Description |
|---|---|---|---|
| POST | `/api/v1/auth/register` | Public | Register + auto-create profile |
| POST | `/api/v1/auth/login` | Public | Login, get JWT |
| GET | `/api/v1/auth/me` | Authenticated | Current user |
| GET | `/api/v1/users/` | Admin | List all users |
| GET | `/api/v1/patients/me` | Patient | Own patient profile |
| PUT | `/api/v1/patients/me` | Patient | Update own profile |
| GET | `/api/v1/patients/` | Admin | List all patients |
| GET | `/api/v1/doctors/` | Public | List/search doctors |
| GET | `/api/v1/doctors/me` | Doctor | Own doctor profile |
| PUT | `/api/v1/doctors/me` | Doctor | Update own profile |
| POST | `/api/v1/bookings/` | Patient | Create a booking |
| GET | `/api/v1/bookings/me` | Patient | Own bookings |
| GET | `/api/v1/bookings/` | Admin/Doctor/Nurse | All bookings |
| PATCH | `/api/v1/bookings/{id}/status` | Admin/Doctor/Nurse | Update booking status |

## Project Structure

```
app/
  main.py              FastAPI app, CORS, router registration, startup
  database.py          SQLAlchemy engine/session, Base class
  core/
    config.py          Settings (env-driven)
    security.py         Password hashing + JWT create/verify
  models/               SQLAlchemy ORM models (User, Patient, Doctor, Booking)
  schemas/              Pydantic request/response schemas
  routes/               API route modules (auth, users, patients, doctors, bookings)
  auth/
    dependencies.py     get_current_user, require_roles(...) guards
```

## What's Next

- **Step 2** — Next.js frontend skeleton wired to this API, including a real
  login page hitting `/api/v1/auth/login`.
- **Step 3** — Booking system UI + doctor consultation module connected end-to-end.
- **Step 4** — Remaining service modules (ambulance, medicine delivery, lab
  tests, nursing, home care, insurance), each as its own router + models.
- **Step 5** — Admin / Doctor / Patient dashboards.
- **Step 6** — SEO, dark mode, animations, deployment polish.

## Switching to PostgreSQL

Set `DATABASE_URL` in `.env`:

```
DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/healthcareplus
```

No code changes needed — SQLAlchemy handles both dialects transparently.
For production, replace the `create_all()` startup call with proper Alembic
migrations before your schema stabilizes.

## Account security

- **Rate limits:** login 10/min per IP, register 5/10 min, forgot/reset password, phone OTP and order OTP are all capped. A wrong password 5 times locks that email for 15 minutes (`LOGIN_MAX_FAILURES`, `LOGIN_LOCK_MINUTES`). Counters are in memory per process; use Redis if you run several workers. Behind Render/nginx start uvicorn with `--proxy-headers --forwarded-allow-ips=*` (the Dockerfile does) or every visitor shares one bucket.
- **Admin 2FA:** admin login sends an SMS code after the password (`ADMIN_2FA_REQUIRED=true`). Needs Twilio. If SMS is down, set it to `false`, log in, set it back.
- **Password reset:** `POST /auth/forgot-password` then `POST /auth/reset-password`. Code goes to the phone on the account. A reset logs out every older session.
- **Phone verification:** `POST /auth/phone/send-otp`, `POST /auth/phone/verify`. Set `REQUIRE_PHONE_VERIFIED_FOR_BOOKING=true` to block bookings/orders until verified.
- **Passwords:** 8+ characters with a letter and a number (new passwords only).

## Payments

- Every lab order, and every service booking that has a fixed starting price (see `app/services/service_pricing.py`), gets one `payments` row (created in the same transaction as the order) plus an append-only `payment_events` history. Amounts are stored in paise.
- **COD:** payment stays `pending` until the assigned rider (or an admin) marks the cash as collected.
- **Online:** `start` -> gateway checkout -> `verify` (signature checked on the server). Failed or closed checkouts become `failed` and can be retried or switched to COD.
- **Gateway:** `PAYMENT_PROVIDER=mock` is a built-in test gateway (no real money). To launch with Razorpay, add `app/services/payments/razorpay.py` implementing `PaymentProvider` (see `base.py`), register it in `get_provider()`, and open Razorpay's checkout in `PaymentCheckout.tsx`.
- **Admin:** `GET /payments/admin/list`, `/summary`, `/export.csv`, `/{id}`; `POST /payments/{id}/refund`. Frontend page: `/admin/payments`.
- Tables are created automatically on startup. Orders placed before this feature have no payment record.
- **Booking amounts** are the website's starting prices, chosen by the server. Quote-only and free services take no payment. An admin can set the final amount of an unpaid payment (`POST /payments/{id}/adjust-amount`).
- Databases created by the first payments release are upgraded automatically on startup.
