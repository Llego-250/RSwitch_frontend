#!/bin/sh
. "$(dirname "$0")/lib.sh"

RTO_SECONDS="${RTO_SECONDS:-14400}"
RPO_SECONDS="${RPO_SECONDS:-3600}"
drill_db="restore_drill_$$"
drill_files=$(mktemp -d /tmp/restore-drill.XXXXXX)
cleanup() {
  dropdb --if-exists "$drill_db"
  rm -rf "${drill_files:?}"
}
trap cleanup EXIT

newest=$(latest_backup)
verify_backup "$newest"
age=$(( $(date +%s) - $(stat -c %Y "$newest") ))

started=$(date +%s)
createdb "$drill_db"
restore.sh "$drill_db" "$newest" "$drill_files"
elapsed=$(( $(date +%s) - started ))

query() { psql -v ON_ERROR_STOP=1 -d "$drill_db" -Atc "$1"; }
users=$(query 'SELECT count(*) FROM "user"')
broken=$(query 'SELECT count(*) FROM (SELECT prev_hash, lag(event_hash) OVER (ORDER BY id) AS previous FROM auditevent) c WHERE previous IS NOT NULL AND prev_hash <> previous')
keys=$(query 'SELECT storage_key FROM compliancedocument UNION SELECT storage_key FROM submission')
files=0
missing=0
while read -r key; do
  [ -n "$key" ] || continue
  files=$((files + 1))
  [ -e "$drill_files/rdip/$key" ] || missing=$((missing + 1))
done <<KEYS
$keys
KEYS

[ "$users" -gt 0 ] || fail "The restored database has no user"
[ "$broken" = 0 ] || fail "The restored audit chain has $broken broken links"
[ "$missing" = 0 ] || fail "$missing of $files stored files are missing"
[ "$elapsed" -le "$RTO_SECONDS" ] || fail "Restore took ${elapsed}s, more than ${RTO_SECONDS}s"
[ "$age" -le $(( RPO_SECONDS * 2 )) ] || fail "The newest backup is ${age}s old"
echo "PASS restore=${elapsed}s limit=${RTO_SECONDS}s backup_age=${age}s users=$users files=$files audit_links=intact"
