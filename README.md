# WIRE

Small wire-transfer service. Customers keep recipients, send USD wires, and the API prices the fee. Postgres holds the rows and the three reports.

## Repository layout

| Path | Purpose |
| --- | --- |
| `app/` | FastAPI application: `main.py`, `db.py`, `models.py`, `schemas.py`, `routes.py`, `fees.py` |
| `db/schema.sql` | Task 1 DDL: customers, recipients, transfers with constraints |
| `db/sample_data.sql` | Task 1 seed data: 3 customers, 4 recipients, 10 transfers |
| `db/queries.sql` | Task 1 reporting queries (a), (b) and (c) |
| `tests/` | pytest suites: `test_fees.py`, `test_api.py` |
| `Dockerfile` | Task 4 image for the API |
| `docker-compose.yml` | Task 4: API plus PostgreSQL, schema auto-loaded |
| `.env.example` | Task 4: documented environment variables |
| `.github/workflows/ci.yml` | Task 4: tests on every push |
| `.cursor/rules` | Cursor project rules |

Supporting files: `requirements.txt`, `pytest.ini`, `tests/conftest.py`.

## How to run

Docker is the path that loads the schema and seed data for you.

```bash
docker compose up --build
```

The API listens on http://localhost:8000 (`/health`, `/docs`). Postgres listens on `localhost:5432` (`wire` / `wire`, database `wire`). The first start of an empty volume runs `db/schema.sql` and `db/sample_data.sql`.

Run the reports from the host:

```bash
docker compose exec -T db psql -U wire -d wire -f - < db/queries.sql
```

On PowerShell:

```powershell
Get-Content db/queries.sql | docker compose exec -T db psql -U wire -d wire
```

Without Compose, copy `.env.example` to `.env`, point `DATABASE_URL` at your Postgres, apply `db/schema.sql` then `db/sample_data.sql`, and start the API:

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## How to test

Fee tests do not need a database:

```bash
pytest tests/test_fees.py
```

The API suite needs Postgres and `DATABASE_URL` (the value in `.env.example` matches Compose):

```bash
pytest
```

GitHub Actions starts Postgres and runs the same `pytest` command on every push.

## Assumptions

* Amounts and fees are USD. The API rejects any other currency. It calculates the fee; clients do not send one.
* Domestic means the customer `country_code` equals the recipient `country_code`. Domestic fee is **5.00 + 0.5%** of the amount. International fee is **15.00 + 1.5%**. The percentage is rounded half up to cents.
* A recipient belongs to one customer. The same account number can exist for a different customer. A transfer's `(recipient_id, customer_id)` must match that pair.
* New transfers are stored as `pending`. Status values are `pending`, `completed`, `failed`, and `cancelled`. The sample data uses those statuses so report (c) has something to filter.
* Report **(a)** lists every customer with transfer count, total amount, and total fees, highest amount first.
* Report **(b)** lists recipients that have at least one transfer, with count and total received, highest total first.
* Report **(c)** lists completed transfers ranked by `fee_amount / amount` (four decimal places). Pending and failed wires are left out.
* `.cursor/rules/wire.mdc` records the conventions for this repo: fee math stays in `app/fees.py`, schema changes stay in `db/schema.sql` and `app/models.py` together, and the three reports stay in `db/queries.sql`.

## Focus

Keep the fee rule in one function, keep the ownership rule in the database (a transfer cannot name another customer's recipient), and keep reports (a), (b), and (c) as SQL that both `psql` and the API run.

## Next steps

* Move a transfer through `pending` → `completed` / `failed` / `cancelled` with allowed transitions only.
* Add an idempotency key on `POST /transfers` so a retry does not create a second wire.
* Replace the USD-only check with a rate table when more currencies are in scope.
* Add authentication and per-customer access checks.
* Track schema changes with a migration tool once the DDL stops being a single file.
