# Testing report (24 December 2026)
- 10 automated tests run, 10 passed (`04_analysis_outputs/test_run_log.txt`).
- Dashboard in headless Chromium at 1100 px and 390 px: every filter option, all 8 pages, Ask the data, store drill-down. No page errors; no page overflow after one fix.
- 2,550 filter combinations calculated without invalid values.
- Clean run from the ZIP contents: pipeline, extras, reports and tests.
- Not tested: live public links, a real phone, other browsers, correctness of every filtered value beyond the reconciled ones.
- `run_all.py` run end to end; working-file comparison done; local order list checked in the browser.
- Fresh copy with generated outputs deleted, data in `data/`: README command succeeded and reproduced the same answers and experiment results.
- Served over a local web server: all report and dashboard links resolved, 8 dashboard pages loaded with no errors.
- PDF pages inspected visually; layout faults found and fixed.
