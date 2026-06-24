#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
CONFIG="${1:-$SKILL_DIR/config.yaml}"
EXAMPLE="$SKILL_DIR/config.example.yaml"

if [[ -e "$CONFIG" ]]; then
  echo "Config already exists: $CONFIG"
  echo "Edit it manually to add or change VPS targets."
  exit 0
fi

cp "$EXAMPLE" "$CONFIG"
echo "Created config: $CONFIG"
echo "Edit this file before enabling scheduled monitoring."

