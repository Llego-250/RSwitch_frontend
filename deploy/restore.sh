#!/bin/sh
. "$(dirname "$0")/lib.sh"

[ $# -ge 1 ] || fail "Usage: restore.sh <empty target database> [backup folder] [files target] [rswitch|n8n]"
target="$1"
source_dir="${2:-$(latest_backup)}"
files_target="${3:-}"
dump="${4:-rswitch}"
verify_backup "$source_dir"

tables=$(psql -d "$target" -Atc "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public'")
[ "$tables" = 0 ] || fail "Database $target is not empty; restore into a new one"

unseal < "$source_dir/$dump.dump.enc" | pg_restore --exit-on-error --dbname="$target"
if [ -n "$files_target" ]; then
  mkdir -p "$files_target"
  unseal < "$source_dir/files.tar.gz.enc" | tar -C "$files_target" -xzf -
fi
echo "Restored $dump from $source_dir into $target"
