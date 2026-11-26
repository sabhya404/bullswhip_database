-- Initial database setup for Bullwhip testbed
CREATE TABLE IF NOT EXISTS items (
    id integer PRIMARY KEY,
    payload text NOT NULL
);

INSERT INTO items (id, payload)
SELECT g, md5(g::text)
FROM generate_series(0, 999) AS g
ON CONFLICT (id) DO NOTHING;
