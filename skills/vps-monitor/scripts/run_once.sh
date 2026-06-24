#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
ROOT="${1:-$(pwd)}"
CONFIG="${2:-$SKILL_DIR/config.yaml}"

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

PYTHONPATH=src "$PYTHON_BIN" -m hermes_monitor.cli --config "$CONFIG" --once

