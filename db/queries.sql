-- Task 1 reporting queries (a), (b), and (c).
-- The API loads each "-- query:" block. Run the file on its own with psql too.

-- query: customers
-- (a) Transfer count, amount sent, and fees for every customer.
SELECT
    c.id,
    c.full_name,
    c.email,
    COUNT(t.id) AS transfer_count,
    COALESCE(SUM(t.amount), 0) AS total_amount,
    COALESCE(SUM(t.fee_amount), 0) AS total_fees
FROM customers AS c
LEFT JOIN transfers AS t ON t.customer_id = c.id
GROUP BY c.id, c.full_name, c.email
ORDER BY total_amount DESC, c.id;

-- query: recipients
-- (b) Recipients that have received at least one transfer.
SELECT
    r.id,
    r.full_name AS recipient_name,
    r.country_code,
    c.full_name AS customer_name,
    COUNT(t.id) AS transfer_count,
    SUM(t.amount) AS total_received
FROM recipients AS r
JOIN customers AS c ON c.id = r.customer_id
JOIN transfers AS t ON t.recipient_id = r.id
GROUP BY r.id, r.full_name, r.country_code, c.full_name
ORDER BY total_received DESC, r.id;

-- query: fees
-- (c) Completed transfers ranked by fee as a share of the amount sent.
SELECT
    t.id,
    t.reference,
    c.full_name AS customer_name,
    r.full_name AS recipient_name,
    t.amount,
    t.fee_amount,
    ROUND(t.fee_amount / t.amount, 4) AS fee_ratio
FROM transfers AS t
JOIN customers AS c ON c.id = t.customer_id
JOIN recipients AS r ON r.id = t.recipient_id
WHERE t.status = 'completed'
ORDER BY fee_ratio DESC, t.id;
