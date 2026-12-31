# Dengeki Gakuen RPG: Cross of Venus Special English translation

Unofficial English fan translation of **Dengeki Gakuen RPG: Cross of Venus Special** (Nintendo DS, ASCII Media Works, 2011 — `TPGJ` 3D re-release): the source text, graphics recipes, and tools that build the patch.

This repository holds no game data you can play; you need your own dump of the Japanese game. Do not share pre-patched ROMs.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue, story, side stories | Translated (all 16 main chapters and 3 S-chapters) |
| Menus, items, skills, cards, encyclopedias, tutorials, system messages | Translated (4-difficulty settings, Boss Rush, Scene Replay, Dump minigame; full names kept via narrow letters where lists are tight; unreachable developer menu `Main_Debug.pack` and unused short-story files left in Japanese) |
| Title screen, logos, 3D map signs & posters, 220 book covers, 125 Core/Unit cards, chapter cards | Translated (1,069 pictures generated on the player's ROM from recipes in `gfx/*.tsv`) |
| Name & password entry | Translated (English ABC & QWERTY keyboards, 8-letter names, 13-letter case-insensitive passwords; kana/kanji puzzles rebuilt in English) |
| Videos, voiced lines, credits roll, DS home-menu banner | Translated (30 fps opening move plates, all 18 word-tunnel videos, ending credits, and DS banner in English; voiced Japanese audio kept) |

Current progress: [docs/status.md](docs/status.md).

## Base ROM

Apply the patch to (or build from) a clean Japanese dump of **Dengeki Gakuen RPG: Cross of Venus Special (Japan)** (`DENGEKIRPGSP` / `TPGJ`):

- **Size:** `268,435,456` bytes (256 MiB)
- **CRC32:** `769BE427`
- **MD5:** `b22cef18ab985f864857e52cbcd36f40`
- **SHA-1:** `0f93dae4a254f6bb8e17d7d7f96c23a9ea261db6` (enforced by `rom.sha1`)

## Emulators & known issues

- **Tested in:** DeSmuME (QA fork `qa-6`) and melonDS 1.1 (JIT disabled).
- **Cold boot:** Always start the patched ROM from a fresh cold boot (savestates from the Japanese ROM are incompatible). Existing Japanese `.sav`/`.dsv` saves load with the hero named `"Dengeki"`.
- **Known issues:**
  - Ten encyclopedia book covers (`gyaruge-`, `earieru`, `sizunosanntokono`, `rinngu-rinnku`, `twuittiseru`, `kurenaihakurenai`, `nekomimito-sann`, `natuki`, `egcombat`, `mizutama`) show flat-colour repairs beside the English title where Japanese lettering overlapped background art.
  - Three tiny convention posters on the Chapter 14 3D map (`Rpg_Map_Map014`) had illegible original lettering and carry fitting English titles (`SUMMER GIRLS`, `Bunny & Bear`, `LOVE`).
  - Hand-drawn manga sound-effect art (`ゴロゴロピ～♪`) painted over Sabato's uniform in the Chapter 5 event CG illustration is left intact to avoid damaging the artwork.
  - The unreachable developer menu (`Main_Debug.pack`) and unused short-story pages removed from Special are left in Japanese.
  - Honorifics (`-san`, `-kun`, `-chan`, `-sama`, `-sensei`) are kept with Western name order, encyclopedia tabs retain the game's `A, Ka, Sa, Ta, Na, Ha, Ma, Ya, Ra, Wa` data order, the fourth difficulty is named *Dengeki*, and Chapter 6's title intentionally reads *Something-or-Other Tiger* to avoid spoiling its floor puzzle.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `gfx/` | Graphics and video redraw recipes (`*.tsv`, drawn onto the player's ROM at build time). |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, QA, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build from your own dump

Needs Python 3.12+, [ffmpeg](https://ffmpeg.org) on the PATH and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/dengeki-gakuen-rpg-cross-of-venus-special-en
cd dengeki-gakuen-rpg-cross-of-venus-special-en
git config core.hooksPath tools/hooks
python -m pip install ndspy==4.2.0 numpy pillow numba pytest
# copy your dump to: rom/dengeki_sp.nds
#   (268,435,456 bytes, CRC32 769BE427, MD5 b22cef18ab985f864857e52cbcd36f40,
#    SHA-1 0f93dae4a254f6bb8e17d7d7f96c23a9ea261db6; see rom.sha1)
python -X utf8 tools/build.py                          # -> build/dengeki_sp_en.nds
python -X utf8 tools/check.py                          # fast tests + text lint
python -X utf8 tools/check.py --slow                   # includes the full rebuild with a dump
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is ASCII Media Works' and is included only
so the translation can be checked against it. Dengeki Gakuen RPG: Cross of Venus Special is (c) 2011 ASCII Media Works;
this project is not affiliated with them. Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, Gemini by Google). Corrections are very welcome.
