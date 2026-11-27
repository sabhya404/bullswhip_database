#!/usr/bin/env bash
set -euo pipefail

echo "[1/5] Installing PostgreSQL, PgBouncer, Redis, and Python packages..."
sudo apt-get update
sudo apt-get install -y postgresql pgbouncer redis-server python3-numpy python3-scipy python3-psycopg2 python3-redis

echo "[2/5] Configuring PostgreSQL on 127.0.0.1:5433 with trust auth..."
PG_VER="$(ls -1 /etc/postgresql | sort -V | tail -n 1)"
PG_CONF="/etc/postgresql/${PG_VER}/main/postgresql.conf"
PG_HBA="/etc/postgresql/${PG_VER}/main/pg_hba.conf"

sudo sed -i -E "s|^#?\s*port\s*=.*|port = 5433|" "$PG_CONF"
sudo sed -i -E "s|^#?\s*listen_addresses\s*=.*|listen_addresses = '127.0.0.1'|" "$PG_CONF"
if ! sudo grep -q "^host[[:space:]]\+all[[:space:]]\+all[[:space:]]\+127\.0\.0\.1/32[[:space:]]\+trust" "$PG_HBA"; then
  sudo sed -i "1i host    all             all             127.0.0.1/32            trust" "$PG_HBA"
fi
sudo service postgresql restart

if ! sudo -u postgres psql -p 5433 -tAc "SELECT 1 FROM pg_database WHERE datname='tb'" | grep -q 1; then
  sudo -u postgres psql -p 5433 -c "CREATE DATABASE tb;"
fi

echo "[3/5] Configuring PgBouncer on 127.0.0.1:6433 (transaction mode)..."
printf '"postgres" ""\n' | sudo tee /etc/pgbouncer/userlist.txt >/dev/null
sudo tee /etc/pgbouncer/pgbouncer.ini >/dev/null <<'EOF'
[databases]
tb = host=127.0.0.1 port=5433 dbname=tb

[pgbouncer]
listen_addr = 127.0.0.1
listen_port = 6433
auth_type = trust
auth_file = /etc/pgbouncer/userlist.txt
admin_users = postgres
pool_mode = transaction
default_pool_size = 8
max_client_conn = 300
ignore_startup_parameters = extra_float_digits
EOF
sudo service pgbouncer restart

echo "[4/5] Starting Redis on 127.0.0.1:6380..."
if ! redis-cli -p 6380 ping >/dev/null 2>&1; then
  redis-server --bind 127.0.0.1 --port 6380 --save "" --appendonly no --daemonize yes
fi

echo "[5/5] Verifying stack connectivity..."
psql -h 127.0.0.1 -p 5433 -U postgres -d tb -c "SELECT version();" | head -n 3
psql -h 127.0.0.1 -p 6433 -U postgres -d tb -c "SELECT 1 AS pgbouncer_ok;"
redis-cli -p 6380 ping
python3 -c "import numpy, scipy, psycopg2, redis; print('PYTHON_AND_STACK_READY')"
