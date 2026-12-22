from urllib.parse import quote, unquote

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _encode_password(url: str) -> str:
    """Make a pasted URL safe even if the password has raw special characters
    (@ # / : ?). The LAST '@' is treated as the one before the host."""
    scheme, sep, rest = url.partition("://")
    at = rest.rfind("@")
    if not sep or at == -1:
        return url
    userinfo, hostpart = rest[:at], rest[at + 1:]
    user, colon, pw = userinfo.partition(":")
    if not colon:
        return url
    if pw.startswith("[") and pw.endswith("]"):
        raise ValueError(
            "DATABASE_URL password is wrapped in [ ] square brackets. "
            "Remove the brackets: they are only a placeholder marker in Supabase's template."
        )
    return f"{scheme}://{user}:{quote(unquote(pw), safe='')}@{hostpart}"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # App
    APP_NAME: str = "Genki Services API"
    ENVIRONMENT: str = "development"
    API_V1_PREFIX: str = "/api/v1"

    # Database — Supabase (Postgres). Paste the "Session pooler" connection string
    # from Supabase -> Connect. "postgresql://" is rewritten to the psycopg v3
    # driver automatically. For quick local-only tests you can still use
    # sqlite:///./healthcareplus.db (the automated tests do).
    DATABASE_URL: str = "sqlite:///./healthcareplus.db"
    DB_POOL_SIZE: int = 5  # Supabase pooler has a client cap; keep this modest
    DB_MAX_OVERFLOW: int = 5
    DB_POOL_RECYCLE_SECONDS: int = 300  # poolers drop idle connections
    # Postgres only: on every start, turn on Row Level Security for all tables and
    # remove anon/authenticated access, so Supabase's public API cannot read them.
    # The backend is unaffected (it connects as the postgres role, which bypasses RLS).
    SUPABASE_LOCK_PUBLIC_API: bool = True

    @field_validator("DATABASE_URL")
    @classmethod
    def _normalize_database_url(cls, v: str) -> str:
        v = v.strip()
        if "[YOUR-DATABASE-PASSWORD]" in v or "[YOUR-PASSWORD]" in v:
            raise ValueError(
                "DATABASE_URL still contains the [YOUR-DATABASE-PASSWORD] placeholder. "
                "Replace it with your real Supabase database password "
                "(URL-encode special characters, e.g. @ -> %40)."
            )
        for prefix in ("postgresql://", "postgres://"):
            if v.startswith(prefix):
                v = "postgresql+psycopg://" + v[len(prefix):]
                break
        if v.startswith("postgresql+psycopg"):
            v = _encode_password(v)
        if v.startswith("postgresql+psycopg2://"):
            v = "postgresql+psycopg://" + v[len("postgresql+psycopg2://"):]
        return v

    # Auth
    JWT_SECRET_KEY: str = "change-this-secret-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # CORS — frontend origins allowed to call this API
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
        "http://localhost:3002",
        "http://127.0.0.1:3002",
    ]

    # Bulk price upload limits
    PRICE_UPLOAD_MAX_MB: int = 10
    # Reverse geocoding (GPS -> pin code). Nominatim policy wants a real contact in the UA.
    GEOCODER_URL: str = "https://nominatim.openstreetmap.org/reverse"
    GEOCODER_USER_AGENT: str = "GenkiServices/1.0 (contact: admin@genkiservices.example)"
    PRICE_UPLOAD_MAX_ERRORS_RETURNED: int = 5000
    PRICE_UPLOAD_DIR: str = "./data/price_uploads"  # temp files + undo logs
    PRICE_UPLOAD_KEEP_HOURS: int = 24  # unconfirmed preview files are deleted after this
    PRICE_JUMP_WARN_PCT: float = 50.0  # flag price changes bigger than this in the preview
    GEOCODER_PROVIDER: str = "nominatim"  # "nominatim" (free) or "google" (more accurate in India)
    GOOGLE_MAPS_API_KEY: str = ""
    NEARBY_RADIUS_KM: float = 25.0  # "near me" radius once pin-code coordinates are known
    RATE_LIMIT_ENABLED: bool = True

    # Payments. "mock" = built-in test gateway (no real money moves). To go live,
    # add a Razorpay provider in app/services/payments/ and set PAYMENT_PROVIDER=razorpay.
    PAYMENT_PROVIDER: str = "mock"
    PAYMENT_MOCK_SECRET: str = "genki-mock-gateway-secret"
    PAYMENT_CURRENCY: str = "INR"

    # Login protection
    LOGIN_MAX_FAILURES: int = 5  # wrong passwords per email before a temporary lock
    LOGIN_LOCK_MINUTES: int = 15
    # Admins must confirm an SMS code after the password (same flow riders use).
    # Needs Twilio configured; set to false only as a break-glass if SMS is down.
    ADMIN_2FA_REQUIRED: bool = True
    # When true, patients must verify their phone (OTP) before creating a booking/order.
    REQUIRE_PHONE_VERIFIED_FOR_BOOKING: bool = False

    # File uploads (Cloudinary-compatible — plug real keys in later)
    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""

    # Payments (Stripe architecture — plug real keys in later)
    STRIPE_SECRET_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""

    # Email (Brevo) — used to deliver OTP codes. On Render's free plan outbound SMTP
    # ports are blocked, so the HTTPS API (BREVO_API_KEY) is the one to use there.
    OTP_CHANNEL: str = "email"  # "email" | "sms" | "both"
    BREVO_API_KEY: str = ""  # Brevo -> SMTP & API -> API Keys (starts with xkeysib-)
    MAIL_FROM_EMAIL: str = ""  # must be a verified sender in Brevo
    MAIL_FROM_NAME: str = "Genki Services"
    # Optional SMTP fallback (local PC or a paid Render plan only):
    BREVO_SMTP_HOST: str = "smtp-relay.brevo.com"
    BREVO_SMTP_PORT: int = 587
    BREVO_SMTP_LOGIN: str = ""
    BREVO_SMTP_PASSWORD: str = ""

    # SMS notifications (Twilio) — if left blank, SMS sending falls back to
    # logging the message to the console instead of failing, so the app
    # still runs fully without a Twilio account.
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_FROM_NUMBER: str = ""


settings = Settings()
