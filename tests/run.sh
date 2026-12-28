#!/usr/bin/env bash
# Runs every test. Exit 0 only when all pass. Uses .venv if it exists.
cd "$(dirname "$0")/.." || exit 1
PY=.venv/bin/python
[ -x "$PY" ] || PY=python3
export PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
"$PY" tests/test_project.py "$@" & analysis=$!
"$PY" tests/test_dashboard.py "$@" & dashboard=$!
wait $analysis; a=$?
wait $dashboard; b=$?
exit $((a || b))
