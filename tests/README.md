# Tests
17 browser test suites (Playwright, 375×740 phone viewport). Run all of them before every release, whichever AI or person made the change:

    pip install playwright && playwright install chromium
    bash tests/run_all.sh index.html

run_all.sh exits non-zero if any suite fails: a page error, a crash, or (test9) a failed assertion. test5 logs one expected CORS line when run from a local file (food search needs the live site).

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
| test9 | v1.2: 13 new conditions, heart (ACSM) clearance, symptom locks, T1D, ME/CFS pacing, lab units, migrations. Uses real pass/fail assertions |
| test10 | v1.3: cardio coach (zones, condition picks, intervals, PAD rest), Apple Health clipboard import, exercise demo photos, silhouettes. Real assertions |
| test11 | v1.4: GPS tracking (simulated movement), auto/manual laps, pause, accuracy filter, reload, splits, cardio PRs |
| test12 | v1.4.1 acceptance tests for the GPT review: Health measurement dates, default cardio target, COPD prescribed O2 target, osteoporosis individualization, every demo image present |
| test13 | v1.4.2 acceptance tests: v1.3 mile→meter migration (runs once), GPS reload/pause-resume recovery, rolling fastest mile across any lap size, no miles across gaps |
| test14 | v1.4.3 regression tests: no PR across a pause (lap fallback), full-semver update check, route segments, COPD target validation, osteoporosis clinician limits captured and applied |
| test15 | v1.5 smart in-workout swaps: suggestions + reasons, keeps logged sets, equipment/joint/variety modes, plan update option |
| test16 | v1.6 Ask Coach (mocked API stream) |
| test17 | v1.7: live cardio segments (+/− speed and incline, plan auto-advance with voice, per-segment calories, GPS walks unchanged) and the HIIT section (routines, circuits, Quick start, live timer) |
