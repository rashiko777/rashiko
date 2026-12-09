#!/usr/bin/env bash
# Run the production setup (deploy/compose.yaml: Caddy, website, API, worker, database, backups)
# on this computer, to try a deployment before doing it on the server. Uses fresh throwaway keys,
# Mailpit instead of real email and the fake payment gateway. Nothing is public.
#   make prod-rehearsal          start (builds the images the first time, a few minutes)
#   make prod-rehearsal-down     stop and delete the rehearsal's data
set -euo pipefail
cd "$(dirname "$0")/.."
ENV=deploy/.env.rehearsal
COMPOSE=(docker compose -p rashiko-rehearsal -f deploy/compose.yaml -f deploy/compose.rehearsal.yaml --env-file "$ENV")

if [ "${1:-}" = "down" ]; then
  "${COMPOSE[@]}" down -v
  rm -f "$ENV"
  exit 0
fi

if [ ! -f "$ENV" ]; then
  echo "Writing $ENV with fresh throwaway keys"
  {
    sed -e '/^APP_ENV=/d' -e '/^SITE_ADDRESS=/d' -e '/^PUBLIC_BASE_URL=/d' -e '/^CORS_ORIGINS=/d' \
        -e '/^ENCRYPTION_/d' -e '/^BLIND_INDEX_KEY=/d' -e '/^POSTGRES_PASSWORD=/d' \
        -e '/^ADMIN_EMAILS=/d' -e '/^PAYMENT_GATEWAY=/d' -e '/^RAZORPAY_/d' -e '/^MAIL_BACKEND=/d' -e '/^ORDERS_OPEN=/d' \
        deploy/.env.example
    echo "ENV_FILE=.env.rehearsal"
    echo "APP_ENV=dev"
    echo "SITE_ADDRESS=:80"
    echo "HTTP_PORT=8080"
    echo "HTTPS_PORT=8443"
    echo "PUBLIC_BASE_URL=http://localhost:8080"
    echo 'CORS_ORIGINS=["http://localhost:8080"]'
    echo "POSTGRES_PASSWORD=$(openssl rand -hex 24)"
    echo 'ADMIN_EMAILS=["admin1@example.com","admin2@example.com"]'
    echo "PAYMENT_GATEWAY=fake"
    echo "MAIL_BACKEND=mailpit"
    echo "ORDERS_OPEN=true"
    uv run python scripts/generate_keys.py | grep -E '^(ENCRYPTION_KEYS|ENCRYPTION_ACTIVE_KEY|BLIND_INDEX_KEY)='
  } >"$ENV"
fi

"${COMPOSE[@]}" up -d --build --wait
"${COMPOSE[@]}" exec -T api python scripts/import_rules.py --force >/dev/null
cat <<EOT

  Production rehearsal running
    Website      http://localhost:8080
    Rule Studio  http://localhost:8080/admin   (admin1@example.com / admin2@example.com)
    Mailpit      http://127.0.0.1:8026
  Place search is empty until:  ${COMPOSE[*]} exec api python scripts/load_places.py --data-dir /tmp/geonames
  Stop and delete it:  make prod-rehearsal-down

EOT
