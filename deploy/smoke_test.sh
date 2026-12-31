#!/bin/sh
# Checks a running stack: deploy/smoke_test.sh [env file]
set -eu

env_file="${1:-.env}"
compose() { docker compose --env-file "$env_file" "$@"; }
setting() { sed -n "s/^$1=//p" "$env_file" | tail -n 1; }
base=$(setting APP_BASE_URL)
http_port=$(setting HTTP_PORT)
fail() { echo "FAIL $*" >&2; exit 1; }
status() { curl -sk -o /dev/null -w '%{http_code}' "$@"; }
expect() { [ "$2" = "$3" ] || fail "$1: expected $2, got $3"; echo "ok   $1"; }

expect "web application" 200 "$(status "$base/")"
expect "page address after a refresh" 200 "$(status "$base/compliance")"
expect "API through the proxy" 200 "$(status "$base/api/health/ready")"
expect "sign-in required" 401 "$(status "$base/api/participants")"
expect "HTTP redirects to HTTPS" 301 "$(status "http://localhost:$http_port/")"
for path in / /api/health; do
  headers=$(curl -skI -X GET "$base$path" | tr 'A-Z' 'a-z')
  for header in strict-transport-security x-frame-options x-content-type-options referrer-policy; do
    expect "$path sends $header once" 1 "$(printf '%s\n' "$headers" | grep -c "^$header:")"
  done
done
expect "webhook refuses unsigned events" 401 "$(compose exec -T api python -c '
import urllib.error, urllib.request
request = urllib.request.Request("http://n8n:5678/webhook/rdip-events", data=b"{}", headers={"Content-Type": "application/json"})
try:
    print(urllib.request.urlopen(request, timeout=20).status)
except urllib.error.HTTPError as error:
    print(error.code)' | tr -d '\r')"
compose exec -T backup backup.sh once
compose exec -T backup restore_test.sh
echo "The stack works."
