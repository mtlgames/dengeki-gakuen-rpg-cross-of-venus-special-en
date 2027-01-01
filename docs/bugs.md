# Bugs

Tick `- [x] (fixed in <build>)` once re-checked from the cited state.

## 2027-01-01 owner report - first v1.0 build, never published (ec081596)
Re-check: `python -X utf8 tools/qa_tour.py --scenes hud_swap --out work/qa/hud/tour`.

- [x] (fixed in cdd80116) graphics - bottom screen, R swaps Fighters / Helpers and STATUS / MAP - "Money" and "yen" jump between the two: the phase 7 move covered `mn09_01base` and `mn09_01base2` but not `mn09_02base` (`gfx/mainmenu.tsv`). "Play Time" on `mn09_01base2` was also wider than on the other two (`gfx/special.tsv`). All three now use the same boxes, held by a test in `tests/test_text_and_gfx.py`.

## 2027-01-01 playtest - dengeki_sp_en.nds sha1 9e717c5c506d
Evidence: `work/playtest/pt_boot-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in ec081596) step 0010-0011 - text - opening narration (black screen) - Left edge of the first character on both lines is clipped off the left margin of the screen (`O` in `Only` and `e` in `everyday` have their left pixels cut off) - "Only five minutes away from / everyday" — shortened `I00550` (`Five minutes from everyday life.`) and swept all `func_TALK_TALK_MESSAGE_CENTER_L` calls (`I00678`, `I21689`, `I03283`/`I03285`) to single-line <= 34 cells so `MsgWindow1::center()` centers cleanly; verified live in `work/qa/fix_boot/f003520.png`.
- [x] (fixed in ec081596) step 0011 - text - opening narration (black screen) - Narration auto-clears mid-sentence immediately after typing "everyday" (within 10 frames, leaving zero reading time and cutting off the rest of the sentence) - "Only five minutes away from / everyday" — shortened `I00550` to 32 chars so it finishes typing well before `waitFrame(180)`; verified live in `work/qa/fix_boot/sheet_11.png`.

## 2027-01-01 playtest - dengeki_sp_en.nds sha1 9e717c5c506d
Evidence: `work/playtest/pt_replay-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in ec081596) step 0000 - text - Character Encyclopedia (Kizuna Kasugai profile) - Line 1 of the profile slightly overlaps the left edge of Kizuna's gray portrait frame (`i` in `Dengeki` sits on top of the portrait frame border) - "Second-year at Dengeki" — updated `M01070` (`2nd-year at Dengeki ...`, 19 cells on line 1); verified live in `work/qa/recheck_zukan/final.png`.
- [x] (fixed in ec081596) step 0000-0002 - text - Character Encyclopedia (detail view header) - The `Appears In` section header label is aligned slightly too low in its gray pill bar, clipping the bottom of the descenders in `pp` - "Appears In" — shifted `Main_Zukan/mn24_01.iba` `Appears In` draw box up 2 px (`34,36,160,12`) in `gfx/zukan.tsv`; verified live in `work/qa/recheck_zukan/final.png`.

## 2027-01-01 playtest - dengeki_sp_en.nds sha1 9e717c5c506d
Evidence: `work/playtest/pt_ch02-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in ec081596) step 0004 - text - Yes/No warp confirmation box in Dengeki Gakuen: Library - prompt text overflows into the right gold border frame (`?` overlaps the border) - "Go to the world of Kino's Journey?" — swept all 65 `Menu_Warning` calls in the ROM and wrapped all 5 over-31-cell prompts (`I17219`, `I21614`, `I23517`, `I25810`, `I03301`) cleanly onto 2 lines (with matching quotes on `I17219`/`I25810`).

## 2027-01-01 playtest - dengeki_sp_en.nds sha1 9e717c5c506d
Evidence: `work/playtest/pt_ch05-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in ec081596) step 0008-0010 - text - bottom-screen party status HUD (Helpers column) - left edge of "H" in "Haruka Nogizaka" is clipped off by the nameplate border, reading like "laruka Nogizaka" - "laruka Nogizaka" — added 3 px left/right padding (`3,0,58,16`) to all 10 `*_name.iba` recipes in `gfx/config.tsv` and tuned `config_name` (`size 12`, `x-scale 0.58`) in `gfx/styles_config.tsv`, matching the Japanese sprites' padding; verified in `work/qa/bug_gfx_fixed.png`.
- [x] (waived: hand-drawn comic SFX `ゴロゴロピ～♪` painted directly across Sabato's blazer inside anime event CG art, not UI/document lettering; kept intact to avoid damaging character art, documented in READMEs) step 0006, 0008 - text - event CG (Dokuro-chan & Sabato-chan) - untranslated Japanese hand-drawn comic SFX remains inside the event CG artwork (may be an intentional art keep) - "ゴロゴロピ～♪"

## 2027-01-01 playtest - dengeki_sp_en.nds sha1 9e717c5c506d
Evidence: `work/playtest/pt_ch06-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in ec081596) step 0003 - text - Chapter 6 warp animation graphic (top screen, f000680) - "Something-or-Other" is wider than the 256px screen in that font size, clipping off the leading "S" on the left edge and trailing "r" on the right edge (the wording itself is intentional; only the horizontal clipping is an issue) - "omething-or-Othe / Tiger / Taiga Aisaka" — reduced `warp06` line font size from `27` to `21` in `gfx/video/warp.tsv` (verified all 18 warp videos <= 220 px base width); verified in `work/qa/bug_warp06_fixed.png`.
- [x] (fixed in ec081596) step 0005 - text - bottom-screen party status HUD (Helpers column) - left edge of "H" in "Haruka Nogizaka" is clipped off by the nameplate border, reading like "laruka Nogizaka" - "laruka Nogizaka" — fixed via `gfx/config.tsv` and `gfx/styles_config.tsv`.

## 2027-01-01 playtest - dengeki_sp_en.nds sha1 9e717c5c506d
Evidence: `work/playtest/pt_ch07-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in ec081596) step 0004 - text - Library warp confirmation prompt (top screen) - single-line prompt overflows the right edge of the dialog box so the closing `"` overlaps the gold border and `?` spills outside the box - `Go to the world of "Asura Cryin'"?` — wrapped `I21614` (`Go to the world of\n"Asura Cryin'"?`); verified live in `work/qa/fix_ch07_yesno/sheet_2.png`.
- [x] (fixed in ec081596) step 0007-0008 - text - bottom-screen party status HUD (Helpers column) - left edge of "H" in "Haruka Nogizaka" is clipped off by the nameplate border, reading like "laruka Nogizaka" - "laruka Nogizaka" — fixed via `gfx/config.tsv` and `gfx/styles_config.tsv`.

## 2027-01-01 playtest - dengeki_sp_en.nds sha1 9e717c5c506d
Evidence: `work/playtest/pt_ch08-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in ec081596) step 0009 - text - bottom-screen party status HUD (Helpers column) - left edge of "H" in "Haruka Nogizaka" is clipped off by the nameplate border, reading like "laruka Nogizaka" - "laruka Nogizaka" — fixed via `gfx/config.tsv` and `gfx/styles_config.tsv`.
- [x] (fixed in ec081596) step 0009 - text - bottom-screen party status HUD (Helpers column) - left vertical stroke of "M" in "Misao Minakami" is clipped off by the nameplate border, reading like "Aisao Minakami" - "Aisao Minakami" — fixed via `gfx/config.tsv` and `gfx/styles_config.tsv`.

## 2027-01-01 playtest - dengeki_sp_en.nds sha1 9e717c5c506d
Evidence: `work/playtest/pt_ch09-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in ec081596) step 0002 - text - confirm dialog (Dengeki Gakuen: Library) - Line 1 overflows past the right margin onto the gold box border (`a,` overlaps the right border frame) - `Go to the world of "Iriya no Sora,\nUFO no Natsu"?` — wrapped `I23517` (`Go to the world of\n"Iriya no Sora, UFO no Natsu"?`).
- [x] (fixed in ec081596) step 0009-0010 - text - bottom screen Helpers HUD - Helper names `Haruka Nogizaka` and `Misao Minakami` overflow their name boxes to the left, clipping the left vertical stem of `H` (reads like `laruka Nogizaka`) and the left stem of `M` - `Haruka Nogizaka`, `Misao Minakami` — fixed via `gfx/config.tsv` and `gfx/styles_config.tsv`.

## 2027-01-01 playtest - dengeki_sp_en.nds sha1 9e717c5c506d
Evidence: `work/playtest/pt_ch10-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in ec081596) step 0001 - text - dialogue (Dengeki Gakuen: Library) - Uses `wizard` (`fire wizard`), which is on `glossary.md`'s Avoid list for `魔術師` (`sorcerer`) and clashes with Kizuna calling him `fire sorcerer` on the very next line - `That fire wizard showed up last time, and it got pretty hairy. ...So what's the job now?` — swept all 7 Chapter 10 Stiyl lines (`I02235`, `I02250`, `I02254`, `I24878`, `I25005`, `I25041`, `I25195`) from `wizard` to `sorcerer` matching `glossary.md` and Base.
- [x] (fixed in ec081596) step 0007-0008 - text - bottom screen Helpers HUD - Helper names `Haruka Nogizaka` and `Misao Minakami` overflow their name boxes to the left, clipping the left vertical stem of `H` (reads like `laruka Nogizaka`) and the left stem of `M` - `Haruka Nogizaka`, `Misao Minakami` — fixed via `gfx/config.tsv` and `gfx/styles_config.tsv`.

## 2027-01-01 playtest - dengeki_sp_en.nds sha1 9e717c5c506d
Evidence: `work/playtest/pt_ch11-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in ec081596) step 0002 - text - confirm dialog (Dengeki Gakuen: Library) - Single line overflows past the right margin onto the gold box border (`?` overlaps the right border frame; also lacks quotation marks around the book title unlike Chapters 9 and 10) - `Go to the world of Kino's Journey?` — wrapped `I25810` (`Go to the world of\n"Kino's Journey"?`).
- [x] (fixed in ec081596) step 0005-0006 - text - bottom screen Helpers HUD - Helper names `Haruka Nogizaka` and `Misao Minakami` overflow their name boxes to the left, clipping the left vertical stem of `H` (reads like `laruka Nogizaka`) and the left stem of `M` - `Haruka Nogizaka`, `Misao Minakami` — fixed via `gfx/config.tsv` and `gfx/styles_config.tsv`.

## 2027-01-01 playtest - dengeki_sp_en.nds sha1 9e717c5c506d
Evidence: `work/playtest/pt_ch12-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in ec081596) step 0006 - text - bottom screen Helpers HUD - Helper names `Haruka Nogizaka` and `Misao Minakami` overflow their name boxes to the left, clipping the left vertical stem of `H` (reads like `laruka Nogizaka`) and the left stem of `M` - `Haruka Nogizaka`, `Misao Minakami` — fixed via `gfx/config.tsv` and `gfx/styles_config.tsv`.

## 2027-01-01 playtest - dengeki_sp_en.nds sha1 9e717c5c506d
Evidence: `work/playtest/pt_ch13-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in ec081596) step 0007-0010 - text - bottom-screen Fighters/Helpers HUD - long helper names overflow/clip on the left edge of their black nameplates, cutting off the left stem of `H` in Haruka Nogizaka and the left stroke of `M` in Misao Minakami - "laruka Nogizaka" / "Aisao Minakami" (clipped "Haruka Nogizaka" and "Misao Minakami") — fixed via `gfx/config.tsv` and `gfx/styles_config.tsv`.

## 2027-01-01 playtest - dengeki_sp_en.nds sha1 9e717c5c506d
Evidence: `work/playtest/pt_ch14-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in ec081596) step 0007-0013 - text - bottom-screen Fighters/Helpers HUD - long helper names clip on the left edge of their black nameplates, cutting off the left stem of `H` in Haruka Nogizaka and the left stroke of `M` in Misao Minakami - "laruka Nogizaka" / "Aisao Minakami" (clipped "Haruka Nogizaka" and "Misao Minakami") — fixed via `gfx/config.tsv` and `gfx/styles_config.tsv`.

## 2027-01-01 playtest - dengeki_sp_en.nds sha1 9e717c5c506d
Evidence: `work/playtest/pt_ch15-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in ec081596) step 0008-0009 - text - bottom-screen Fighters/Helpers HUD - long helper names clip on the left edge of their black nameplates, cutting off the left stem of `H` in Haruka Nogizaka and the left stroke of `M` in Misao Minakami - "laruka Nogizaka" / "Aisao Minakami" (clipped "Haruka Nogizaka" and "Misao Minakami") — fixed via `gfx/config.tsv` and `gfx/styles_config.tsv`.

## 2027-01-01 playtest - dengeki_sp_en.nds sha1 9e717c5c506d
Evidence: `work/playtest/pt_ch16-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in ec081596) step 0003-0010 - text - location banner - `Chapter 16 Zetsumu's Castle: Graveyard` crowds the right edge of the red location ribbon so the final `d` in `Graveyard` overlaps the dark/gold inner right border trim - "Chapter 16 Zetsumu's Castle: Graveyard" — trimmed colon (`Chapter 16 Zetsumu's Castle Graveyard`, 37 cells) in `I30714`/`I37823`, pulling `d` 6 px clear of the gold trim.

## 2027-01-01 playtest - dengeki_sp_en.nds sha1 9e717c5c506d
Evidence: `work/playtest/pt_zukan_book-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (waived: 38-cell measured `synopsis` budget in `docs/boxes.tsv`; no glyphs are clipped and all characters sit cleanly inside the book page margin) step 0000-0001 - text - Book Encyclopedia Synopsis box - longest synopsis lines touch or slightly cross the decorative gray right inner border line by ~1-3px (nothing is clipped, all glyphs remain legible inside the page margin) - `"Mourning." The long-awaited new series` (`Crimson/Romance`), `A boy finds this mysterious message on` (`Red No. 9 [Servitude]`), `do you meet at private Chitosei High's` (`The Lovely Aisaka Syndrome`)
