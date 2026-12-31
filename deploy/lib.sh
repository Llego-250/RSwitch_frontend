#!/bin/sh
set -euo pipefail

BACKUP_ROOT="${BACKUP_ROOT:-/backups}"

seal() { openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -pass env:BACKUP_PASSPHRASE; }
unseal() { openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass env:BACKUP_PASSPHRASE; }
backups() { find "$BACKUP_ROOT" -mindepth 1 -maxdepth 1 -type d -name '20*Z' "$@" | sort; }
latest_backup() { backups | tail -n 1; }
fail() { echo "ERROR: $*" >&2; exit 1; }

verify_backup() {
  [ -n "$1" ] && [ -d "$1" ] || fail "No backup found in $BACKUP_ROOT"
  (cd "$1" && sha256sum -c -s SHA256SUMS) || fail "Checksum mismatch in $1"
}
