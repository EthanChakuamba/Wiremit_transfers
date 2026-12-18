"""Database engine, sessions, and the named SQL reports."""

import os
import re
from collections.abc import Generator
from functools import lru_cache
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

QUERIES_PATH = Path(__file__).resolve().parents[1] / "db" / "queries.sql"
_QUERY_SPLIT = re.compile(r"^-- query: (\w+)\s*$", re.MULTILINE)


def database_url() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set")
    return url


@lru_cache
def get_engine():
    return create_engine(database_url(), pool_pre_ping=True)


@lru_cache
def get_sessionmaker() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = get_sessionmaker()()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@lru_cache
def load_named_queries(path: str | None = None) -> dict[str, str]:
    """Split db/queries.sql into the (a)/(b)/(c) statements keyed by name."""
    script = Path(path or QUERIES_PATH).read_text(encoding="utf-8")
    parts = _QUERY_SPLIT.split(script)
    queries: dict[str, str] = {}
    iterator = iter(parts[1:])
    for name, body in zip(iterator, iterator, strict=True):
        statement = body.strip()
        if statement.endswith(";"):
            statement = statement[:-1].strip()
        queries[name] = statement
    return queries
