-- Real benchmark schemas (IMDb + TPC-C) hosted in database `tb` so existing PgBouncer
-- transaction pooling (port 6433) and admin controls work without root reconfiguration.

CREATE SCHEMA IF NOT EXISTS imdb;

CREATE TABLE IF NOT EXISTS imdb.title_basics (
    tconst text PRIMARY KEY,
    title_type text NOT NULL,
    primary_title text NOT NULL,
    start_year integer,
    runtime_minutes integer,
    genres text
);

CREATE TABLE IF NOT EXISTS imdb.title_ratings (
    tconst text PRIMARY KEY,
    average_rating real NOT NULL,
    num_votes integer NOT NULL
);

CREATE TABLE IF NOT EXISTS imdb.name_basics (
    nconst text PRIMARY KEY,
    primary_name text,
    birth_year integer,
    primary_profession text
);

CREATE TABLE IF NOT EXISTS imdb.title_principals (
    tconst text NOT NULL,
    ordering smallint NOT NULL,
    nconst text NOT NULL,
    category text NOT NULL,
    PRIMARY KEY (tconst, ordering)
);

CREATE INDEX IF NOT EXISTS idx_imdb_basics_year_type ON imdb.title_basics (start_year, title_type);
CREATE INDEX IF NOT EXISTS idx_imdb_ratings_votes ON imdb.title_ratings (num_votes DESC);
CREATE INDEX IF NOT EXISTS idx_imdb_principals_nconst ON imdb.title_principals (nconst);

CREATE SCHEMA IF NOT EXISTS tpcc;

CREATE TABLE IF NOT EXISTS tpcc.warehouse (
    w_id smallint PRIMARY KEY,
    w_name varchar(10) NOT NULL,
    w_ytd numeric(12,2) NOT NULL,
    w_tax numeric(4,4) NOT NULL
);

CREATE TABLE IF NOT EXISTS tpcc.district (
    d_w_id smallint NOT NULL,
    d_id smallint NOT NULL,
    d_name varchar(10) NOT NULL,
    d_tax numeric(4,4) NOT NULL,
    d_ytd numeric(12,2) NOT NULL,
    d_next_o_id integer NOT NULL,
    PRIMARY KEY (d_w_id, d_id)
);

CREATE TABLE IF NOT EXISTS tpcc.customer (
    c_w_id smallint NOT NULL,
    c_d_id smallint NOT NULL,
    c_id integer NOT NULL,
    c_first varchar(16) NOT NULL,
    c_last varchar(16) NOT NULL,
    c_credit char(2) NOT NULL,
    c_discount numeric(4,4) NOT NULL,
    c_balance numeric(12,2) NOT NULL,
    c_ytd_payment numeric(12,2) NOT NULL,
    c_payment_cnt smallint NOT NULL,
    c_data varchar(500) NOT NULL,
    PRIMARY KEY (c_w_id, c_d_id, c_id)
);

CREATE TABLE IF NOT EXISTS tpcc.history (
    h_id bigserial PRIMARY KEY,
    h_c_id integer NOT NULL,
    h_c_d_id smallint NOT NULL,
    h_c_w_id smallint NOT NULL,
    h_d_id smallint NOT NULL,
    h_w_id smallint NOT NULL,
    h_date timestamptz NOT NULL,
    h_amount numeric(6,2) NOT NULL,
    h_data varchar(24) NOT NULL
);

CREATE TABLE IF NOT EXISTS tpcc.item (
    i_id integer PRIMARY KEY,
    i_im_id integer NOT NULL,
    i_name varchar(24) NOT NULL,
    i_price numeric(5,2) NOT NULL,
    i_data varchar(50) NOT NULL
);

CREATE TABLE IF NOT EXISTS tpcc.stock (
    s_w_id smallint NOT NULL,
    s_i_id integer NOT NULL,
    s_quantity smallint NOT NULL,
    s_ytd integer NOT NULL,
    s_order_cnt smallint NOT NULL,
    s_remote_cnt smallint NOT NULL,
    s_dist_01 char(24) NOT NULL,
    s_data varchar(50) NOT NULL,
    PRIMARY KEY (s_w_id, s_i_id)
);

CREATE TABLE IF NOT EXISTS tpcc.orders (
    o_w_id smallint NOT NULL,
    o_d_id smallint NOT NULL,
    o_id integer NOT NULL,
    o_c_id integer NOT NULL,
    o_entry_d timestamptz NOT NULL,
    o_carrier_id smallint,
    o_ol_cnt smallint NOT NULL,
    o_all_local smallint NOT NULL,
    PRIMARY KEY (o_w_id, o_d_id, o_id)
);

CREATE TABLE IF NOT EXISTS tpcc.new_order (
    no_w_id smallint NOT NULL,
    no_d_id smallint NOT NULL,
    no_o_id integer NOT NULL,
    PRIMARY KEY (no_w_id, no_d_id, no_o_id)
);

CREATE TABLE IF NOT EXISTS tpcc.order_line (
    ol_w_id smallint NOT NULL,
    ol_d_id smallint NOT NULL,
    ol_o_id integer NOT NULL,
    ol_number smallint NOT NULL,
    ol_i_id integer NOT NULL,
    ol_supply_w_id smallint NOT NULL,
    ol_delivery_d timestamptz,
    ol_quantity smallint NOT NULL,
    ol_amount numeric(6,2) NOT NULL,
    ol_dist_info char(24) NOT NULL,
    PRIMARY KEY (ol_w_id, ol_d_id, ol_o_id, ol_number)
);

CREATE INDEX IF NOT EXISTS idx_tpcc_customer_last ON tpcc.customer (c_w_id, c_d_id, c_last, c_first);
CREATE INDEX IF NOT EXISTS idx_tpcc_orders_cust ON tpcc.orders (o_w_id, o_d_id, o_c_id, o_id);
CREATE INDEX IF NOT EXISTS idx_tpcc_ol_item ON tpcc.order_line (ol_w_id, ol_d_id, ol_i_id);
