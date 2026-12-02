# Tests
8 browser test suites (Playwright, 375×740 phone viewport). Run all of them before every release, whichever AI or person made the change:

    pip install playwright && playwright install chromium
    bash tests/run_all.sh index.html

Each suite prints `ERRORS []` when the page threw no errors. test5 logs one expected CORS line when run from a local file (food search needs the live site).

| Suite | Covers |
|---|---|
| test | core workout flow, timer, save/discard |
| test2 | health intake, safety locks, clearance gate, pregnancy/cancer |
| test3 | habits, streaks, weekly review |
| test4 | nutrition targets, eating-disorder screen |
| test5 | food search and barcode (mocked) |
| test6 | v0.9 rings, + button, PRs, summary, charts |
| test7 | v1.0 safety fixes, equipment mode, not-today, cues, records |
| test8 | v1.1 reasoning layer, negation, lab dates, clearance reset, kidney protein |
