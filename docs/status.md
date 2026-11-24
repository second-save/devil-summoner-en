# Status

## Done
- First-pass script for everything (see README), VWF in all main renderers.

## Done 2026-11-24: story + NPC quality pass
- 264 of 1,025 lines revised by 5 reviewer agents (~40 meaning errors fixed, honorifics removed, demon names
  full in dialogue); EVE space after: EVFILE_0 2,080 B free, EVFILE_1 4,058, MESFILE 4,396.
- Not built: the original Track 1 .bin is missing from the disc folder, so build_disc.py fails; not emulator-tested.
- Open doubts (in work/review/*_notes.md, gitignored): Inaruna 06#20, soldier 05#22, 09#64 baby/expecting.

## Done 2026-11-24: demon-talk quality pass
- 15 reviewer agents, one per personality: 1,320 of 6,652 lines revised; every COMBDATA file keeps >=14 KB free.
- review.py now rejects dropping an [NL] that followed [WAIT] (the game keeps the cursor after [WAIT];
  vwf_wrap.wrap restarts the line there, so only the old break is known safe).
- Polish list: CLD_F いちごタンメン mishearing pun (chunks 10/11, also CYNI/SLM replies) still weak in English;
  sword name [NAME]ようおうはけん = "Kingslay" unverified (NBL_M 15#247).

## How the pass works
- `python3 tools/review.py export` → `work/review/00..09.tsv` (00-03 EVFILE_0, 04-06 EVFILE_1, 07 EVFILE_2, 08-09 MESFILE).
- Reviewers write `NN_rev.tsv` + `NN_notes.md`; `review.py apply NN` merges into translations/; then `tr.py sync`,
  `build_disc.py`, fold new terms from the notes into `glossary.md`.
- Space: EVFILE_0 has ~2 KB free, so chunks there have small growth budgets.

## Next
1. Rebuild + in-game check once Track 1 .bin is back.
2. Gaps: hero default names (2/6), name-entry screen, `csv/embedded.csv`, NORMCOM fixed-width ASCII drawer.
