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

## 2026-12-02
- **Place names in fixed slots** (assistant's call, to confirm): 3D window and automap take 10 characters
  (translations/locations.json: "Shrine" for 氷川神社, "Hospital" for 臨海病院, "Ginza" for 矢来銀座);
  save/load copies take 8 (translations/locations_short.json, squeezed forms like "CasaInui", "MtKasagi").
  City map and save-screen wards drop "Ward" (Asahi, Rinkai, ...). Engine fix that would lift the 8-char cap:
  re-frame the 4-word copies in LOAD 0x0602A8C8 / SAVE 0x0602AD28.
- **Name entry: proper Latin names** (user, 2026-12-02; the other option was full-width KANJI.FON letters, wide
  in dialogue). A picked Latin letter puts the proportional FONT16 glyph in its name slot with a per-slot width;
  lowercase added to the Latin page. Default address in English (Hirasaki / Asahi); the address fields stay 3 slots
  (the engine terminates them after 3 everywhere), so the default packs up to 3 letters a slot ("Hir|as|aki",
  "As|ahi", string ids 0x7F01+); the city banner drops 市/区. Typed fields stay 4 letters each (one letter per slot).
