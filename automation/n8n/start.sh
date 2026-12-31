#!/bin/sh
set -eu

credentials=$(mktemp)
trap 'rm -f "$credentials"' EXIT
node /automation/credentials.mjs > "$credentials"
n8n import:credentials --input="$credentials"
rm -f "$credentials"
trap - EXIT

published="$HOME/.n8n/rdip-workflows.sha256"
current=$(cat /automation/workflows/*.json | sha256sum)
if [ "$(cat "$published" 2>/dev/null || true)" != "$current" ]; then
  n8n import:workflow --separate --input=/automation/workflows
  # Last to first: the event router can only be published after the workflows it calls.
  for file in $(ls -r /automation/workflows/*.json); do
    n8n publish:workflow --id="$(node -p "require('$file').id")"
  done
  echo "$current" > "$published"
fi

exec n8n start
