#!/usr/bin/env bash
# Runs the test suite. Usage: tests/run_tests.sh [static|integration|all]
#   static      : fast checks on the repository files (no running stack needed)
#   integration : starts the stack, runs the live + notebook tests, then the restart test
#   all         : static, then integration
set -euo pipefail
cd "$(dirname "$0")"

VENV="../.venv-tests"
if [[ ! -x "$VENV/bin/pytest" ]]; then
  python3 -m venv "$VENV"
  "$VENV/bin/pip" install -q -r requirements.txt
fi
PYTEST="$VENV/bin/pytest"

# pytest exit code 5 = "no tests collected"; anything else non-zero is a failure
pytest_marker() {
  local rc=0
  "$PYTEST" -m "$1" || rc=$?
  if [[ $rc -eq 5 ]]; then echo "(no '$1' tests in this version)"; return 0; fi
  return $rc
}

static() { pytest_marker static; }
integration() {
  ../docker/management_scripts/start_all.sh
  pytest_marker "integration or e2e"
  pytest_marker lifecycle          # stops and restarts everything, so it runs last
}

case "${1:-static}" in
  static)      static ;;
  integration) integration ;;
  all)         static; integration ;;
  *) echo "usage: $0 [static|integration|all]"; exit 2 ;;
esac
