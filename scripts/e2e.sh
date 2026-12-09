#!/usr/bin/env bash
# Run the browser tests against a complete local stack. No real payments or emails:
# the API uses the fake gateway and all mail goes to Mailpit (ADR-0012).
set -euo pipefail
cd "$(dirname "$0")/.."
export PAYMENT_GATEWAY=fake MAIL_BACKEND=mailpit RATE_LIMITS_ENABLED=false UNRELEASED_PRODUCTS_ORDERABLE=true ADMIN_EMAILS='["studio-admin@example.com", "studio-reviewer@example.com", "studio-browse@example.com", "studio-editor@example.com", "studio-checker@example.com", "studio-maker@example.com", "studio-approver@example.com", "studio-support@example.com", "studio-quick@example.com"]'
if [ "$(uname -s)" = "Darwin" ]; then
  export DYLD_FALLBACK_LIBRARY_PATH="${DYLD_FALLBACK_LIBRARY_PATH:-/opt/homebrew/lib:/usr/local/lib}"
fi
# Own ports and build folder: the tests never touch a running `make dev` (3000 and 8000).
WEB_PORT=${E2E_WEB_PORT:-3100}
API_PORT=${E2E_API_PORT:-8100}
export API_ORIGIN="http://127.0.0.1:$API_PORT" NEXT_DIST_DIR=".next-e2e"
export E2E_BASE_URL="http://127.0.0.1:$WEB_PORT" PUBLIC_BASE_URL="http://127.0.0.1:$WEB_PORT"
for port in $WEB_PORT $API_PORT; do
  if lsof -nP -iTCP:$port -sTCP:LISTEN >/dev/null 2>&1; then
    echo "Port $port is in use; set E2E_WEB_PORT / E2E_API_PORT to free ports."; exit 1
  fi
done
# Own database and report folder too: a running `make dev` worker must never take the tests' jobs,
# and the tests' rule imports must never touch the Rule Studio work in the development database.
DEV_URL=$(grep -E '^DATABASE_URL=' .env 2>/dev/null | cut -d= -f2- || true)
DEV_URL=${DEV_URL:-postgresql+psycopg://jyotish:jyotish-dev-only@127.0.0.1:5433/jyotish}
DEV_DB=${DEV_URL##*/}
E2E_DB=${E2E_DB:-jyotish_e2e}
export DATABASE_URL="${DEV_URL%/*}/$E2E_DB" BLOB_DIR=var/e2e-blobs
LOGS=$(mktemp -d)
PIDS=()
cleanup() {
  # Text changes made by the tests are undone: the repository's rules become active again.
  uv run python scripts/import_rules.py --force >/dev/null 2>&1 || true
  for pid in "${PIDS[@]}"; do pkill -TERM -P "$pid" 2>/dev/null || true; kill "$pid" 2>/dev/null || true; done
}
trap cleanup EXIT

docker compose up -d --wait db mailpit >/dev/null
psql_in() { docker compose exec -T db psql -U "${POSTGRES_USER:-jyotish}" -v ON_ERROR_STOP=1 -qtA "$@"; }
if [ "$(psql_in -d postgres -c "SELECT 1 FROM pg_database WHERE datname = '$E2E_DB'")" != "1" ]; then
  psql_in -d postgres -c "CREATE DATABASE $E2E_DB" >/dev/null
fi
uv run alembic -c server/alembic.ini upgrade head >/dev/null
if [ "$(psql_in -d "$E2E_DB" -c "SELECT count(*) > 0 FROM places")" != "t" ]; then
  echo "Copying the place-search data into the test database (once)"
  docker compose exec -T db sh -c "pg_dump -U \"\${POSTGRES_USER:-jyotish}\" -d $DEV_DB --data-only -t places -t place_names | psql -U \"\${POSTGRES_USER:-jyotish}\" -d $E2E_DB -q" >/dev/null
fi
uv run python scripts/import_rules.py --force >/dev/null  # the Rule Studio edits rules stored in the database
uv run uvicorn jyotish_server.api:create_app --factory --host 127.0.0.1 --port $API_PORT >"$LOGS/api.log" 2>&1 &
PIDS+=($!)
uv run python -m jyotish_server.worker_main >"$LOGS/worker.log" 2>&1 &
PIDS+=($!)
(cd web && pnpm build >"$LOGS/build.log" 2>&1)
(cd web && exec pnpm exec next start --port $WEB_PORT >"$LOGS/web.log" 2>&1) &
PIDS+=($!)
for _ in $(seq 1 60); do curl -sf http://127.0.0.1:$WEB_PORT/ >/dev/null && break; sleep 1; done
(cd web && pnpm exec playwright test "$@") || { echo "logs in $LOGS"; exit 1; }
