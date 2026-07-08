#!/usr/bin/env sh
set -eu

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
cd "$ROOT"

EXAMPLE="${1:-inspect_state.py}"
shift || true

case "$EXAMPLE" in
  *.py) ;;
  *) EXAMPLE="${EXAMPLE}.py" ;;
esac

uv run python "examples/$EXAMPLE" "$@"
