"""
load_benchmarks.py - Load authentic IMDb TSV files (from D:/bullswhip_datasets)
and Clause 4.3 TPC-C schema into PostgreSQL 18.6 (`imdb` and `tpcc` schemas in db `tb`).

Usage (inside Ubuntu WSL2):
    python3 testbed/load_benchmarks.py --imdb-dir /mnt/d/bullswhip_datasets --warehouses 4
"""
from __future__ import annotations

import argparse
import gzip
import io
import random
import time
from pathlib import Path

import numpy as np
import psycopg2

PG_DSN = "host=127.0.0.1 port=5433 dbname=tb user=postgres"
MIN_VOTES_DEFAULT = 25


def _copy_rows(cur, table: str, cols: tuple[str, ...], row_iter, batch_size: int = 50_000) -> int:
    total = 0
    buf = io.StringIO()
    n = 0
    col_sql = ", ".join(cols)
    copy_sql = f"COPY {table} ({col_sql}) FROM STDIN WITH (FORMAT csv, DELIMITER E'\\t', NULL '\\N')"
    for line in row_iter:
        buf.write(line)
        n += 1
        if n >= batch_size:
            buf.seek(0)
            cur.copy_expert(copy_sql, buf)
            total += n
            buf = io.StringIO()
            n = 0
    if n > 0:
        buf.seek(0)
        cur.copy_expert(copy_sql, buf)
        total += n
    return total


def _clean_csv_field(s: str) -> str:
    if s == "\\N" or s == "":
        return "\\N"
    return s.replace("\t", " ").replace("\r", " ").replace("\n", " ").replace('"', "'")


def load_imdb(cur, data_dir: Path, min_votes: int = MIN_VOTES_DEFAULT):
    t0 = time.time()
    cur.execute("ALTER TABLE imdb.name_basics ALTER COLUMN primary_name DROP NOT NULL;")
    cur.execute("SELECT count(*) FROM imdb.title_basics;")
    n_tb = int(cur.fetchone()[0])
    cur.execute("SELECT count(*) FROM imdb.name_basics;")
    n_nb = int(cur.fetchone()[0])
    if n_tb > 0 and n_nb > 0:
        print("[imdb] already populated; skipping load", flush=True)
        return

    if n_tb > 0 and n_nb == 0:
        print("[imdb] resuming name_basics from existing title_principals...", flush=True)
        cur.execute("SELECT DISTINCT nconst FROM imdb.title_principals;")
        kept_nconsts = {row[0] for row in cur.fetchall()}
        print(f"[imdb] {len(kept_nconsts):,} distinct nconsts", flush=True)
    else:
        print(f"[imdb] reading title.ratings.tsv.gz (min_votes={min_votes})...", flush=True)
        ratings: dict[str, tuple[str, str]] = {}
        with gzip.open(data_dir / "title.ratings.tsv.gz", "rt", encoding="utf-8", errors="replace") as f:
            f.readline()
            for line in f:
                tconst, avg_r, nv_s = line.rstrip("\n").split("\t")
                nv = int(nv_s)
                if nv >= min_votes:
                    ratings[tconst] = (avg_r, nv_s)
        print(f"[imdb] retained {len(ratings):,} rated tconsts", flush=True)

        keep_types = {"movie", "tvSeries", "tvMiniSeries", "tvMovie"}
        kept_tconsts: set[str] = set()

        def iter_basics():
            with gzip.open(data_dir / "title.basics.tsv.gz", "rt", encoding="utf-8", errors="replace") as f:
                f.readline()
                for line in f:
                    parts = line.rstrip("\n").split("\t")
                    if len(parts) < 9:
                        continue
                    tconst, ttype, ptitle, _, _, sy, _, rmin, genres = parts[:9]
                    if ttype not in keep_types or tconst not in ratings:
                        continue
                    kept_tconsts.add(tconst)
                    yield "\t".join([
                        tconst,
                        _clean_csv_field(ttype),
                        _clean_csv_field(ptitle[:200]),
                        sy if sy != "\\N" else "\\N",
                        rmin if rmin != "\\N" else "\\N",
                        _clean_csv_field(genres[:120]),
                    ]) + "\n"

        n_b = _copy_rows(
            cur,
            "imdb.title_basics",
            ("tconst", "title_type", "primary_title", "start_year", "runtime_minutes", "genres"),
            iter_basics(),
        )
        print(f"[imdb] loaded title_basics: {n_b:,} rows ({time.time()-t0:.1f}s)", flush=True)

        n_r = _copy_rows(
            cur,
            "imdb.title_ratings",
            ("tconst", "average_rating", "num_votes"),
            (f"{t}\t{ratings[t][0]}\t{ratings[t][1]}\n" for t in kept_tconsts),
        )
        print(f"[imdb] loaded title_ratings: {n_r:,} rows ({time.time()-t0:.1f}s)", flush=True)
        del ratings

        kept_nconsts: set[str] = set()

        def iter_principals():
            with gzip.open(data_dir / "title.principals.tsv.gz", "rt", encoding="utf-8", errors="replace") as f:
                f.readline()
                for line in f:
                    parts = line.rstrip("\n").split("\t")
                    if len(parts) < 4:
                        continue
                    tconst, ordering, nconst, cat = parts[:4]
                    if tconst not in kept_tconsts:
                        continue
                    kept_nconsts.add(nconst)
                    yield f"{tconst}\t{ordering}\t{nconst}\t{_clean_csv_field(cat)}\n"

        n_p = _copy_rows(
            cur,
            "imdb.title_principals",
            ("tconst", "ordering", "nconst", "category"),
            iter_principals(),
        )
        print(f"[imdb] loaded title_principals: {n_p:,} rows ({time.time()-t0:.1f}s)", flush=True)
        del kept_tconsts

    def iter_names():
        with gzip.open(data_dir / "name.basics.tsv.gz", "rt", encoding="utf-8", errors="replace") as f:
            f.readline()
            for line in f:
                parts = line.rstrip("\n").split("\t")
                if len(parts) < 5:
                    continue
                nconst, pname, byear, _, prof = parts[:5]
                if nconst not in kept_nconsts:
                    continue
                yield "\t".join([
                    nconst,
                    _clean_csv_field(pname[:120]),
                    byear if byear != "\\N" else "\\N",
                    _clean_csv_field(prof[:120]),
                ]) + "\n"

    n_n = _copy_rows(
        cur,
        "imdb.name_basics",
        ("nconst", "primary_name", "birth_year", "primary_profession"),
        iter_names(),
    )
    print(f"[imdb] loaded name_basics: {n_n:,} rows ({time.time()-t0:.1f}s)", flush=True)
    cur.execute("VACUUM ANALYZE imdb.title_basics;")
    cur.execute("VACUUM ANALYZE imdb.title_ratings;")
    cur.execute("VACUUM ANALYZE imdb.title_principals;")
    cur.execute("VACUUM ANALYZE imdb.name_basics;")
    print(f"[imdb] ANALYZE complete ({time.time()-t0:.1f}s)", flush=True)


def load_tpcc(cur, warehouses: int = 4, seed: int = 42):
    t0 = time.time()
    cur.execute("SELECT count(*) FROM tpcc.warehouse;")
    if int(cur.fetchone()[0]) >= warehouses:
        print(f"[tpcc] already populated with >= {warehouses} warehouses; skipping load", flush=True)
        return

    cur.execute("TRUNCATE tpcc.order_line, tpcc.new_order, tpcc.orders, tpcc.history, tpcc.customer, tpcc.stock, tpcc.district, tpcc.warehouse, tpcc.item RESTART IDENTITY;")
    rng = random.Random(seed)
    syllables = ["BAR", "OUGHT", "ABLE", "PRI", "PRES", "ESE", "ANTI", "CALLY", "ATION", "EING"]

    def clast(n: int) -> str:
        return syllables[(n // 100) % 10] + syllables[(n // 10) % 10] + syllables[n % 10]

    # 100,000 Items (Clause 4.3.3)
    n_items = 100_000
    _copy_rows(
        cur,
        "tpcc.item",
        ("i_id", "i_im_id", "i_name", "i_price", "i_data"),
        (
            f"{i}\t{(i * 7) % 10000}\tItem_{i:06d}\t{1.00 + (i % 10000) / 100.0:.2f}\tData_{i:06d}\n"
            for i in range(1, n_items + 1)
        ),
    )
    print(f"[tpcc] loaded 100,000 items ({time.time()-t0:.1f}s)", flush=True)

    for w in range(1, warehouses + 1):
        cur.execute(
            "INSERT INTO tpcc.warehouse VALUES (%s, %s, 300000.00, 0.0800);",
            (w, f"WH_{w}"),
        )
        for d in range(1, 11):
            cur.execute(
                "INSERT INTO tpcc.district VALUES (%s, %s, %s, 0.0500, 30000.00, 3001);",
                (w, d, f"DIST_{w}_{d}"),
            )

        _copy_rows(
            cur,
            "tpcc.stock",
            ("s_w_id", "s_i_id", "s_quantity", "s_ytd", "s_order_cnt", "s_remote_cnt", "s_dist_01", "s_data"),
            (
                f"{w}\t{i}\t{10 + ((w * 31 + i) % 91)}\t0\t0\t0\tDISTINFO_{i:08d}\tStockData_{i:06d}\n"
                for i in range(1, n_items + 1)
            ),
        )

        def iter_cust():
            for d in range(1, 11):
                for c in range(1, 3001):
                    lname = clast(c - 1 if c <= 1000 else ((c * 255) % 1000))
                    cred = "BC" if (c % 10 == 0) else "GC"
                    yield f"{w}\t{d}\t{c}\tCust{c:04d}\t{lname}\t{cred}\t0.0500\t-10.00\t10.00\t1\tCustData_{w}_{d}_{c}\n"

        _copy_rows(
            cur,
            "tpcc.customer",
            ("c_w_id", "c_d_id", "c_id", "c_first", "c_last", "c_credit", "c_discount", "c_balance", "c_ytd_payment", "c_payment_cnt", "c_data"),
            iter_cust(),
        )

        _copy_rows(
            cur,
            "tpcc.history",
            ("h_c_id", "h_c_d_id", "h_c_w_id", "h_d_id", "h_w_id", "h_date", "h_amount", "h_data"),
            (
                f"{c}\t{d}\t{w}\t{d}\t{w}\t2026-11-27T00:00:00Z\t10.00\tHist_{w}_{d}_{c}\n"
                for d in range(1, 11)
                for c in range(1, 3001)
            ),
        )

        def iter_orders():
            for d in range(1, 11):
                perm = list(range(1, 3001))
                rng.shuffle(perm)
                for o in range(1, 3001):
                    car = "\\N" if o > 2100 else str((o % 10) + 1)
                    yield f"{w}\t{d}\t{o}\t{perm[o-1]}\t2026-11-27T00:00:00Z\t{car}\t10\t1\n"

        _copy_rows(
            cur,
            "tpcc.orders",
            ("o_w_id", "o_d_id", "o_id", "o_c_id", "o_entry_d", "o_carrier_id", "o_ol_cnt", "o_all_local"),
            iter_orders(),
        )

        _copy_rows(
            cur,
            "tpcc.new_order",
            ("no_w_id", "no_d_id", "no_o_id"),
            (f"{w}\t{d}\t{o}\n" for d in range(1, 11) for o in range(2101, 3001)),
        )

        def iter_ol():
            for d in range(1, 11):
                for o in range(1, 3001):
                    for ol in range(1, 11):
                        iid = 1 + ((o * 17 + ol * 1009 + d * 37) % n_items)
                        amt = "0.00" if o <= 2100 else f"{1.0 + (ol % 99):.2f}"
                        deliv = "2026-11-27T00:00:00Z" if o <= 2100 else "\\N"
                        yield f"{w}\t{d}\t{o}\t{ol}\t{iid}\t{w}\t{deliv}\t5\t{amt}\tOL_DIST_{d:02d}_{ol:02d}\n"

        _copy_rows(
            cur,
            "tpcc.order_line",
            ("ol_w_id", "ol_d_id", "ol_o_id", "ol_number", "ol_i_id", "ol_supply_w_id", "ol_delivery_d", "ol_quantity", "ol_amount", "ol_dist_info"),
            iter_ol(),
        )
        print(f"[tpcc] loaded warehouse {w}/{warehouses} ({time.time()-t0:.1f}s)", flush=True)

    for tbl in ("warehouse", "district", "customer", "item", "stock", "orders", "new_order", "order_line", "history"):
        cur.execute(f"VACUUM ANALYZE tpcc.{tbl};")
    print(f"[tpcc] ANALYZE complete ({time.time()-t0:.1f}s)", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--imdb-dir", type=Path, default=Path("/mnt/d/bullswhip_datasets"))
    ap.add_argument("--min-votes", type=int, default=MIN_VOTES_DEFAULT)
    ap.add_argument("--warehouses", type=int, default=4)
    ap.add_argument("--skip-imdb", action="store_true")
    ap.add_argument("--skip-tpcc", action="store_true")
    args = ap.parse_args()

    conn = psycopg2.connect(PG_DSN)
    conn.autocommit = True
    cur = conn.cursor()
    ddl = (Path(__file__).resolve().parent / "init_benchmarks.sql").read_text(encoding="utf-8")
    cur.execute(ddl)

    if not args.skip_imdb:
        load_imdb(cur, args.imdb_dir, min_votes=args.min_votes)
    if not args.skip_tpcc:
        load_tpcc(cur, warehouses=args.warehouses)

    cur.execute("""
        SELECT nspname, pg_size_pretty(sum(pg_total_relation_size(c.oid)))
        FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname IN ('imdb', 'tpcc', 'public') AND c.relkind IN ('r', 'i')
        GROUP BY nspname ORDER BY nspname;
    """)
    for row in cur.fetchall():
        print("schema_size:", row)
    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
