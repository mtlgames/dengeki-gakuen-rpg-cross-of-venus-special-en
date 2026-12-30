# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `data/newfont.bin` | player's original CX9J ROM | proprietary game asset | no standalone distribution | dialogue and UI | Existing 6 px ASCII. Draw backslash at 5C and copy the less-than glyph into the DEL slot for escaped text. |
| `data/font15_1.bin` | player's original CX9J ROM | proprietary game asset | no standalone distribution | short story reader | Generate the first 94 cells in the build from the player's menu font, turned a quarter (12×6), since the DS is held sideways there. No font dump is tracked. Check the final delta with patchaudit. |
| `fonts/FiraSans-ExtraBold.ttf`, `fonts/FiraSansCondensed-Bold.ttf`, `fonts/FiraSansExtraCondensed-Bold.ttf` | Fira Sans 4 (github.com/google/fonts, `ofl/firasans*`) | OFL 1.1, `fonts/OFL-FiraSans.txt` | yes, as drawn letters | `tools/redraw.py`: titles, menus, buttons, cards, signs (`gfx/styles*.tsv`) | drawn at 4x and reduced; no change to the files |
