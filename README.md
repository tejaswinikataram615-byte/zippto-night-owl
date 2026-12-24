# Zippto Night Owl
Do late-night (00:00-04:00 IST) grocery orders make money? India AI Open Round 2.

- Dashboard: https://tejaswinikataram615-byte.github.io/zippto-night-owl/02_dashboard/
- Report and CFO memo: https://tejaswinikataram615-byte.github.io/zippto-night-owl/05_reports/
- SQL: `outputs/m3/queries.sql` (combined), `01_source_code/queries_clean.sql`, `01_source_code/queries_questions.sql`

## Reproduce
Put the organiser's data files in `data/` (they are not published here). Needs Python 3.11+ and Node.js (one test).

    pip install -r requirements.txt
    python run_all.py --data data

LibreOffice is needed to rebuild the memo PDF.


## AI use
Claude (an AI assistant) wrote the pipeline, SQL, dashboard, tests, report and memo wording, and SDD Section 17, using the supplied data, questions and SDD. Reported numbers come from executed code. See `03_documentation/M7_AI_judgment_note.md`.
