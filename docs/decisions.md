# Decisions

## 2026-11-24
- **Goal**: replace the existing English patch (Janos42us/SMT-DS-Saturn-EN-Patch, which the user describes as
  Google-Translate quality) with this project's own script. That repo publishes no tools, source or script and has
  no license, only PPF releases and cheat codes; none of its text is used here. Credit for prior work goes in the README.
- **Honorifics**: none; Western name order. (Options: none / keep -san etc. Reason: matches Atlus's English SMT releases.)
- **Romanization**: Atlus's official English spelling where one exists (Kuzunoha, Sid Davis, Victor, Madame Ginko),
  otherwise Hepburn without macrons (Kyoji). (Options: Atlus official / plain Hepburn.)
- **Approval**: pre-approved; run the review pass and report at the end.
- **Order**: 1) quality pass on story + NPC script, then demon talk; 2) remaining gaps (default names,
  name-entry screen, `csv/embedded.csv`, NORMCOM fixed-width drawer).
- **Method**: parallel reviewer agents on `tools/review.py` chunks, brief in `docs/review-brief.md`.
