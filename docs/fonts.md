# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `data/newfont.bin` | player's original TPGJ ROM | proprietary game asset | no standalone distribution | dialogue and UI | Existing 6 px ASCII. Draw backslash at 5C, copy `<` into DEL for escaped text, and draw 4 px / 3 px narrow-letter glyphs into unused kanji slots (`tools/narrow.py`). |
| `fonts/FiraSans-ExtraBold.ttf`, `fonts/FiraSansCondensed-Bold.ttf`, `fonts/FiraSansExtraCondensed-Bold.ttf` | Fira Sans 4 (github.com/google/fonts, `ofl/firasans*`) | OFL 1.1, `fonts/OFL-FiraSans.txt` | yes, as drawn letters | `tools/redraw.py`, `tools/opening.py`, `tools/warp.py`: titles, menus, buttons, cards, covers, signs, videos (`gfx/styles*.tsv`) | drawn at 4x and reduced; no change to the files |
| `fonts/CrimsonText-Bold.ttf`, `fonts/CrimsonText-BoldItalic.ttf`, `fonts/CrimsonText-SemiBold.ttf` | Crimson Text (github.com/google/fonts, `ofl/crimsontext`) | OFL 1.1, `fonts/OFL-CrimsonText.txt` | yes, as drawn letters | `tools/redraw.py`: book covers and serif titles (`gfx/styles_books.tsv`) | drawn at 4x and reduced; no change to the files |
