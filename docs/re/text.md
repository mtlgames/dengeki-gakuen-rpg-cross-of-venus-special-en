# Text Engine, Encoding, Fonts, Pointers, and Base-Script Overlap

All findings below are **verified** from decompressed ARM9 disassembly, full-ROM parsing across all 639 `.pack` files
(17,285 members), unmasked Shift-JIS scans across the entire ROM, and comparison against the base game (`CX9J`).

## 1. Text Encoding (**verified**)
- **Primary encoding:** Standard **Shift-JIS (CP932)** for Japanese characters, plus **1-byte ASCII (`0x20..0x7E`)**
  natively supported by `NSC_Message` (`newfont.bin`).
- **No custom glyph permutation:** Standard CP932 decodes every `.ifb`, `MOJI`, `.str`, and ARM9 `.rodata` string cleanly.
- **DS Banner:** UTF-16LE in 6 × 256-byte language slots at `0xbce00 + 0x240..0x83f`.

## 2. All Text Storage Formats & Ranges (**verified**)

An unmasked kana scan (`>= 3` consecutive Shift-JIS hiragana/katakana) across all 1,881 non-`MOJI` `.bin` files, 8
non-text `.str` files, 427 `.col`, 167 `.deb`, 306 `.mtd0`, 758 `.eff`, 2 `.ef`, all 247 `.ifb` bytecode bodies outside
constant pools, `OV0`, and ARM9/ARM7 found **0 unexpected text containers**.

### A. `.ifb` Compiled Script Constant Pools (247 files, 817 classes, 46,565 pool entries, **9,623 non-ASCII**)
- **Verified:** 247/247 `.ifb` files parsed with 0 errors and 0 kana runs in bytecode outside constant pools (Base had 234 files).
- **Binary format (big-endian):** Identical to Base (`u16 class_count`, per class: `u16 name_len`, `char[]`, `u32 body_size`,
  `u32 flags (=0)`, `u16 string_count`, `string_count` × `(u16 len, bytes)`, followed by fields/methods/bytecode indexing
  strings by **16-bit constant-pool index**).
- **Relocation:** Resizing any string only updates its `u16 BE str_len` and owning class's `u32 BE body_size`; no bytecode
  jump offsets break.
- **Exclusions:** Pool entries mix player-visible text with identifiers, method/variable names, filenames (`.ahx`, `.iba`,
  `.adx`), and effect/animation tags; preserve all identifiers verbatim (Phase 4 extraction).

### B. `MOJI` `.bin` String Tables (671 files across 10 `.pack` archives, **11,791 total strings**, **5,044 non-ASCII**)
- **Verified:** 671/671 `MOJI` files parsed with 0 errors (Base had 597 files).
- **Binary format (little-endian):** `"MOJI"`, `u32 LE count`, `u32 LE[count]` offsets from file start, contiguous
  NUL-terminated Shift-JIS strings up to EOF. Updating the offset table handles arbitrary string lengths.
- **Locations & file counts:**
  - `data/System.pack` (12 files): `bunsyou1..7.bin` (7 short stories — see §4B), `card.bin`, `CardList.bin`,
    `hissatu.bin`, `item.bin`, `mojitrans.bin` (name-entry grid lookup).
  - `data/Main_Zukan.pack` (108 files; Base had 57): `BookList*.bin` (expanded to 258 books), `CharacterList.bin`, `CH_*.bin`.
  - `data/Main_Zukan_book{,2,3}.pack` (78 + 80 + 100 = **258** files; Base had 218): `BK_*.bin` book entries.
  - `data/Main_Zukan_card{1,2,3}.pack` (80 + 88 + 46 = 214 files; Base had 231): card encyclopedia entries.
  - `data/Main_Zukan_char.pack` (78 files): character voice/profile entries.
  - `data/Main_Gakuen.pack::test.bin` (1 file): test novel text.

### C. Battle `.str` Tables (`data/btl_uni_ini.pack`, 2 JP files out of 10 `.str` files)
- **Verified:** Exact 34-byte record layout (`u16 LE count`, `count` × `(u16 LE id, char[32]` NUL-padded Shift-JIS, **max
  31 bytes + NUL**)):
  - `Item.str`: 254 entries (`8,638` B).
  - `name.str`: 216 entries (`7,346` B).
  - Remaining 8 `.str` files (`BG`, `Helper`, `All`, `BGM`, `CharHead`, `Init_All`, `result`, `Status`) are internal
    ASCII asset/animation ID tables (do NOT translate).

### D. Hardcoded ARM9 `.rodata` Strings (`0x020d3164..0x020d32f5`, **18 slots** — 1 more than Base)
- **Verified:** Exhaustive NUL-terminated Shift-JIS scan across decompressed ARM9, `OV0` (0 hits), and ARM7 + pointer
  xref verification.
- **Character name pointer table** (`0x020d31e8..0x020d3210`, 11 pointers, referenced by `Battle_ResultScene` at `0x020721dc`):
  - `0x020d31e8` -> `0x020d319c` `'%NAME%'` (keep intact)
  - `0x020d31ec` -> `0x020d318c` `'シャナ'`
  - `0x020d31f0` -> `0x020d3174` `'キノ'`
  - `0x020d31f4` -> `0x020d3194` `'イリヤ'`
  - `0x020d31f8` -> `0x020d3184` `'大河'`
  - `0x020d31fc` -> `0x020d31c0` `'ドクロちゃん'`
  - `0x020d3200` -> `0x020d317c` `'美琴'`
  - `0x020d3204` -> `0x020d31a4` `'学園キノ'`
  - `0x020d3208` -> `0x020d31b0` `'インデックス'`
  - `0x020d320c` -> `0x020d316c` `'春香'`
  - `0x020d3210` -> `0x020d3164` `'操緒'`
- **Battle result messages** (`Battle_ResultScene` literal pool at `0x0207221c..0x02072234`, **7 pointers**):
  - `0x0207221c` -> `0x020d325c` (22 B): `'はレベルアップしました'`
  - `0x02072220` -> `0x020d3274` (24 B): `'は新しい技を習得しました'`
  - `0x02072224` -> `0x020d3290` (22 B): `'がレベルアップしました'`
  - `0x02072228` -> `0x020d32a8` (24 B): `'は新しい技を習得しました'` (**duplicate literal** not merged in Special!)
  - `0x0207222c` -> `0x020d32c4` (6 B): `'%s<br>'` (keep intact)
  - `0x02072230` -> `0x020d32cc` (16 B): `'を手に入れました'`
  - `0x02072234` -> `0x020d32e0` (22 B): `'何も入手しませんでした'`
- **Relocation:** All 16 translatable ARM9 strings can be repointed into the Phase 5 resident autoload block at `0x02127160+`.

## 3. Control Codes & Placeholders (**verified** — ARM9 disassembly + full corpus scan)

### `NSC_Message` tags (`.ifb`, non-novel `MOJI`, ARM9 battle results — `0x020a7940..0x020a7c60`)
| Tag | Case-insensitive | Effect | Corpus count in Special |
|---|---|---|---|
| `<BR>` / `<br>` | Yes in draw; uppercase `BR` in width calc `0x020a8934` | Line break (rounds pixel width up to multiple of 16, resets `x=0`, `y += 16`) | 7,426 `<BR>` + 3 `<br>` (`.ifb`), 1,648 (`MOJI`), 1 (ARM9) |
| `<PR>` / `<pr>` | Yes (`0x020a7878..0x020a7890`) | Page break / pause (`checkPRCommand`) | supported in engine |
| `<C0>`..`<CF>` | Yes | Text palette color (`<C7>` highlight, `<C2>` default, `<C6>` red) | 2,471 `<C7>`, 46 `<C2>`, 12 `<C6>` (`.ifb`) |
| `<SE0>` / `<SE1>` | Yes | Text speech-blip SE off/on | 2,620 `<SE0>` (`.ifb`) |
| `%NAME%` | Exact | Substituted with player protagonist name | 83 (`.ifb`) + 3 (`MOJI`) + 1 (ARM9) |

*Note:* Because `0x020a8934` (`getLength` / pixel width) checks uppercase `B`/`R` only, always emit `<BR>` (uppercase) in
English text (except keeping ARM9's `'%s<br>'` format string unchanged).

### Novel Reader tags (`bunsyou1..7.bin` — `NSC_Image.hpp`, `0x020852ec..0x02085510`)
| Code | Effect | Corpus count |
|---|---|---|
| `<R1>base<R2>ruby<R3>` | Furigana/ruby annotation (`font15` + `font8_1`) | 1,811 `<R1>`, 1,808 `<R2>`, 1,808 `<R3>` (same 3 stray `<R1>`s as Base) |
| `<= 0x20` (`\n`, space) | Column break (`0x02085474: sub r7, r7, #0x1a` = 26 px step) | throughout `bunsyou1..7.bin` |

## 4. Fonts & Draw Routines (**verified** — ARM9 disassembly + binary inspection)

### A. Main Dialogue & UI Font: `data/newfont.bin` (`NSC_Message.cpp`)
- **File:** `128,592` B = `7,144` glyphs × `18` B (`12×12` 1bpp, column-major, 9 `u16 LE` halfwords). Differs from Base's
  `newfont.bin` in 282 glyphs (starting at glyph index 3666, JIS level-2 kanji additions/fixes). All **94/94 printable
  ASCII glyphs (`0x21..0x7E`)** are populated.
- **ARM9 addresses (Special):**
  - Path & loader: `'/data/newfont.bin'` at `0x020d5da8` (xref `0x020a5dcc`); `NSC_Message.cpp` class/method table
    `0x020a5d60..0x020a5dd0`.
  - Buffer/page scanning: `0x020a7704..0x020a78e0`.
  - Control code parser & draw: `0x020a7940..0x020a7c60`.
  - **Glyph lookup & advance width (`0x020a7c64..0x020a7dcc`):**
    - 2-byte Shift-JIS (`0x81..0x9F`, `>= 0xE0`): `width = 12 px` (`0x020a7c98: mov r1, #0xc; str r1, [sp, #0x1c]`);
      `row = b0 - 0xc5` (`>=0xe0`), `b0 - 0x85` (`>=0x88`), `b0 - 0x81` (`<0x88`); `col = b1 - 0x41` (`>=0x80`) or
      `b1 - 0x40` (`<0x80`); `offset = (row * 188 + col) * 18` (`0x020a7ca0..0x020a7cd4`).
    - 1-byte ASCII (`< 0x81`): `width = 6 px` (`0x020a7d4c: mov r0, #6; str r0, [sp, #0x1c]`); `0x20` -> offset `0`,
      `0x21..0x7E` -> `(ch + 0x213) * 18` (`0x020a7d58..0x020a7d68`).
    - Speech-blip SE silence list for ASCII/SJIS punctuation: `0x020a7cd8..0x020a7dc0`.
  - **Total pixel width (`0x020a88f0..0x020a8968`):** `+12` per SJIS (`0x020a891c`), `+6` per ASCII (`0x020a8958`),
    `<BR>` rounds up to multiple of 16 (`0x020a8940..0x020a8944`).
- **Phase 5 VWF plan:** Identical architecture to Base — hook `0x020a7d4c` and `0x020a8958` (plus any buffer-width callers)
  to read a proportional ASCII width table from the resident autoload block at `0x02127160+`, or start from native 6 px
  ASCII as proven in Base's Phase 5.

### B. Light Novel Vertical Reader: `data/font15_1.bin`, `font15_2.bin`, `font8_1.bin` (`NSC_Image.hpp`)
- **Files:** Byte-identical to Base (`496,320` / `451,200` / `132,352` B; `16×15` 4bpp and `8×8` 4bpp).
- **ARM9 addresses (Special):** Paths at `0x020d4230` (`font15_1.bin`, xref `0x020856d0`), `0x020d41a4` (`font15_2.bin`,
  xref `0x020856f4`), `0x020d417c` (`font8_1.bin`, xref `0x02085700`); draw loop at `0x020851a0..0x02085550` (`+0x4c` EBP
  pixel offset at `0x020851c0`, `0x81` check `0x020852ec`, `<R1>/<R2>/<R3>` at `0x02085378..0x02085440`, `-26 px` column
  step at `0x02085474`, `120 B/glyph` at `0x020854f0`).
- **Special version difference (**verified**):** Special **removed** the Short Stories button (`mn21_01_05{,on}.iba`), all
  7 short-story book spines (`mn22_bt00..07*`), and the entire sideways reader UI (`mn26_00_00..mn26_sousa2.iba`) from
  `Main_Gakuen.pack` and `Main_Gakuen_Sub.pack`, leaving `bunsyou1..7.bin`, `page_l/r.ebp`, `mn26_csr.iba`, and the
  `Gakuen_Tanpen` script classes behind as orphaned data. **Confirmed in Phase 2** via full-ROM `.ifb` xref and
  `Gakuen_Tosyo` bytecode inspection: no `scene_Call`/`scene_Jump` in any pack enters `Gakuen_TanpenSelect` or
  `Gakuen_Tanpen` (only a leftover `scene_GetOldSystem() == "Gakuen_TanpenSelect"` check remains in `Gakuen_Tosyo::main`),
  so `bunsyou1..7.bin` is unreachable in normal gameplay.

### C. Name Entry System (**verified**)
- **Assets:** `data/moji.ebp` (xref `0x02085714`) and identical `Main_Menu.pack::moji.ebp`, `Main_Menu.pack::moji2.ebp`,
  `Main_Menu_Sub.pack::mn08_*` (updated `mn08_ue.iba` in Special), `System.pack::mojitrans.bin`, `System.pack::syujinkou.ebp`.

### D. Unused Fonts & Dead Classes (**verified**)
- `data/lcfont12.bin` (`128,592` B, new in Special, differs from `newfont.bin` in 95 glyphs): **0 xrefs** in ARM9, `OV0`,
  and all 247 `.ifb` scripts.
- `data/jp.font` (`86,964` B, identical to Base): **0 xrefs** in ARM9, `OV0`, and all 247 `.ifb` scripts.
- `NSC_Font.cpp` (`0x02099d44..0x0209bb30`, loads `/data/JA_novel.bin` at `0x020d5854`): dead legacy 16 px class; file
  does not exist in NitroFS.

## 5. Base-Game Script Overlap (**verified** — exact string comparison vs `../dengeki-gakuen-rpg-cross-of-venus-en/script/*.tsv`)

| Source | Special non-ASCII | Exact match in Base `text` | Exact match in Base `data` | New / Changed in Special |
|---|---:|---:|---:|---:|
| `.ifb` (excluding `Main_Debug`) | 7,195 | **6,435 (89.4%)** | 85 (1.2%) | **675** |
| `.ifb` (`Main_Debug.pack`) | 2,428 | 2,302 (94.8%) | *(incl. left)* | 126 |
| `MOJI` `.bin` | 5,044 | **3,304 (65.5%)** | 1,209 (24.0%) | **531** |
| Battle `.str` (`Item.str`, `name.str`) | 470 | **454 (96.6%)** | 0 | **16** |
| ARM9 `.rodata` (JP slots) | 16 | **16 (100.0%)** | 0 | **0** |
| DS Banner | 6 | 0 | 0 | 6 (`SPECIAL` added) |

- **Phase 6 planning takeaway:** Outside `Main_Debug.pack`, only **~1,222 non-ASCII lines** are new or changed in Special
  (mostly expanded `Main_Zukan_book3.pack` / `Main_Zukan.pack` Dengeki Bunko encyclopedia entries +531, updated credits in
  `Main_Talk.pack`, revamped minigames in `MiniGame.pack`, Boss Rush / Special story additions in `Rpg_Ep00*`/`Rpg_Ep16`/
  `System.pack`, and 16 battle item/skill strings). Roughly **89–90%** of Special's script matches Base verbatim and can
  reuse Base's glossary and vetted translations directly (Decision D11).
