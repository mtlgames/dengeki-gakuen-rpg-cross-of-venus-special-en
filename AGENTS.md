# Dengeki Gakuen RPG: Cross of Venus Special (NDS) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: the `SKILL.md` in the folder `python tools/skill.py` prints). Read it before ROM, text or QA work.

## Commands (run from repo root; build, warp and release arrive with their phases, see docs/status.md)
- Build:    `python -X utf8 tools/build.py`    -> build/dengeki_sp_en.nds (checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`    (tests + lint; the pre-commit hook runs this)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/dengeki_sp_en.nds --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Doctor:   `python -X utf8 tools/doctor_check.py` (setup check; smokes the original dump)
- Warp:     `python -X utf8 tools/skill.py emu.py build/dengeki_sp_en.nds --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='<name>'" --frames 900 --sheet` (scenes: `tools/debug/scenes.tsv`; never ask the user to play to a scene)
- Release:  `python -X utf8 tools/release.py --version X.Y` (patch + verify; never publish without the user)
- Clean:    `python -X utf8 "$(python tools/skill.py)/scripts/clean.py"` (published projects: lists rebuildable/downloadable files; `--yes` deletes)
- New clone: `git config core.hooksPath tools/hooks`

## Paths
- Original ROM: `rom/dengeki_sp.nds` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: this repo's own copy in `tools/desmume/` (DeSmuME QA fork, release `qa-6`, https://github.com/mtlgames/desmume/releases/download/qa-6/desmume-qa-219209b-win64.zip; gitignored; refetch with the skill's `fetch_emu.py desmume --version qa-6`). Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.
- Base game's repo: `../dengeki-gakuen-rpg-cross-of-venus-en` (same engine; its RE notes, tools, glossary and script are the starting point here). Read and copy from it, never edit it: another run works there.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Other projects share this machine: when `emu.py` says "machine was 100% busy", rerun later with fewer jobs before suspecting the ROM.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
