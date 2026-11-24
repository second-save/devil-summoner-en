# Status

## Done
- First-pass script for everything (see README), VWF in all main renderers.

## In progress (2026-11-24): story + NPC quality pass
- `python3 tools/review.py export` → `work/review/00..09.tsv` (00-03 EVFILE_0, 04-06 EVFILE_1, 07 EVFILE_2, 08-09 MESFILE).
- Reviewers write `NN_rev.tsv` + `NN_notes.md`; `review.py apply NN` merges into translations/; then `tr.py sync`,
  `build_disc.py`, fold new terms from the notes into `glossary.md`.
- Space: EVFILE_0 has ~2 KB free, so chunks there have small growth budgets.

## Next
1. Demon-talk quality pass (15 personalities), same tool extended to COMBDATA.
2. Gaps: hero default names (2/6), name-entry screen, `csv/embedded.csv`, NORMCOM fixed-width ASCII drawer.
