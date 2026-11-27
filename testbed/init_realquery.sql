-- Real query workload schema for Bullwhip testbed (no pg_sleep).
-- Populates rq_accounts (default 200,000 rows; adjustable via --n-rows in tb_realquery.py)
-- and rq_orders (400,000 rows) to exercise real PostgreSQL index scans, range aggregations,
-- joins, shared buffers, and row-lock contention.

CREATE TABLE IF NOT EXISTS rq_accounts (
    id integer PRIMARY KEY,
    branch_id integer NOT NULL,
    balance bigint NOT NULL,
    pad text NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_rq_accounts_branch ON rq_accounts (branch_id);

CREATE TABLE IF NOT EXISTS rq_orders (
    order_id integer PRIMARY KEY,
    account_id integer NOT NULL,
    amount integer NOT NULL,
    status smallint NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_rq_orders_account ON rq_orders (account_id);
