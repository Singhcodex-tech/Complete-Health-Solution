from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # App
    APP_NAME: str = "Jeevan API"
    ENVIRONMENT: str = "development"
    API_V1_PREFIX: str = "/api/v1"

    # Database — defaults to local SQLite file so the app runs with zero setup.
    # Override with a Postgres URL in production, e.g.:
    # postgresql+psycopg2://user:password@host:5432/dbname
    DATABASE_URL: str = "sqlite:///./healthcareplus.db"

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
    GEOCODER_USER_AGENT: str = "Jeevan/1.0 (contact: admin@jeevan.example)"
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
    PAYMENT_MOCK_SECRET: str = "jeevan-mock-gateway-secret"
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

    # SMS notifications (Twilio) — if left blank, SMS sending falls back to
    # logging the message to the console instead of failing, so the app
    # still runs fully without a Twilio account.
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_FROM_NUMBER: str = ""


settings = Settings()
