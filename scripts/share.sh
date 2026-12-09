#!/usr/bin/env bash
# Share the local site through an ngrok tunnel, e.g. for the verifier to try it.
# Only the website is public; the API is reached through it, while Mailpit and the database stay
# on this Mac. Links in emails (status, sign-in) point to the public address. Ctrl-C stops all.
#
#   make share                         # test payments use the instant "fake" gateway
#   SHARE_GATEWAY=razorpay make share  # use Razorpay test mode from .env instead
set -euo pipefail
cd "$(dirname "$0")/.."
command -v ngrok >/dev/null || { echo "ngrok is not installed (brew install ngrok)"; exit 1; }
if [ "$(uname -s)" = "Darwin" ]; then
  export DYLD_FALLBACK_LIBRARY_PATH="${DYLD_FALLBACK_LIBRARY_PATH:-/opt/homebrew/lib:/usr/local/lib}"
fi
LOGS=$(mktemp -d)

stop() {
  trap - INT TERM EXIT
  echo
  echo "Stopping the tunnel, API, worker and website (logs in $LOGS)."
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

echo "Opening the ngrok tunnel"
ngrok http 3000 --log=stdout >"$LOGS/ngrok.log" 2>&1 &
URL=""
for _ in $(seq 1 30); do
  URL=$(curl -s http://127.0.0.1:4040/api/tunnels | python3 -c \
    'import json,sys; t=json.load(sys.stdin).get("tunnels",[]); print(next((x["public_url"] for x in t if x["public_url"].startswith("https")), ""))' 2>/dev/null || true)
  [ -n "$URL" ] && break
  sleep 1
done
[ -n "$URL" ] || { echo "ngrok did not start; see $LOGS/ngrok.log"; exit 1; }

export PUBLIC_BASE_URL="$URL" PAYMENT_GATEWAY="${SHARE_GATEWAY:-fake}"
echo "Starting Postgres and Mailpit; applying migrations"
docker compose up -d --wait db mailpit >/dev/null
uv run alembic -c server/alembic.ini upgrade head >/dev/null
echo "Building the website (about a minute)"
(cd web && pnpm build >"$LOGS/build.log" 2>&1) || { echo "build failed; see $LOGS/build.log"; exit 1; }

uv run uvicorn jyotish_server.api:create_app --factory --host 127.0.0.1 --port 8000 >"$LOGS/api.log" 2>&1 &
uv run python -m jyotish_server.worker_main >"$LOGS/worker.log" 2>&1 &
(cd web && exec pnpm exec next start --port 3000 >"$LOGS/web.log" 2>&1) &
for _ in $(seq 1 60); do curl -sf http://127.0.0.1:3000/ >/dev/null && break; sleep 1; done

cat <<EOT

  Shared at $URL
    Home and report tiers   $URL/
    Free chart              $URL/preview
    Order a Janma Kundli    $URL/order?product=janma-kundli
    Order a Kundli Milan    $URL/order?product=kundli-milan
    Order a Brihat Kundli   $URL/order?product=brihat-kundli
    Rule Studio             $URL/admin

  Only on this Mac:
    Emails (Mailpit)        http://127.0.0.1:8025
  Payments: ${PAYMENT_GATEWAY} gateway. Logs: $LOGS
  Press Ctrl-C to stop sharing.

EOT
wait
