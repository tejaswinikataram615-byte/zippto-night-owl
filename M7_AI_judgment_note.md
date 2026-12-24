# M7: AI judgment note (DRAFT FOR MY REVIEW)
**AI use.** Claude (an AI assistant) wrote the pipeline, SQL, dashboard, tests, report and memo wording, and SDD Section 17, using the supplied data, questions and SDD. Reported numbers come from executed code.

**Checks.** The 12 answers were recomputed in pandas; raw rows reconcile with the cleaning log; a hand-made fixture tests edge cases; all 2,550 dashboard filter combinations were run. The same AI wrote both implementations, so they could share a wrong assumption.

**Where AI was wrong.** The AI's first build of this package marked the experiment module PASS although it lacked the placebo check, margin per night order, the NIGHT15 comparison and weekly intervals required by SDD 9.1. A second review against the SDD found this, and they were added.

**Also noted.** Earlier profiling treated pre-launch night-hour rows as a possible anomaly; they are refund rows stamped later than their orders (SDD 16.2).

## Needs my confirmation (delete each tag once true)
- [CONFIRM] I reviewed the 12 answers and their definitions.
- [CONFIRM] I agree with the CFO memo's recommendation.
- [CONFIRM] I described above any other AI tools I used.
- [CONFIRM] What I personally checked:
