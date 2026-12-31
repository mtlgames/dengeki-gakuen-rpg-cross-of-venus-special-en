# Visual-QA reviewer brief - Dengeki Gakuen RPG: Cross of Venus Special (NDS)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text.
- When something looks wrong, compare with the paired Japanese twin on the right (when provided). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Check every Yes/No prompt, selection box, menu row, name plate, number field, book cover, card, 3D map sign/poster,
  and Special-exclusive UI (4 difficulties, Boss Select, Scene Replay, Dump minigame) carefully.

## Judge
An `issue` is any of:
- Japanese still visible (except standing non-bugs listed below);
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout defects: a cursor or icon covering a letter; two choices joined on one line or under one cursor; a page
  whose first row is blank; text left over from the previous entry or screen (a name plate or line end not erased);
  a credits or list line cut at a page edge; Japanese pixels left beside English;
- a list whose entries open a detail view (item, card, book, character, skill) with no opened entry on the sheet
  (unless that sheet specifically covers the list/filter/confirm step and another sheet covers the detail view);
- a name that differs from `glossary.md` (exact spelling; honorifics `-san`, `-kun`, `-chan`, `-sama`, `-sensei`
  are intentionally kept per D1).

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet;
- NDS dual-screen stacking (top 256×192 above bottom 256×192, or zoomed crops of a single screen/box);
- Encyclopedia tabs (`zukan_book`): tabs intentionally read `A, Ka, Sa, Ta, Na, Ha, Ma, Ya, Ra, Wa` matching the
  game's Japanese alphabetical data order (T6);
- Attribute icons (`N, F, L, M` for Neutral, Fight, Love, Mind in 16×16 badges, per T5);
- Fourth difficulty is intentionally named "Dengeki" (T12);
- Narrow letters (4 px or 3 px wide) in tight card/book/battle/speaker list rows so full names fit without
  abbreviation (T11);
- Chapter 6 title and word tunnel intentionally read "Something-or-Other Tiger" (avoiding spoiling the "PALMTOP"
  floor puzzle, T7/T10);
- "Dengeki" is the default protagonist name when a save has no English name (T1), and `WWWWWWWW` / `A` are deliberate
  stress-test names in stress-save sheets;
- Official Japanese honorifics (`-san`, `-kun`, `-chan`, `-sama`, `-sensei`, `-senpai`) are intentionally kept (D1);
- On `tutorials` thumbnail `15_1`, the miniature Status thumbnail is unreadable mush in the original too;
- On `zukan_event` (Event Encyclopedia), there is no separate sub-screen: the top screen immediately displays the
  full-size Event CG for whichever thumbnail is selected on the bottom screen (identical to the original);
- On `videos_opening_1` (logo), the small katakana furigana reading under "SPECIAL" was intentionally removed per T3
  (matching the title logo);
- On chapter full-screen overview sheets (`ch*/sheet`, `name_roundtrip/sheet`, `minigame_4/sheet`, `errand_*/sheet`),
  dialogue text is verified at 2× zoom on the sibling `*/dialogue` sheet; judge `*/sheet` on layout, name plates,
  portraits, chapter banners, and bottom HUD;
- On `stress_max_cards/sheet`, `stress_max_menus/sheet`, and `stress_min_menus/sheet`, small narrow-font card names,
  load slots, nameplates, and HUD readouts are verified at 2× zoom on the sibling `*/crops` sheet;
- On `battle_normal/sheet`, the rotated vertical card names on the bottom screen are verified at 2× zoom on `battle_normal/crops`;
- On `battle_normal` and `battle_boss_victory`, DebugMenu battle setup assigns random attribute pairs (N/F/L/M) to the
  four demo cards on each boot, so different attribute combinations between the EN and JP runs are RNG (not a badge swap);
- On the bottom-screen red location strip (`map` group), English location banners are intentionally left-aligned
  across all maps (the Japanese original manually padded a few short school-room names with spaces).

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
