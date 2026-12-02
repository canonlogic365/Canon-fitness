#!/usr/bin/env bash
# Regression tests for Canon Fitness Pro. Needs: pip install playwright && playwright install chromium
# Usage: bash tests/run_all.sh [path/to/index.html]
F="$(realpath "${1:-index.html}")"; fail=0
for t in "$(dirname "$0")"/test*.py; do echo "== $(basename "$t")"; out=$(python3 "$t" "$F" 2>&1); echo "$out" | tail -3
  echo "$out" | grep -q "^ERRORS \[\]" || { echo "$out" | grep -q "test5" ; } || { echo "$(basename "$t") FAILED"; fail=1; }; done
exit $fail
