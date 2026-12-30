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

## Book covers (groups covers1 to covers14)
80x112 pictures (the last 2 columns are transparent), softly shaded with many colours. `work/gfx/<group>.txt` has one line
per cover: picture, the ruler sheet that shows it (`work/gfx/covers<N>/grid_NN.png`, lines every 10 pixels, 5x), title,
author and artist as `Japanese = English`. Work through one sheet of 5 covers at a time: Read the sheet, write the rows,
compare with `sheet "name1|name2|.." --group <group> --zoom 4 --out work/gfx/<group>/a.png`, Read it, fix, go on.
`gfx/covers1.tsv` to `covers8.tsv` are finished: read 40 lines of one and look at a sheet of it before you start.
- Every Japanese character goes: title, small series titles, furigana, slogans, author and artist, volume numbers written
  in kanji, the publisher's mark at the bottom (a red bolt and 電撃文庫), and big pale letters in the background.
  English that is printed on the cover already stays, and nothing may be cut out of it.
- Title: exactly the English given, `\n` where you break lines, big and clean, in the colours of the Japanese title, near
  the place where it stood. Styles in `gfx/styles.tsv`: `cover` (heavy, 14), `covercond` (12), `coverslim` (narrow, 12),
  `coverdown` (12, turned a quarter, for a title that ran down a narrow strip), `coverpix` (pixel letters 10 high),
  `covertiny` (pixel capitals 5 high). Change size, fill and outline in the row: `cover 13 #4a4284 #ffffff:1`. Don't go
  under 9 for the drawn fonts; smaller than that is `covertiny`. On a busy picture always use an outline of 1 in a dark
  (or for dark letters a light) colour of the cover. A subtitle can be `covertiny`.
- Author: `covertiny` near the old place, name in full, on one or two lines. If the artist is printed too, the same.
  The game shows both names beside the cover, so tiny is fine; but it must be spelled as given.
- Publisher's mark: `covertiny`, white on a dark outline (or dark on `#ffffff:1` where the ground is white), text
  `DENGEKI BUNKO`, box 54x8 in the same corner (x 2 left, x 23 right, y 103). Erase the bolt as well.
- Erase first, then letter: all rows that erase come before the first row with a text, or a later erase eats a letter.
  Plain ground: `#rrggbb` or `flat`. Over the drawing: `ink:` with the letters' colours (add their outline's colours; the
  shading is soft, so give 3 or 4 shades and a tolerance of 30 to 45), or `rows`/`cols`. Whatever the English letters
  cover needs no perfect repair; what stays visible around them does. Never blank a face or a large part of the drawing to
  get rid of a letter.
- Rows without a text must still end in a non-empty column, so give only 4 columns: picture, frames, rect, erase.

## Report (your final message)
Per group: rows done, pictures that hold no Japanese after all, rows not done and why, wordings you were unsure of, new
terms (`JP<TAB>EN`), tool problems. Say plainly if something looks poor.
