#!/usr/bin/env bash
# Start everything for local development in one terminal: Postgres and Mailpit (Docker),
# database migrations, then the API, the worker and the website. Ctrl-C stops all of them.
# No real payments or emails beyond what .env says; in development mail goes to Mailpit.
set -euo pipefail
cd "$(dirname "$0")/.."
if [ "$(uname -s)" = "Darwin" ]; then
  export DYLD_FALLBACK_LIBRARY_PATH="${DYLD_FALLBACK_LIBRARY_PATH:-/opt/homebrew/lib:/usr/local/lib}"
fi

stop() {
  trap - INT TERM EXIT
  echo
  echo "Stopping the API, worker and website (Postgres and Mailpit keep running; make db-down stops them)."
  kill 0 2>/dev/null || true
}
# A website or API already running (often a stuck earlier run) would leave the new one unable to
# start, and the old one may not answer at all: refuse with the culprit instead.
for port in 3000 8000; do
  if lsof -nP -iTCP:$port -sTCP:LISTEN >/dev/null 2>&1; then
    holder=$(lsof -nP -iTCP:$port -sTCP:LISTEN | awk 'NR==2{print $1" (pid "$2")"}')
    echo "Port $port is already in use by $holder. Stop it first:  kill $(lsof -t -iTCP:$port -sTCP:LISTEN | tr '\n' ' ')(a stuck one may need kill -9)"
    exit 1
  fi
done

trap stop INT TERM EXIT

# Each line of output is labelled with the service it came from.
run() {
  local label=$1
  shift
  ("$@" 2>&1 | awk -v p="$label" '{ print p " " $0; fflush() }') &
}

echo "Starting Postgres and Mailpit"
docker compose up -d --wait db mailpit >/dev/null
echo "Applying database migrations"
uv run alembic -c server/alembic.ini upgrade head >/dev/null

run "[api]   " uv run uvicorn jyotish_server.api:create_app --factory --reload --host 127.0.0.1 --port 8000
run "[worker]" uv run python -m jyotish_server.worker_main
run "[web]   " bash -c "cd web && exec pnpm dev"

# Say where everything is once the website answers.
(
  for _ in $(seq 1 120); do
    if curl -sf http://127.0.0.1:3000/ >/dev/null 2>&1 && curl -sf http://127.0.0.1:8000/api/health >/dev/null 2>&1; then
      printf '\n  Website      http://localhost:3000\n  Rule Studio  http://localhost:3000/admin\n  Mailpit      http://127.0.0.1:8025\n  API docs     http://127.0.0.1:8000/docs\n\n  Press Ctrl-C to stop.\n\n'
      exit 0
    fi
    sleep 1
  done
  echo "The website did not start within 2 minutes; see the [web] and [api] lines above."
) &

wait
