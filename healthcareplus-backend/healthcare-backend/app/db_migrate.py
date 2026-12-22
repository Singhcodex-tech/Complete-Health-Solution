"""Tiny additive migrations for tables that already exist.

`Base.metadata.create_all` creates missing TABLES but never adds columns to
existing ones. Anything added after the first release goes here, so upgrading
doesn't need a manual ALTER. Safe to run on every start.
"""
from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

from app.services.price_upload.categories import category_for

# (table, column, DDL type)
ADD_COLUMNS = [
    ("tests", "category", "VARCHAR(80)"),
    ("users", "phone_verified", "BOOLEAN NOT NULL DEFAULT FALSE"),
    ("users", "password_changed_at", "TIMESTAMP"),
    ("lab_companies", "address", "TEXT NOT NULL DEFAULT ''"),
    ("lab_companies", "contact_phone", "VARCHAR(20) NOT NULL DEFAULT ''"),
    ("orders", "rider_issue", "TEXT"),
    ("orders", "rider_issue_at", "TIMESTAMP"),
]

# New values for the existing Postgres enum type (SQLite stores plain text, nothing to do).
NEW_OTP_PURPOSES = ["ADMIN_LOGIN", "PASSWORD_RESET", "PHONE_VERIFY"]


def ensure_enum_values(engine: Engine) -> None:
    if engine.dialect.name != "postgresql":
        return
    if "otp_verifications" not in set(inspect(engine).get_table_names()):
        return
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        for value in NEW_OTP_PURPOSES:
            conn.execute(text(f"ALTER TYPE otppurpose ADD VALUE IF NOT EXISTS '{value}'"))


def ensure_payment_booking_support(engine: Engine) -> None:
    """The first payments release only knew lab orders (order_id NOT NULL, no
    booking_id). Rebuild/alter the table once so bookings can be paid too."""
    insp = inspect(engine)
    if "payments" not in set(insp.get_table_names()):
        return  # fresh database: create_all already builds the new shape
    cols = {c["name"]: c for c in insp.get_columns("payments")}
    if "booking_id" in cols:
        return

    from app.models.payment import Payment

    old_cols = list(cols)
    if engine.dialect.name == "postgresql":
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE payments ADD COLUMN booking_id VARCHAR(36) REFERENCES bookings(id) ON DELETE RESTRICT"))
            conn.execute(text("ALTER TABLE payments ALTER COLUMN order_id DROP NOT NULL"))
            conn.execute(text("ALTER TABLE payments ADD CONSTRAINT uq_payments_booking_id UNIQUE (booking_id)"))
            conn.execute(text("ALTER TABLE payments ADD CONSTRAINT ck_payments_one_target CHECK ((order_id IS NULL) <> (booking_id IS NULL))"))
        return

    # SQLite cannot drop a NOT NULL: copy the rows aside, rebuild the table, copy back.
    col_list = ", ".join(old_cols)
    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS payments_bak"))
        conn.execute(text("CREATE TABLE payments_bak AS SELECT * FROM payments"))
        conn.execute(text("DROP TABLE payments"))
        Payment.__table__.create(conn)
        conn.execute(text(f"INSERT INTO payments ({col_list}) SELECT {col_list} FROM payments_bak"))
        conn.execute(text("DROP TABLE payments_bak"))


def ensure_columns(engine: Engine) -> None:
    insp = inspect(engine)
    tables = set(insp.get_table_names())
    with engine.begin() as conn:
        for table, column, ddl in ADD_COLUMNS:
            if table not in tables:
                continue
            if column in {c["name"] for c in insp.get_columns(table)}:
                continue
            conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"))


def backfill_test_categories(engine: Engine) -> int:
    """Give every test without a category one from the keyword list (once)."""
    with engine.begin() as conn:
        rows = conn.execute(
            text("SELECT id, normalized_name FROM tests WHERE category IS NULL")
        ).all()
        for chunk_start in range(0, len(rows), 1000):
            conn.execute(
                text("UPDATE tests SET category = :c WHERE id = :i"),
                [
                    {"c": category_for(n), "i": i}
                    for i, n in rows[chunk_start : chunk_start + 1000]
                ],
            )
    return len(rows)


def ensure_supabase_lock_down(engine: Engine) -> None:
    """Supabase exposes every table in `public` through its auto-generated REST API.
    This backend is the only intended client, so switch on Row Level Security
    (no policies = deny) and strip anon/authenticated privileges. The backend
    connects as the `postgres` role, which bypasses RLS, so nothing changes for it.
    Idempotent; also covers tables added in future releases. No-op off Supabase."""
    if engine.dialect.name != "postgresql":
        return
    with engine.begin() as conn:
        has_roles = conn.execute(
            text("SELECT count(*) FROM pg_roles WHERE rolname IN ('anon', 'authenticated')")
        ).scalar()
        if not has_roles:
            return  # plain Postgres, not Supabase
        conn.execute(
            text(
                """
                DO $$
                DECLARE t record;
                BEGIN
                  FOR t IN SELECT tablename FROM pg_tables WHERE schemaname = 'public' LOOP
                    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', t.tablename);
                  END LOOP;
                  REVOKE ALL ON ALL TABLES IN SCHEMA public FROM anon, authenticated;
                  REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM anon, authenticated;
                END $$;
                """
            )
        )
