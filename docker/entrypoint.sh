#!/bin/sh
set -e

echo "Waiting for MySQL at ${MYSQL_HOST}:${MYSQL_PORT:-3306}..."

python - <<'PY'
import os
import sys
import time
import MySQLdb

host = os.getenv("MYSQL_HOST", "db")
port = int(os.getenv("MYSQL_PORT", "3306"))
user = os.getenv("MYSQL_USER", "learning_user")
password = os.getenv("MYSQL_PASSWORD", "")
database = os.getenv("MYSQL_DB", "learning_partner")
max_attempts = int(os.getenv("DB_WAIT_MAX_ATTEMPTS", "60"))
sleep_seconds = float(os.getenv("DB_WAIT_INTERVAL", "2"))

for attempt in range(1, max_attempts + 1):
    try:
        conn = MySQLdb.connect(
            host=host,
            port=port,
            user=user,
            passwd=password,
            db=database,
            charset="utf8mb4",
        )
        conn.close()
        print(f"MySQL is ready after {attempt} attempt(s).")
        break
    except Exception as exc:
        print(f"[{attempt}/{max_attempts}] MySQL not ready: {exc}")
        time.sleep(sleep_seconds)
else:
    print("MySQL did not become ready in time.", file=sys.stderr)
    sys.exit(1)
PY

echo "Initializing application database schema..."

python - <<'PY'
from app import app, init_database_tables

with app.app_context():
    init_database_tables()

print("Application database schema initialization completed.")
PY

exec "$@"
