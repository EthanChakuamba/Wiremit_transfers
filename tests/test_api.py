"""API tests. Skipped unless DATABASE_URL points at a reachable Postgres."""

from decimal import Decimal

from sqlalchemy import text

from tests.conftest import run_sql_file, truncate


def test_health(client) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def _customer(client, name: str, email: str, country: str) -> int:
    response = client.post(
        "/customers",
        json={"full_name": name, "email": email, "country_code": country},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _recipient(client, customer_id: int, country: str, account: str) -> int:
    response = client.post(
        f"/customers/{customer_id}/recipients",
        json={
            "full_name": f"Recipient {account}",
            "bank_name": "Test Bank",
            "account_number": account,
            "country_code": country,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_create_transfer_uses_domestic_or_international_fee(client) -> None:
    customer_id = _customer(client, "Ada Okonkwo", "ada@example.com", "NG")
    home = _recipient(client, customer_id, "NG", "111")
    abroad = _recipient(client, customer_id, "GH", "222")

    domestic = client.post(
        "/transfers",
        json={
            "customer_id": customer_id,
            "recipient_id": home,
            "amount": "100.00",
        },
    )
    assert domestic.status_code == 201, domestic.text
    assert Decimal(domestic.json()["fee_amount"]) == Decimal("5.50")
    assert domestic.json()["status"] == "pending"
    assert domestic.json()["reference"].startswith("WIRE-")

    international = client.post(
        "/transfers",
        json={
            "customer_id": customer_id,
            "recipient_id": abroad,
            "amount": "100.00",
        },
    )
    assert international.status_code == 201, international.text
    assert Decimal(international.json()["fee_amount"]) == Decimal("16.50")


def test_rejects_recipient_owned_by_someone_else(client) -> None:
    first = _customer(client, "Ada Okonkwo", "ada@example.com", "NG")
    second = _customer(client, "Luis Ortega", "luis@example.com", "MX")
    recipient_id = _recipient(client, first, "GH", "111")

    response = client.post(
        "/transfers",
        json={"customer_id": second, "recipient_id": recipient_id, "amount": "25.00"},
    )
    assert response.status_code == 400


def test_duplicate_email_and_unknown_customer(client) -> None:
    _customer(client, "Mei Chen", "mei@example.com", "US")
    duplicate = client.post(
        "/customers",
        json={"full_name": "Other", "email": "mei@example.com", "country_code": "US"},
    )
    assert duplicate.status_code == 409

    missing = client.post(
        "/customers/999/recipients",
        json={
            "full_name": "Nobody",
            "bank_name": "Bank",
            "account_number": "1",
            "country_code": "US",
        },
    )
    assert missing.status_code == 404

    bad_amount = client.post(
        "/transfers",
        json={"customer_id": 1, "recipient_id": 1, "amount": "0.00"},
    )
    assert bad_amount.status_code == 422


def test_reporting_queries_on_sample_data(db_engine) -> None:
    truncate(db_engine)
    run_sql_file(db_engine, "db/sample_data.sql")

    from app.db import load_named_queries

    queries = load_named_queries()
    with db_engine.connect() as conn:
        customers = conn.execute(text(queries["customers"])).mappings().all()
        recipients = conn.execute(text(queries["recipients"])).mappings().all()
        fees = conn.execute(text(queries["fees"])).mappings().all()

    assert [
        (row["full_name"], row["transfer_count"], row["total_amount"], row["total_fees"])
        for row in customers
    ] == [
        ("Ada Okonkwo", 4, Decimal("1750.00"), Decimal("60.75")),
        ("Mei Chen", 3, Decimal("1580.25"), Decimal("22.90")),
        ("Luis Ortega", 3, Decimal("335.50"), Decimal("50.03")),
    ]
    assert [
        (row["recipient_name"], row["transfer_count"], row["total_received"])
        for row in recipients
    ] == [
        ("James Park", 3, Decimal("1580.25")),
        ("Kofi Mensah", 2, Decimal("1200.00")),
        ("Ada Savings", 2, Decimal("550.00")),
        ("Sofia Reyes", 3, Decimal("335.50")),
    ]
    assert [row["reference"] for row in fees] == [
        "WIRE-0006",
        "WIRE-0001",
        "WIRE-0005",
        "WIRE-0009",
        "WIRE-0003",
        "WIRE-0010",
        "WIRE-0002",
        "WIRE-0008",
    ]
    assert fees[0]["fee_ratio"] == Decimal("0.2136")
    assert all(row["reference"] not in {"WIRE-0004", "WIRE-0007"} for row in fees)


def test_report_endpoints_match_queries(client, db_engine) -> None:
    run_sql_file(db_engine, "db/sample_data.sql")
    customers = client.get("/reports/customers")
    recipients = client.get("/reports/recipients")
    fee_rows = client.get("/reports/fees")
    assert customers.status_code == 200
    assert recipients.status_code == 200
    assert fee_rows.status_code == 200
    assert customers.json()[0]["full_name"] == "Ada Okonkwo"
    assert Decimal(customers.json()[0]["total_fees"]) == Decimal("60.75")
    assert len(recipients.json()) == 4
    assert fee_rows.json()[0]["reference"] == "WIRE-0006"
    assert len(fee_rows.json()) == 8
