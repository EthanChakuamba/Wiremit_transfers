-- Task 1 DDL: customers, recipients, and transfers.

CREATE TABLE customers (
    id SERIAL PRIMARY KEY,
    full_name TEXT NOT NULL CHECK (length(btrim(full_name)) > 0),
    email TEXT NOT NULL UNIQUE CHECK (email ~ '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]+$'),
    country_code TEXT NOT NULL CHECK (country_code ~ '^[A-Z]{2}$'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE recipients (
    id SERIAL PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers (id),
    full_name TEXT NOT NULL CHECK (length(btrim(full_name)) > 0),
    bank_name TEXT NOT NULL CHECK (length(btrim(bank_name)) > 0),
    account_number TEXT NOT NULL CHECK (length(btrim(account_number)) > 0),
    country_code TEXT NOT NULL CHECK (country_code ~ '^[A-Z]{2}$'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_recipients_customer_account UNIQUE (customer_id, account_number),
    -- Lets a transfer reference (recipient, customer) together, so a transfer
    -- cannot point at another customer's recipient.
    CONSTRAINT uq_recipients_id_customer UNIQUE (id, customer_id)
);

CREATE INDEX ix_recipients_customer_id ON recipients (customer_id);

CREATE TABLE transfers (
    id SERIAL PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers (id),
    recipient_id INTEGER NOT NULL,
    amount NUMERIC(14, 2) NOT NULL CHECK (amount > 0),
    currency TEXT NOT NULL DEFAULT 'USD' CHECK (currency ~ '^[A-Z]{3}$'),
    fee_amount NUMERIC(14, 2) NOT NULL CHECK (fee_amount >= 0),
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'completed', 'failed', 'cancelled')),
    reference TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_transfers_recipient_customer
        FOREIGN KEY (recipient_id, customer_id)
        REFERENCES recipients (id, customer_id)
);

CREATE INDEX ix_transfers_customer_id ON transfers (customer_id);
CREATE INDEX ix_transfers_recipient_id ON transfers (recipient_id);
