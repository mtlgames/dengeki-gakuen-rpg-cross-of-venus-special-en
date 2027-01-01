# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-31 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western name order (given name first). Owner's standing answer. |
| D2 | 2026-12-31 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. Owner's standing answer. |
| D3 | 2026-12-31 | Credits | stay Japanese, translate | English. Owner's standing answer. |
| D4 | 2026-12-31 | Abbreviations | engine work first (default), abbreviate | Skill default (not asked): full names and terms, engine work before shortening. |
| D5 | 2026-12-31 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version. Owner's standing answer. |
| D6 | 2026-12-31 | Specs and plans | need approval, pre-approved | Pre-approved: go through every checkpoint without asking. |
| D7 | 2026-12-31 | Existing saves or savestates | - | None provided; build the debug tool as usual. |
| D8 | 2026-12-31 | Review agent | claude, codex, opencode, antigravity | `codex` through the skill's `review_agent.py`. Replaced by D12. |
| D9 | 2026-12-31 | Publishing | - | No GitHub release and no change to the repo's visibility: the run ends at a built and verified release zip. Lifted by D14. |
| D10 | 2026-12-31 | Phase handoff | local checkpoint or push | The harness asks for a commit and push to main at each phase boundary. D9 remains in force. |
| D11 | 2026-12-31 | Relation to the base game's repo | start over, reuse | Agent's default (not asked): reuse formats, tools, glossary and matching lines from `../dengeki-gakuen-rpg-cross-of-venus-en`, so both games read the same. Read-only: a separate run owns that repo. |
| D12 | 2026-12-31 | Review agent from phase 7 on | - | `antigravity:gemini-4-neon-high` through `review_agent.py` (harness setting; replaced by D13). |
| D13 | 2026-12-31 | Review agent from phase 8 on | - | `claude:claude-sonnet-5-6` through `review_agent.py` (harness setting; wins over earlier entries). |
| D14 | 2027-01-01 | Publishing v1.0 | package as v1.1 after a re-tour | The owner asked to release the status bar fix as v1.0, skip the visual re-tour (waived in `qa_gate.py` for build cdd80116 only), publish and clean up. Published like the sibling repos: public repo, GitHub release. |

## Defaults chosen while translating

Chosen by the agent, not asked. The owner can overrule any of them. T1 to T11 follow the base game's repo.

| # | Date | Question | Choice and reason |
|---|---|---|---|
| T1 | 2026-12-31 | Name and password entry | English keyboard, ABC and QWERTY pages. Names up to 8 letters, passwords up to 13; the case typed doesn't matter for passwords. A Japanese save loads with the hero named "Dengeki", since its name has no English letters. |
| T2 | 2026-12-31 | Kana and kanji puzzles | Rebuilt so they can be solved in English: chapter 5 levers and wall plates spell Excalibolg (Ex, c, a, li, bo, l, g), the chapter 6 floor letters spell PALMTOP, chapter 7 passwords are Meioutei, Asura Machina and Belial Doll, the chapter 9 stone reads GUTS. |
| T3 | 2026-12-31 | Title logo | "Cross of Venus" and "Special" were already English. The small Japanese line above them reads DENGEKI GAKUEN RPG; the katakana reading below is gone. |
| T4 | 2026-12-31 | Book titles, covers | Official English titles where one was published, otherwise translated. D5 covers the pictures of books too: every cover in the encyclopedia, every Core and Unit card and the posters in the maps have their title in English, over a small repair of the art. Three posters of map 14 have logos too small to read; they got a wording that fits the picture (SUMMER GIRLS, Bunny & Bear, LOVE). |
| T5 | 2026-12-31 | Attribute icons | N, F, L, M for Neutral, Fight, Love, Mind: the icons are 16 pixels wide, and the menus spell the words out. |
| T6 | 2026-12-31 | Encyclopedia tabs | The Japanese order stays (it is the order in the data), so the tabs read A, Ka, Sa, Ta, Na, Ha, Ma, Ya, Ra, Wa. |
| T7 | 2026-12-31 | Chapter cards | "Chapter N" with the English title. The chapter 6 title is "Something-or-Other Tiger", since "Palmtop" is the answer to that chapter's floor puzzle. |
| T8 | 2026-12-31 | Recipes, not art | Redrawn pictures are described in `gfx/*.tsv` and drawn on the player's own ROM by the build, so the repo holds no game art. |
| T9 | 2026-12-31 | Dokuro-chan's coarser jokes | The joke stays, in the milder of two possible wordings where school-age characters are the target. |
| T10 | 2026-12-31 | Videos | The 18 word tunnels (`warp*.mods`) and the few words in the opening are lettered in English with the project's own encoder (`tools/mobiclip.py`). The build redraws them from the player's cart and needs ffmpeg and numba for it. The chapter 6 tunnel says "Something-or-Other Tiger", for the reason in T7. |
| T11 | 2026-12-31 | Names too long for a list | One full name everywhere (D4). Where a list is too narrow, the name is drawn in letters 4 or 3 pixels wide (`tools/narrow.py`) instead of being shortened. |
| T12 | 2026-12-31 | Fourth difficulty | 電撃 is "Dengeki", like the game's name, not "Electric Shock" (that is an attack). |
| T13 | 2026-12-31 | Developer menu, short-story pages | Not translated: `Main_Debug.pack` and the reader's pages can't be opened in Special. |
| T14 | 2026-12-31 | Slips in the Japanese original | Corrected in English where the game's own data proves them: battle item 216 (B00117) says "Inukami!" but is the card D.H.A.; the encyclopedia's *Legion* volume (M00506, M02203) is II, not I; the password screen's error (I11650) says "name". |

No picture is kept in Japanese. `tools/redraw.py check` accepts a `japanese` row in `gfx/survey.tsv` only when a D-row above
(a ruling of the owner) names the picture or its pack.
