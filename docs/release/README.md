# Dengeki Gakuen RPG: Cross of Venus Special (NDS) — English Translation v{VERSION}

Unofficial English fan translation patch for **Dengeki Gakuen RPG: Cross of Venus Special**
(Nintendo DS, ASCII Media Works, 2011 — `TPGJ` 3D re-release, not the original 2009 `CX9J` release).

This archive contains only an xdelta3 patch and this README. No game ROM or copyrighted game data is included.
Do not share pre-patched ROMs.

## Translation status

| Part | Status |
|---|---|
| Dialogue, story, side stories | Translated (all 16 main chapters and 3 S-chapters) |
| Menus, items, skills, cards, encyclopedias, tutorials, system messages | Translated (4-difficulty settings, Boss Rush, Scene Replay, Dump minigame; full names kept via narrow letters where lists are tight) |
| Title screen, logos, 3D map signs & posters, 220 book covers, 125 Core/Unit cards, chapter cards | Translated |
| Name & password entry | Translated (English ABC & QWERTY keyboards, 8-letter names, 13-letter case-insensitive passwords; puzzles adapted to English) |
| Opening movie, 18 word-tunnel videos, credits roll, DS home-menu banner | Translated (30 fps opening move plates, word tunnels, ending credits, and DS banner in English; voiced dialogue audio remains Japanese) |

## Base ROM & verification

Apply the `.xdelta` patch to a clean, untrimmed Japanese dump of **Dengeki Gakuen RPG: Cross of Venus Special (Japan)** (`TPGJ`):

- **Base ROM:** {BASE}
- **Base ROM MD5:** `b22cef18ab985f864857e52cbcd36f40`
- **Patched ROM:** {PATCHED}

## How to patch

Use [xdelta UI](https://www.romhacking.net/utilities/598/), [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher),
[RomPatcher.js](https://www.marcrobledo.com/RomPatcher.js/), or `xdelta3` on the command line:

```sh
xdelta3 -d -s dengeki_sp.nds Dengeki_Gakuen_RPG_Special_EN_v{VERSION}.xdelta dengeki_sp_en.nds
```

## Emulators & cold-boot note

- **Tested in:** DeSmuME (QA fork `qa-6`) and melonDS 1.1 (JIT disabled).
- **Cold boot required:** Start the patched ROM from a fresh cold boot. Savestates created on the Japanese ROM carry old code/VRAM and will break. Existing Japanese `.sav`/`.dsv` save files can be loaded; any Japanese hero name is automatically displayed as `"Dengeki"` because the English name table contains Latin characters only.

## Known issues & translation notes

- **Honorifics & names:** Japanese honorifics (`-san`, `-kun`, `-chan`, `-sama`, `-sensei`) are kept with Western name order. Official English titles and spellings are used where published. The fourth difficulty setting is named *Dengeki*.
- **Puzzles:** Kana/kanji puzzles are adapted to English (Chapter 5 levers and wall plates spell `Excalibolg`, Chapter 6 floor tiles spell `PALMTOP`, Chapter 7 passwords are `Meioutei`, `Asura Machina`, and `Belial Doll`, Chapter 9 stone reads `GUTS`). Chapter 6's title intentionally reads *Something-or-Other Tiger* to avoid spoiling its puzzle.
- **Encyclopedia tabs:** Book/character encyclopedia tabs keep the game's Japanese alphabetical data order (`A, Ka, Sa, Ta, Na, Ha, Ma, Ya, Ra, Wa`).
- **Book covers & event art:** Ten encyclopedia book covers (`gyaruge-`, `earieru`, `sizunosanntokono`, `rinngu-rinnku`, `twuittiseru`, `kurenaihakurenai`, `nekomimito-sann`, `natuki`, `egcombat`, `mizutama`) have flat-colour fills beside the English title where Japanese lettering overlapped background art. Three tiny convention posters on the Chapter 14 map had illegible originals and carry fitting English titles (`SUMMER GIRLS`, `Bunny & Bear`, `LOVE`). Hand-drawn manga SFX (`ゴロゴロピ～♪`) painted over Sabato's uniform in the Chapter 5 event CG illustration is kept intact.
- **Unreachable debug menu:** The leftover developer menu (`Main_Debug.pack`) and unused short-story pages removed from Special cannot be opened in normal gameplay and are left in Japanese.
- **Voiced lines:** Japanese voice audio (`.ahx`/`.adx`) is kept intact.

## Credits & disclosure

- **Tools & translation:** Dengeki Gakuen RPG: Cross of Venus Special English translation project (`mtlgames/dengeki-gakuen-rpg-cross-of-venus-special-en`, MIT Licence).
- **Fonts used for redrawn graphics & videos:** Fira Sans (OFL 1.1) and Crimson Text (OFL 1.1).
- **AI assistance:** This translation was produced with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, Gemini by Google). Bug reports and wording corrections are very welcome on GitHub.

*Dengeki Gakuen RPG: Cross of Venus Special* is (c) 2011 ASCII Media Works / Dengeki Gakuen RPG Project. This is an unofficial fan translation and is not affiliated with the copyright holders.
