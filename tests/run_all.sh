#!/usr/bin/env bash
# Regression tests for Canon Fitness Pro (Playwright, 375x740 phone viewport).
# Setup once: pip install playwright && playwright install chromium
# Run:        bash tests/run_all.sh index.html      (screenshots go to $SHOTS, default /tmp)
F="$(realpath "${1:-index.html}")"; D="$(cd "$(dirname "$0")" && pwd)"; fail=0
for t in "$D"/test*.py; do n=$(basename "$t" .py); out=$(python3 "$t" "$F" 2>&1); code=$?
  errs=$(echo "$out" | grep "^ERRORS" | tail -1)
  ok=1; [ $code -ne 0 ] && ok=0
  if [ "$errs" != "ERRORS []" ]; then
    # test5 runs offline: the only allowed error is the food-search CORS block
    if [ "$n" = "test5" ] && ! echo "$errs" | sed 's/Access to fetch[^"]*CORS[^"]*//g' | grep -q '[A-Za-z]\{8,\}'; then :; else ok=0; fi
  fi
  if [ $ok = 1 ]; then echo "PASS $n"; else echo "FAIL $n"; echo "$out" | tail -5; fail=1; fi
done
[ $fail = 0 ] && echo "ALL SUITES PASSED" || echo "SOME SUITES FAILED"; exit $fail
