import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.database import Base, SessionLocal, engine
from app.routes import (
    auth,
    bookings,
    doctors,
    geo,
    labs,
    orders,
    patients,
    payments,
    price_search,
    price_upload,
    users,
)
from app.db_migrate import (
    backfill_test_categories,
    ensure_columns,
    ensure_enum_values,
    ensure_payment_booking_support,
    ensure_supabase_lock_down,
)
from app.seed import seed_lab_companies
from app.services.price_upload.jobs import mark_interrupted_jobs

# Import models so their tables are registered on Base.metadata before create_all.
import app.models  # noqa: F401

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

app = FastAPI(
    title=settings.APP_NAME,
    description="REST API powering the Genki Services platform — auth, patients, "
    "doctors and bookings, with more modules added incrementally.",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    # Creates tables if they don't exist yet. Fine to start with on Supabase; move to
    # Alembic migrations once the schema changes often.
    Base.metadata.create_all(bind=engine)
    if settings.ENVIRONMENT == "production" and settings.PAYMENT_PROVIDER == "mock":
        logging.getLogger("genki.payments").warning(
            "PAYMENT_PROVIDER=mock in production: online payments are simulated, no real money is collected."
        )
    ensure_columns(engine)
    ensure_enum_values(engine)
    ensure_payment_booking_support(engine)
    backfill_test_categories(engine)
    if settings.SUPABASE_LOCK_PUBLIC_API:
        ensure_supabase_lock_down(engine)
    mark_interrupted_jobs()

    db = SessionLocal()
    try:
        seed_lab_companies(db)
    finally:
        db.close()


@app.get("/", tags=["Health"])
def root() -> dict[str, str]:
    return {"status": "ok", "service": settings.APP_NAME}


@app.get("/health", tags=["Health"])
def health() -> dict[str, str]:
    return {"status": "healthy"}


app.include_router(auth.router, prefix=settings.API_V1_PREFIX)
app.include_router(users.router, prefix=settings.API_V1_PREFIX)
app.include_router(patients.router, prefix=settings.API_V1_PREFIX)
app.include_router(doctors.router, prefix=settings.API_V1_PREFIX)
app.include_router(bookings.router, prefix=settings.API_V1_PREFIX)
app.include_router(labs.router, prefix=settings.API_V1_PREFIX)
app.include_router(orders.router, prefix=settings.API_V1_PREFIX)
app.include_router(payments.router, prefix=settings.API_V1_PREFIX)
app.include_router(price_upload.router, prefix=settings.API_V1_PREFIX)
app.include_router(price_search.router, prefix=settings.API_V1_PREFIX)
app.include_router(geo.router, prefix=settings.API_V1_PREFIX)
