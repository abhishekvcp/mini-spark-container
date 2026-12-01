#!/usr/bin/env bash
# Runs the test suite. Usage: tests/run_tests.sh static
#   static : fast checks on the repository files (no running stack needed)
set -euo pipefail
cd "$(dirname "$0")"

VENV="../.venv-tests"
if [[ ! -x "$VENV/bin/pytest" ]]; then
  python3 -m venv "$VENV"
  "$VENV/bin/pip" install -q -r requirements.txt
fi
PYTEST="$VENV/bin/pytest"

case "${1:-static}" in
  static) "$PYTEST" -m static ;;
  *) echo "usage: $0 static"; exit 2 ;;
esac
