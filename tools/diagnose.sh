#!/usr/bin/env bash
# Full health check, run before every release:
#   1. every automated test (including the offline/privacy tests and the window smoke test)
#   2. the app's own self-check
#   3. a command-line song check
# Needs a screen for the window test; on a machine without one it runs under xvfb if installed.
set -u
cd "$(dirname "$0")/.."
PY=${PYTHON:-python3}
RUN=""
if [ -z "${DISPLAY:-}" ] && command -v xvfb-run >/dev/null; then RUN="xvfb-run -a"; fi
status=0
echo "== 1. all tests"; $RUN $PY -m pytest -q -rs || status=1
echo "== 2. self-check"; $PY -m firstnote selfcheck || status=1
echo "== 3. command-line check of a typed melody"
export XDG_DATA_HOME=$(mktemp -d)
$PY -m firstnote check-notes "C4 D4 E4 F4 G4 A4 B4 C5" | head -5 || status=1
[ $status -eq 0 ] && echo "DIAGNOSTIC PASSED" || echo "DIAGNOSTIC FOUND PROBLEMS"
exit $status
