"""Postgres fixtures for the API suite. Fee tests do not use these."""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

ROOT = Path(__file__).resolve().parents[1]


def _statements(script: str) -> list[str]:
    lines = [
        line
        for line in script.splitlines()
        if not line.strip().startswith("--")
    ]
    return [chunk.strip() for chunk in "\n".join(lines).split(";") if chunk.strip()]


def run_sql_file(engine: Engine, relative_path: str) -> None:
    import psycopg

    script = (ROOT / relative_path).read_text(encoding="utf-8")
    raw_url = os.environ["DATABASE_URL"].replace("postgresql+psycopg://", "postgresql://", 1)
    with psycopg.connect(raw_url, autocommit=True) as conn:
        for statement in _statements(script):
            conn.execute(statement)


def truncate(engine: Engine) -> None:
    with engine.begin() as conn:
        conn.execute(
            text("TRUNCATE TABLE transfers, recipients, customers RESTART IDENTITY CASCADE")
        )


@pytest.fixture(scope="session")
def db_engine() -> Iterator[Engine]:
    url = os.environ.get("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL is not set")
    engine = create_engine(url, pool_pre_ping=True)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        pytest.skip(f"Postgres is not reachable: {exc}")

    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS transfers, recipients, customers CASCADE"))
    run_sql_file(engine, "db/schema.sql")
    yield engine
    engine.dispose()


@pytest.fixture
def client(db_engine: Engine):
    from fastapi.testclient import TestClient

    from app.db import get_db, get_sessionmaker
    from app.main import app

    truncate(db_engine)

    def override_db():
        db = get_sessionmaker()()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
