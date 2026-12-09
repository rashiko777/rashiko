#!/usr/bin/env bash
# Restore the database and report files from a backup made by backup.sh. Run from the
# repository root on the server:
#   deploy/restore.sh deploy/backups/db-20261201-023000.dump deploy/backups/blobs-20261201-023000.tar.gz
# This REPLACES the current data. The site is stopped during the restore and started again after.
# The same ENCRYPTION_KEYS and BLIND_INDEX_KEY as when the backup was made must be in deploy/.env.
set -euo pipefail
cd "$(dirname "$0")/.."
DUMP=${1:?usage: deploy/restore.sh <db-….dump> <blobs-….tar.gz>}
BLOBS=${2:?usage: deploy/restore.sh <db-….dump> <blobs-….tar.gz>}
[ -f "$DUMP" ] && [ -f "$BLOBS" ] || { echo "backup files not found"; exit 1; }
COMPOSE=(docker compose -f deploy/compose.yaml ${COMPOSE_EXTRA:-})

read -r -p "Replace ALL current orders and reports with this backup? Type yes: " answer
[ "$answer" = "yes" ] || { echo "Nothing changed."; exit 1; }

echo "Stopping the website, API and worker"
"${COMPOSE[@]}" stop caddy web api worker

echo "Restoring the database"
"${COMPOSE[@]}" exec -T db sh -c 'dropdb -U "$POSTGRES_USER" --force "$POSTGRES_DB" && createdb -U "$POSTGRES_USER" "$POSTGRES_DB"'
"${COMPOSE[@]}" exec -T db sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --no-owner' <"$DUMP"

echo "Restoring the report files"
"${COMPOSE[@]}" run --rm -T --no-deps --user root --entrypoint sh -v "$(cd "$(dirname "$BLOBS")" && pwd)/$(basename "$BLOBS"):/restore/blobs.tar.gz:ro" \
	worker -c 'rm -rf /data/blobs/* && tar -xzf /restore/blobs.tar.gz -C /data && chown -R rashiko /data/blobs'

echo "Starting the site again"
"${COMPOSE[@]}" up -d
echo "Restored from $DUMP and $BLOBS."
