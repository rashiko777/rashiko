#!/bin/sh
# Back up the database and the report files into /backups (deploy/backups on the server).
#   sh backup.sh                 one backup now
#   sh backup.sh --every-night   keep running; one backup a night at 02:30 (TZ, India time in compose.yaml)
# Personal data inside both is already encrypted with ENCRYPTION_KEYS, which are NOT in the
# backup: keep those keys safe separately, or the backups cannot be read (runbooks/deploy.md).
set -eu

backup_once() {
	stamp=$(date -u +%Y%m%d-%H%M%S)
	pg_dump --format=custom --file="/backups/db-$stamp.dump.part"
	mv "/backups/db-$stamp.dump.part" "/backups/db-$stamp.dump"
	tar -czf "/backups/blobs-$stamp.tar.gz.part" -C /data blobs
	mv "/backups/blobs-$stamp.tar.gz.part" "/backups/blobs-$stamp.tar.gz"
	find /backups -name 'db-*.dump' -mtime +"${BACKUP_KEEP_DAYS:-14}" -delete
	find /backups -name 'blobs-*.tar.gz' -mtime +"${BACKUP_KEEP_DAYS:-14}" -delete
	echo "backup $stamp done: $(du -sh /backups | cut -f1) in /backups"
}

if [ "${1:-}" != "--every-night" ]; then
	backup_once
	exit 0
fi

echo "nightly backups at 02:30 (keeping ${BACKUP_KEEP_DAYS:-14} days)"
while true; do
	now=$(date +%s)
	next=$(date -d "$(date +%Y-%m-%d) 02:30" +%s 2>/dev/null || echo $((now + 86400)))
	[ "$next" -le "$now" ] && next=$((next + 86400))
	sleep $((next - now))
	backup_once || echo "backup FAILED"
done
