# Final checklist (updated 24 December 2026)
| Requirement | Status |
|---|---|
| One command rebuilds everything (`python run_all.py --data data`) | PASS |
| M1 cleaning, log, reconciliation | PASS |
| D7 orders_working.xlsx review | PASS: same orders and values as orders.csv; 1,340 fewer duplicate copies |
| M2, M3 (12 answers, queries.sql), M4 | PASS |
| M5 dashboard filters and pages | PASS locally |
| Order list | PASS locally; not published (brief with any publishing rule not supplied) |
| M6 one-page CFO memo | PASS |
| Bonus (simple versions) | PASS |
| 10 automated tests | PASS |
| Fresh-copy reproduction from README | PASS (same environment, packages already installed) |
| Local link check of report and dashboard | PASS |
| AI disclosure consistent in README, reports and M7 note | PASS (wording); NEEDS MY CONFIRMATION (other AI tools) |
| Cleaned order-level dataset | PENDING: excluded. No requirement found in the SDD, questions.md or public rules; permission to publish unknown until the brief is checked |
| Stack differs from SDD proposal (SQLite, static HTML) | PASS: SDD 16.1 D10 calls the Section 3 stack a proposal only; difference documented in Section 17 |
| config.yaml (SDD 5.3) | PENDING: not built; settings are in the SQL and scripts; public rules do not ask for it |
| M7 AI note: four confirmations | NEEDS MY CONFIRMATION |
| SDD Section 17 | PENDING: figures match the project outputs; no original Section 17 to compare (SDD PDF ends at Section 16) |
| Public rules (https://acciojob.com/aiopen/rules): deadline 26 Dec 11:59 PM IST | noted |
| Three-line description | PASS: final text in SUBMISSION_LINKS.md, figures match results |
| GitHub upload package (structure, credential scan) | PASS: scanned and tested from the ZIP |
| GitHub Pages files | PASS locally: relative paths work on a local web server |
| Rules: repository and live link submitted | PENDING: upload and live link outstanding |
| Repository started after 21 December | NEEDS MY CONFIRMATION: page shows 1 commit; its date could not be read |
| Own work, solo entry, explain in AI walkthrough | NEEDS MY CONFIRMATION |
| Round 2 brief (problem statement) compliance | PENDING: brief not found in uploads or the data ZIP |
| GitHub upload, Pages, logged-out link test | PENDING |

**Project is not complete until the public links work.**

## Round 2 brief comparison
The Round 2 brief itself was not supplied. Checked only against questions.md, the dataset README, the supplied SDD and the public rules page.

| Item | Status |
|---|---|
| 12 questions and definitions in questions.md | PASS |
| M1-M7 as described in the SDD | PENDING: M7 confirmations and public order list; rest PASS |
| Anything else the brief requires (format, weights, publishing limits) | PENDING: cannot verify |

## Last verification (24 December 2026)
ZIP extracted to a clean folder: Python files compile, the combined SQL reproduces 12 of 12 answers, one-command run and 10 tests pass. GitHub: the stored copy available (05:44 UTC) showed only a README and 1 commit.
Final rerun from the ZIP: run_all and 10 tests pass; answers, experiment and sensitivity reproduced; report PDF key figures match.
