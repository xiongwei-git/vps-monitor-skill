#!/usr/bin/env bash
set -euo pipefail

ROOT="${1:-$(pwd)}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$ROOT"

PYTHON_BIN=""
for candidate in python3.11 python3.10 python3; do
  if command -v "$candidate" >/dev/null 2>&1; then
    if "$candidate" - <<'PY' >/dev/null 2>&1
import sys
raise SystemExit(0 if sys.version_info >= (3, 10) else 1)
PY
    then
      PYTHON_BIN="$candidate"
      break
    fi
  fi
done

if [[ -z "$PYTHON_BIN" ]]; then
  echo "Python >= 3.10 is required. Tried: python3.11, python3.10, python3" >&2
  exit 1
fi

echo "Using $($PYTHON_BIN --version)"

PYTHONPATH=src "$PYTHON_BIN" -m unittest discover -s tests

PYTHONPATH=src "$PYTHON_BIN" - <<PY
from hermes_monitor.config import load_config
config_path = "$SKILL_DIR/config.yaml"
try:
    config = load_config(config_path)
except FileNotFoundError:
    config_path = "$SKILL_DIR/config.example.yaml"
    config = load_config(config_path)
print(f"Loaded skill config: {len(config['checks'])} checks from {config_path}")
PY

tmp_config="$(mktemp)"
trap 'rm -f "$tmp_config"' EXIT

printf 'interval_seconds: 60\nchecks: []\n' > "$tmp_config"
PYTHONPATH=src "$PYTHON_BIN" -m hermes_monitor.cli --config "$tmp_config" --once
