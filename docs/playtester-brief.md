# Playtester brief - Dengeki Gakuen RPG: Cross of Venus Special (NDS)

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test), a session dir of your own, and a goal ("play through Chapter 1 intro, field exploration, menus, and first battle"). Optional: `--sav` (a stage save; preferred, it survives rebuilds) or `--state` (taken on the same build!) to start near the scene.
- Turn budget (default 25 calls per chapter/slice). Stop at the goal or the budget, whichever comes first.
- Genre notes from this file's last section, and `glossary.md` for names.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 tools/skill.py play.py SESSION --rom ROM --wait 900          # once: cold boot, step 0000
python -X utf8 tools/skill.py play.py SESSION --rom ROM --state STATE --wait 30  # start from state
python -X utf8 tools/skill.py play.py SESSION a                             # press A, wait 60 frames
python -X utf8 tools/skill.py play.py SESSION "right*45"                    # hold right 45 frames (walk)
python -X utf8 tools/skill.py play.py SESSION a a a --gap 120 --every 40    # cutscene: several pages, sheets
python -X utf8 tools/skill.py play.py SESSION --back 2                      # undo 2 steps (wrong choice, stuck)
```
Each call prints one PNG path (512×768 = top + bottom NDS screens at 2× zoom). Read that PNG, then decide the next press. Never read a PNG in the same batch of tool calls as the command that makes it.
- NDS: tap with `T<X>,<Y>`, the pixel straight off the 512×768 shot (bottom screen is y 384..767); hold with `"T80,724*30"`. Use `--ruler` if a tap misses.
- One to four presses per call. Batch presses only on a screen you understand (advancing known dialogue); on a new screen, press once and look.
- Typed text: if a box is still filling, call again with `--wait 60`. A press while text types completes the page instead of advancing; check the next shot before pressing again.
- Long dialogue and cutscenes: batch A presses with `--gap 90`..`140` and `--every 40`..`60` so every page appears in a contact sheet, and read the sheets!
- `--back` then a replay reuses the step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try B, X, start, then `--back` and take another path. Note it in the report if a real player would get stuck too.

## Watch for (each shot)
- Japanese left on screen (in text OR graphics/banners/cards/menus); garbage or missing glyphs; text clipped by or spilling out of its box; a line cut mid-word, a page ending mid-sentence, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from `glossary.md` (note: Japanese honorifics `-san`, `-kun`, `-chan`, `-sama`, `-sensei` are intentionally kept; Western name order), a menu label that doesn't say what the option does, a choice whose answer doesn't match the question, broken `%NAME%` substitution.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Genre notes (Dengeki Gakuen RPG: Cross of Venus Special)
- **Controls:**
  - `A`: confirm / advance dialogue / talk to NPCs / attack in battle.
  - `B`: cancel / back out of menus / hold to dash on 3D field.
  - `X`: open Pause Menu on field (Items, Formation, Special Moves, Status, Dengeki Cards, Save, Settings); Special Move in battle.
  - `D-pad`: move on 3D field / navigate menus / move in 2D side-scrolling action battle.
  - `L`/`R`: cycle characters in Status/Waza menus, switch encyclopedia tabs, switch battle cards.
  - `START`: confirm name entry (the confirm box opens on **No**: press `left`, then `A`!), pause in battle.
  - `SELECT`: switch ABC / QWERTY keyboard pages on Name/Password entry.
- **Special-specific features:**
  - 3D maps (with signs, doors, wall plates, floor tiles, posters).
  - 4 difficulty levels in Settings: Easy, Normal, Hard, Dengeki.
  - Casino includes 4 minigames (incl. Dump card game).
  - Editorial Office Boss Rush (`boss_rush`) and Character Zukan Scene Replay (`zukan_char`).
  - Short Story Reader (`Gakuen_Tanpen`) was removed in Special.
- **Standing design choices (NOT bugs):**
  - Encyclopedia tabs (`A, Ka, Sa, Ta, Na, Ha, Ma, Ya, Ra, Wa`): Japanese alphabetical order matching game data.
  - Attribute icons: `N, F, L, M` (Neutral, Fight, Love, Mind).
  - Narrow letters (4 px or 3 px wide) in tight list rows so full names fit without abbreviation.
  - Chapter 6 title reads "Something-or-Other Tiger" (avoids spoiling the "PALMTOP" puzzle).
  - Official honorifics (`-san`, `-kun`, `-chan`, `-sama`, `-sensei`, `-senpai`) are intentionally kept.
- Check dialogue boxes, speaker nameplates, chapter title cards, map location banners, choices, pause menus, and any battle/HUD screens you reach.

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.dst`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it (`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage, wrong name), wording (reads badly, misleading).
If you found zero issues, write `None.` under `### Issues`.
### Notes
Controls and screens learned, for the next playtester.
