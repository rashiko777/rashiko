#!/usr/bin/env bash
# Sign in to the admin pages without email. Asks the server, over your SSH key, for a single-use
# sign-in link (valid 15 minutes) and opens it in your browser. Only someone who can log in to
# the server can get one.
#   ./scripts/admin-login.sh                 the live site (first address in ADMIN_EMAILS)
#   ./scripts/admin-login.sh --staging       the staging copy on this computer (make staging)
#   ./scripts/admin-login.sh you@example.com a particular admin address
# The server is RASHIKO_SSH (default: rashiko@rashiko, as set up in ~/.ssh/config).
set -euo pipefail
cd "$(dirname "$0")/.."
staging=false
if [ "${1:-}" = "--staging" ]; then staging=true; shift; fi
args=()
if [ -n "${1:-}" ]; then args=("$(printf '%q' "$1")"); fi
command="python -m jyotish_server.admin_link ${args[*]-}"

if $staging; then
  url=$(docker compose -p rashiko-rehearsal -f deploy/compose.yaml -f deploy/compose.rehearsal.yaml \
    --env-file deploy/.env.rehearsal exec -T api $command)
else
  url=$(ssh -o ConnectTimeout=15 "${RASHIKO_SSH:-rashiko@rashiko}" \
    "cd ~/rashiko && docker compose -f deploy/compose.yaml exec -T api $command")
fi

case "$url" in
  http*/admin/sign-in#*) ;;
  *) echo "No sign-in link came back." >&2; exit 1 ;;
esac
if command -v open >/dev/null; then
  open "$url"
  echo "Opened the sign-in page in your browser (the link works once, within 15 minutes)."
else
  echo "Open this within 15 minutes (it works once): $url"
fi
