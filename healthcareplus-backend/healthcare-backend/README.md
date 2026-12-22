# Genki Services API — Backend Skeleton (Step 1)

FastAPI backend for the Genki Services platform. This is the **first module**
of the full build: auth, users, patients, doctors, and a universal booking
system. Ambulance, medicine delivery, lab tests, nursing, home care and
insurance modules will be added on top of this in later steps.

## Tech Stack

- **FastAPI** + **Uvicorn**
- **SQLAlchemy 2.0** (ORM) — Supabase (PostgreSQL)
- **JWT auth** (python-jose) + **bcrypt** password hashing (passlib)
- **Pydantic v2** for request/response validation
- **Docker** + **docker-compose** (API)

## Database: Supabase (Postgres)

The API stores everything in Supabase. FastAPI + SQLAlchemy connect straight to
Supabase's Postgres; auth stays the app's own JWT login.

1. Supabase dashboard -> **Connect** -> copy the **Session pooler** string (port 5432).
2. `cp .env.example .env` and set `DATABASE_URL` with your real password
   (URL-encode special characters: `@` -> `%40`, `#` -> `%23`, `/` -> `%2F`).
3. Install and run:

```bash
python3 -m venv venv
# Windows:  venv\Scripts\activate     Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

On first start the tables are created in Supabase, lab partners are seeded, and
Row Level Security is switched on so the public Supabase API can't read your data.

### Copy existing local data (once)

```bash
python -m scripts.migrate_sqlite_to_supabase            # reads ./healthcareplus.db
```

Refuses to run if Supabase already has data; add `--wipe` to replace it.

### Notes
- Use the **Session pooler** (5432) for this server. The Transaction pooler (6543) also works; it is detected automatically.
- Never expose the database password or `service_role` key to any frontend.
- Automated tests use an in-memory SQLite database, so `pytest` needs no Supabase.

## Docker

```bash
docker-compose up --build   # API only; database is Supabase, config from .env
```

## Email OTP (Brevo)

Login (admin/rider), password-reset, account-verification and pickup/drop-off codes are
emailed to the address on the account.

1. Brevo -> **SMTP & API -> API keys** -> generate a key (starts with `xkeysib-`).
2. Brevo -> **Senders, domains & dedicated IPs -> Senders** -> add and verify the address you send from.
3. Set `BREVO_API_KEY`, `MAIL_FROM_EMAIL`, `MAIL_FROM_NAME` in `.env` **and in Render -> Environment**.

Render's free plan blocks SMTP ports (25/465/587), so the app uses Brevo's HTTPS API.
In production the code is never written to the logs. In development, with no key set,
it is printed to the terminal. Free plan: 300 emails/day.

## Rider app

- **Navigate** buttons open Google Maps directions to the patient and to each lab (no API key needed).
- **Call** buttons for the patient and the lab. The patient's name and phone are shown only to the rider assigned to that order.
- **Lab drop-off address and phone:** admin -> Labs -> open a lab -> "Rider drop-off details".
- **Report a problem:** before pickup, the order returns to the admin queue and the admin is emailed;
  after pickup, the order stays with the rider and the admin is alerted. Admin sees the reason on the order row.
- The rider list refreshes itself every 30 seconds.
- Rider assignment, order confirmation and payment receipts are sent by email (SMS too if `OTP_CHANNEL=both`).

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
