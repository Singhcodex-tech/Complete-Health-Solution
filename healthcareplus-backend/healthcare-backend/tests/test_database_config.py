import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_supabase_url_is_rewritten_to_psycopg3():
    s = Settings(DATABASE_URL="postgresql://postgres.abc:pw@aws-1-ap-northeast-1.pooler.supabase.com:5432/postgres")
    assert s.DATABASE_URL.startswith("postgresql+psycopg://postgres.abc:pw@")


def test_postgres_scheme_and_psycopg2_are_normalised():
    assert Settings(DATABASE_URL="postgres://u:p@h:5432/d").DATABASE_URL.startswith("postgresql+psycopg://")
    assert Settings(DATABASE_URL="postgresql+psycopg2://u:p@h/d").DATABASE_URL.startswith("postgresql+psycopg://")


def test_placeholder_password_is_rejected():
    with pytest.raises(ValidationError):
        Settings(DATABASE_URL="postgresql://u:[YOUR-DATABASE-PASSWORD]@h:5432/postgres")


def test_sqlite_url_untouched():
    assert Settings(DATABASE_URL="sqlite:///./x.db").DATABASE_URL == "sqlite:///./x.db"


def test_raw_special_chars_in_password_are_encoded():
    s = Settings(DATABASE_URL="postgresql://postgres.abc:1212Cupabase@@aws-1.pooler.supabase.com:5432/postgres")
    assert "1212Cupabase%40@aws-1.pooler.supabase.com" in s.DATABASE_URL
    from sqlalchemy.engine import make_url
    assert make_url(s.DATABASE_URL).password == "1212Cupabase@"


def test_already_encoded_password_not_double_encoded():
    s = Settings(DATABASE_URL="postgresql://u:1212Cupabase%40@h.supabase.com:5432/postgres")
    from sqlalchemy.engine import make_url
    assert make_url(s.DATABASE_URL).password == "1212Cupabase@"


def test_square_brackets_around_password_rejected():
    with pytest.raises(ValidationError):
        Settings(DATABASE_URL="postgresql://u:[1212Cupabase@]@h.supabase.com:5432/postgres")
