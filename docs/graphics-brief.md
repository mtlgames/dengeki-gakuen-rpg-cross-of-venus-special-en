# Graphics brief - Dengeki Gakuen RPG: Cross of Venus (Nintendo DS)

You replace Japanese text drawn inside pictures (menus, banners, tutorial pages, book spines) with English, for a fan
patch. You don't paint files: you write recipes, one line per piece of lettering, and `tools/redraw.py` applies them to
the player's own cart when the patch is built. Work only on the groups named in your dispatch, one at a time in the
order given, each finished before the next. No subagents, no web.

## Read first
1. `work/gfx/<group>.txt` - your pictures: `pack/file`, size, number of frames.
2. The top 30 lines of `tools/redraw.py` - the recipe format. `gfx/menu.tsv` - finished recipes to copy.
   `gfx/styles.tsv` - the shared styles.
3. `glossary.md` - names and terms exactly as there. Read it in parts (offset/limit).

## You may write only
`gfx/<group>.tsv`, `gfx/styles_<group>.tsv` (style names of your own must start with `<group>_`), and scratch files in
`work/gfx/<group>/`. If you generate rows with a script, write it to `work/gfx/<group>/` with the Write tool.
Don't edit anything else, don't run the build or an emulator, don't commit. TSV columns are separated by real tabs.
Need something the tool can't do? Say so in your report.

## How to work
1. Look: `python -X utf8 tools/gfxsheet.py "^PACK/regex" --first --zoom 2 --sheet work/gfx/<group>/a.png`, then Read it.
   Exact pixels: `python -X utf8 tools/redraw.py grid PACK/FILE --out work/gfx/<group>/g.png` (rulers in pixels).
   Read the Japanese letter by letter from an enlarged view; never guess from the file name.
2. Translate. Labels that also exist as script text must match it: Grep the Japanese in `script/moji.tsv`,
   `script/ifb.tsv`, `script/arm9.tsv` (column `en` follows `jp`) and in `script/names.txt`.
3. Write recipes; compare: `python -X utf8 tools/redraw.py sheet REGEX --group <group> --zoom 2 --out FILE`, and Read
   the result: original on the left, English on the right.
4. `python -X utf8 tools/redraw.py check --group <group>` must end with 0 problems.

## Rules
- Nothing Japanese left, no ghost of it (outline, shadow, antialiased edge), no damage to frames, icons or numbers.
  The game prints values into empty areas of many screens (names, numbers, prices): keep those areas empty.
- Erase: `flat` on one colour, `rows` where shading runs top to bottom, `cols` where it runs left to right, `ink:` over a
  picture or pattern, `blank:` from a sister button, `tile:` for a dotted pattern, `clear` on transparency.
- Position and size like the Japanese: same centre or same left edge, similar height. Use the shared styles for the same
  kind of label, so screens match; add your own only when none fits.
- Full words, no abbreviations. A style lets letters condense down to its least x-scale; if the text is still too wide,
  use a smaller or condensed style, two lines, or a shorter full wording.
- Animated buttons: use frames `*`, or `0,2` for the `..on` pictures whose frame 1 is a blank white flash. Look at every
  frame of at least one button per kind (leave out `--first`).
- A picture listed twice under two packs can share one line: `Main_Menu|Main_System/ac01_name.iba`, if both are identical.
- Small text (under 11 px) must still be readable on a DS screen: prefer FiraSansCondensed-Bold 11-12, or the `cart` font.

## Fixed words
Menu, Items, Cards (button) / Dengeki Cards (title), Party (隊列), Special Moves (必殺技), Status, Options (オプション),
Settings (環境設定), Save, Load, New Game (新規開始), Quit Game, Back (戻る), OK (決定), Yes, No, Delete (消去/削除),
Money (所持金), yen (円), Coins (コイン; the counter 枚 is left out), Play Time (プレイ), Name, Level, HP, EP, EXP,
Fighters (戦闘キャラ), Helpers (ヘルパー), Consumables (消費アイテム), Key Items (重要品), Attack (攻撃力), Defense (防御力),
Stamina (体力), Spirit (精神), Attribute (属性): Fight 闘, Love 恋, Mind 知, Neutral 無, Core / Unit / Ability Cards,
Create (生成), Grow (成長), Deck, List, Recipe, Owned (所持数), Price (値段), Quantity, Total, Buy (購入), Sell (売却),
School Store (購買部), Library (図書室), Paperbacks (文庫本), Encyclopedia (図鑑), Short Stories (短編集),
Arcade (遊技場), Tutorial, Strong Attack (強攻撃), Guard (防御), Switch Characters (キャラ交代), D-Pad (十字ボタン),
A Button. Attributes as one-letter icons: F, L, M, N.
Kana index tabs (あ行, か行 ..): A, Ka, Sa, Ta, Na, Ha, Ma, Ya, Ra, Wa, because the lists stay in Japanese order.

## Report (your final message)
Per group: rows done, pictures that hold no Japanese after all, rows not done and why, wordings you were unsure of, new
terms (`JP<TAB>EN`), tool problems. Say plainly if something looks poor.
