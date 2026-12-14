#!/usr/bin/env bash
# Put the latest code from GitHub live. Run on the server from the repository root:
#   deploy/update.sh
# Builds new images, applies database migrations, restarts only what changed, then checks the
# site answers. Orders being made finish first (the worker stops gracefully).
set -euo pipefail
cd "$(dirname "$0")/.."
COMPOSE=(docker compose -f deploy/compose.yaml)

git pull --ff-only
echo "Building the new version"
GEOIP_MONTH=$(date -u +%Y-%m) "${COMPOSE[@]}" build  # a new month: a fresh city database
echo "Starting it (database migrations run first)"
"${COMPOSE[@]}" up -d --wait
"${COMPOSE[@]}" exec -T api python scripts/import_rules.py || {
  echo "Rule files NOT imported: the live Rule Studio has published work that is not in the files."
  echo "The site keeps using the Studio's release. See runbooks/deploy.md, \"Rule Studio on the live site\"."
}
docker image prune -f >/dev/null
echo "Live: $(git log -1 --format='%h %s')"
