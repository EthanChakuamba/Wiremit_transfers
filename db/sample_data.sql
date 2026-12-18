-- Task 1 seed: 3 customers, 4 recipients, 10 transfers.
-- Fees follow app/fees.py: domestic 5.00 + 0.5%, international 15.00 + 1.5%,
-- percentage portion rounded half up to cents. All amounts are USD.

INSERT INTO customers (id, full_name, email, country_code, created_at) VALUES
    (1, 'Ada Okonkwo', 'ada@example.com', 'NG', '2026-01-05 10:00:00+00'),
    (2, 'Luis Ortega', 'luis@example.com', 'MX', '2026-01-06 11:00:00+00'),
    (3, 'Mei Chen', 'mei@example.com', 'US', '2026-01-07 12:00:00+00');

SELECT setval(pg_get_serial_sequence('customers', 'id'), (SELECT MAX(id) FROM customers));

INSERT INTO recipients (id, customer_id, full_name, bank_name, account_number, country_code, created_at) VALUES
    (1, 1, 'Kofi Mensah', 'GTBank', '0011223344', 'GH', '2026-01-08 09:00:00+00'),
    (2, 1, 'Ada Savings', 'Access Bank', '0099887766', 'NG', '2026-01-08 09:30:00+00'),
    (3, 2, 'Sofia Reyes', 'BBVA', '4455667788', 'ES', '2026-01-09 09:00:00+00'),
    (4, 3, 'James Park', 'Chase', '7788990011', 'US', '2026-01-10 09:00:00+00');

SELECT setval(pg_get_serial_sequence('recipients', 'id'), (SELECT MAX(id) FROM recipients));

INSERT INTO transfers (
    id, customer_id, recipient_id, amount, currency, fee_amount, status, reference, created_at
) VALUES
    (1,  1, 1, 200.00,  'USD', 18.00, 'completed', 'WIRE-0001', '2026-02-01 10:00:00+00'),
    (2,  1, 2, 500.00,  'USD',  7.50, 'completed', 'WIRE-0002', '2026-02-02 10:00:00+00'),
    (3,  1, 1, 1000.00, 'USD', 30.00, 'completed', 'WIRE-0003', '2026-02-03 10:00:00+00'),
    (4,  1, 2, 50.00,   'USD',  5.25, 'pending',   'WIRE-0004', '2026-02-04 10:00:00+00'),
    (5,  2, 3, 250.00,  'USD', 18.75, 'completed', 'WIRE-0005', '2026-02-05 10:00:00+00'),
    (6,  2, 3, 75.50,   'USD', 16.13, 'completed', 'WIRE-0006', '2026-02-06 10:00:00+00'),
    (7,  2, 3, 10.00,   'USD', 15.15, 'failed',    'WIRE-0007', '2026-02-07 10:00:00+00'),
    (8,  3, 4, 1200.00, 'USD', 11.00, 'completed', 'WIRE-0008', '2026-02-08 10:00:00+00'),
    (9,  3, 4, 80.00,   'USD',  5.40, 'completed', 'WIRE-0009', '2026-02-09 10:00:00+00'),
    (10, 3, 4, 300.25,  'USD',  6.50, 'completed', 'WIRE-0010', '2026-02-10 10:00:00+00');

SELECT setval(pg_get_serial_sequence('transfers', 'id'), (SELECT MAX(id) FROM transfers));
