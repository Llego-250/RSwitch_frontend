#!/bin/sh
. "$(dirname "$0")/lib.sh"

run_backup() {
  stamp=$(date -u +%Y%m%dT%H%M%SZ)
  work="$BACKUP_ROOT/.partial-$stamp"
  mkdir -p "$work"
  # The databases first: files they refer to are then always in the archive.
  pg_dump --format=custom --dbname=rswitch | seal > "$work/rswitch.dump.enc"
  pg_dump --format=custom --dbname=n8n | seal > "$work/n8n.dump.enc"
  tar -C /files -czf - . | seal > "$work/files.tar.gz.enc"
  (cd "$work" && sha256sum rswitch.dump.enc n8n.dump.enc files.tar.gz.enc > SHA256SUMS)
  mv "$work" "$BACKUP_ROOT/$stamp"
  echo "Backup $stamp complete: $(du -sh "$BACKUP_ROOT/$stamp" | cut -f1)"
  expire_backups
}

expire_backups() {
  backups -mtime "+${BACKUP_KEEP_DAYS:-14}" | while read -r old; do
    rm "${old:?}/rswitch.dump.enc" "${old:?}/n8n.dump.enc" "${old:?}/files.tar.gz.enc" "${old:?}/SHA256SUMS"
    rmdir "$old"
  done
}

check_age() {
  newest=$(latest_backup)
  [ -n "$newest" ] || fail "No backup yet"
  age=$(( $(date +%s) - $(stat -c %Y "$newest") ))
  [ "$age" -le $(( ${BACKUP_INTERVAL_SECONDS:-3600} * 2 )) ] || fail "The newest backup is ${age}s old"
  echo "Newest backup is ${age}s old"
}

case "${1:-once}" in
  once) run_backup ;;
  check) check_age ;;
  loop)
    trap 'exit 0' TERM INT
    while true; do
      "$0" once || echo "Backup failed; next attempt in ${BACKUP_INTERVAL_SECONDS:-3600}s" >&2
      sleep "${BACKUP_INTERVAL_SECONDS:-3600}" &
      wait $!
    done
    ;;
  *) fail "Usage: backup.sh [once|check|loop]" ;;
esac
