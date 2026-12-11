"""One-time copy of the local SQLite database into Supabase (Postgres).

Usage (from the backend folder, venv active, DATABASE_URL in .env = Supabase):

    python -m scripts.migrate_sqlite_to_supabase                 # copies ./healthcareplus.db
    python -m scripts.migrate_sqlite_to_supabase --sqlite path/to/other.db
    python -m scripts.migrate_sqlite_to_supabase --wipe          # empty target tables first

Safe by default: it refuses to run if any target table already has rows
(use --wipe to override). Runs in a single transaction: all or nothing.
"""
from __future__ import annotations

import argparse
import re
import sys
import uuid
from pathlib import Path

from sqlalchemy import create_engine, func, inspect, select, text

import app.models  # noqa: F401  (registers every table on Base.metadata)
from app.database import Base, engine as target_engine

CHUNK = 1000


def _stub_parents(src, src_tables: set[str], rows_by_table: dict[str, list[dict]]) -> None:
    """SQLite never enforced foreign keys, so old orders can point at lab companies /
    lab tests that were deleted later. Postgres will not accept that. Recreate the
    missing parents from the snapshot columns the orders already carry (names, prices),
    so order history is kept intact."""
    companies = rows_by_table.get("lab_companies", [])
    tests = rows_by_table.get("lab_tests", [])
    company_ids = {r["id"] for r in companies}
    test_ids = {r["id"] for r in tests}
    slugs = {r["slug"] for r in companies}

    snaps = []  # (company_id, company_name)
    for tbl in ("order_items", "order_lab_dropoffs"):
        if tbl in src_tables:
            snaps += src.execute(text(f"SELECT DISTINCT lab_company_id, lab_company_name FROM {tbl}")).all()
    for cid, cname in snaps:
        if cid and cid not in company_ids:
            base = re.sub(r"[^a-z0-9]+", "-", (cname or "lab").lower()).strip("-") or "lab"
            slug, n = base, 2
            while slug in slugs:
                slug, n = f"{base}-{n}", n + 1
            slugs.add(slug)
            company_ids.add(cid)
            companies.append({"id": cid, "slug": slug, "name": cname or "Removed lab",
                              "tagline": "", "established": "", "labs_count": ""})
            print(f"  ! recreated missing lab company: {cname}")

    if "order_items" in src_tables:
        for tid, cid, tname, price in src.execute(
            text("SELECT lab_test_id, lab_company_id, test_name, price FROM order_items")
        ).all():
            if tid and tid not in test_ids:
                test_ids.add(tid)
                tests.append({"id": tid, "company_id": cid, "name": tname, "category": "General",
                              "price": price, "turnaround": "24 hrs"})
                print(f"  ! recreated missing lab test: {tname}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sqlite", default="healthcareplus.db", help="path to the SQLite file")
    ap.add_argument("--wipe", action="store_true", help="delete existing rows in Supabase first")
    args = ap.parse_args()

    if target_engine.dialect.name != "postgresql":
        print("DATABASE_URL must point to Supabase/Postgres, not SQLite. Check your .env.")
        return 1
    src_path = Path(args.sqlite)
    if not src_path.exists():
        print(f"SQLite file not found: {src_path}")
        return 1

    source = create_engine(f"sqlite:///{src_path.as_posix()}")
    src_tables = set(inspect(source).get_table_names())

    # Make sure the empty schema exists in Supabase.
    Base.metadata.create_all(target_engine)

    tables = [t for t in Base.metadata.sorted_tables if t.name in src_tables]  # parents first

    with target_engine.begin() as tgt, source.connect() as src:
        if args.wipe:
            for t in reversed(tables):
                tgt.execute(t.delete())
        else:
            busy = [t.name for t in tables if tgt.execute(select(func.count()).select_from(t)).scalar()]
            if busy:
                print(f"Target already has data in: {', '.join(busy)}\nRe-run with --wipe to replace it.")
                return 1

        # Read everything first so parent rows can be repaired before inserting children.
        data: dict[str, list[dict]] = {}
        for t in tables:
            # Only copy columns that exist on both sides (older SQLite files may lack new ones).
            src_cols = {c["name"] for c in inspect(source).get_columns(t.name)}
            cols = [c for c in t.columns if c.name in src_cols]
            data[t.name] = [dict(r) for r in src.execute(select(*cols)).mappings().all()]
        _stub_parents(src, src_tables, data)

        total = 0
        for t in tables:
            rows = data[t.name]
            for i in range(0, len(rows), CHUNK):
                tgt.execute(t.insert(), rows[i : i + CHUNK])
            total += len(rows)
            print(f"  {t.name:<22} {len(rows):>7} rows")

        # Keep any serial/identity counters in step with the copied ids.
        for t in tables:
            for c in t.primary_key.columns:
                if c.type.python_type is int:
                    tgt.execute(
                        text(
                            "SELECT setval(pg_get_serial_sequence(:tbl, :col), "
                            f"COALESCE((SELECT MAX({c.name}) FROM {t.name}), 1))"
                        ),
                        {"tbl": t.name, "col": c.name},
                    )

    print(f"Done. Copied {total} rows into Supabase.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
