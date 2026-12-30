# Special string inventory

Run `python -X utf8 tools/extract.py --check` from the repository root. It checks the dump hash, reads the original ROM, verifies both codec tables and all source fields in the script, and rejects translations on protected rows. The slow test suite runs the same check. Initial generation with `--write` only creates missing files and refuses to overwrite edits.

| File | Slots | Payload bytes | text | ascii | data |
|---|---:|---:|---:|---:|---:|
| ifb.tsv | 46,565 | 861,291 | 9,538 | 23 | 37,004 |
| moji.tsv | 11,791 | 314,507 | 3,835 | 67 | 7,889 |
| battle.tsv | 470 | 5,556 | 465 | 5 | 0 |
| arm9.tsv | 18 | 206 | 16 | 0 | 2 |
| banner.tsv | 6 | 624 | 6 | 0 | 0 |
| **Total** | **58,850** | **1,182,184** | **13,860** | **95** | **44,895** |

## Script format

Split UTF-8 rows at literal tabs into 12 columns. Edit only `en`. Preserve quotes, spaces, Japanese punctuation, tags and placeholders in `jp`. The `id` follows source order within each format. Special's IDs differ from Base's, even where a string matches. Preserve distinct slots for repeated values.

The `pack` stem and `member` locate the original file. The byte `offset` is relative to the unpacked member, decompressed ARM9 or banner. The payload length in `bytes` excludes length words, NULs and padding. Use the logical indices for insertion after resizing.

| ID prefix | Addressing |
|---|---|
| I | `owner` combines class ordinal and name. The zero-based `slot` indexes that class's pool. Preserve pool order and update class sizes. |
| M | `slot` indexes the MOJI directory. `ref` is the offset of its pointer word. |
| B | `slot` indexes a 34-byte record. `ref` is the numeric key. Allow up to 31 bytes plus NUL. |
| A | `owner` selects the name or result table. `slot` indexes the table and `ref` gives the absolute pointer address. A00013 and A00015 have identical text and separate pointers. |
| T | `owner` identifies each DS language. Use UTF-16LE in the 256-byte field, including a two-byte terminator and zero padding. Recompute the CRC on insertion. |

`tbl/jp.tbl` covers observed CP932 characters and printable ASCII. The IBM spelling FC4B of 黑 in M07455 must survive encoding. `tbl/banner.tbl` uses UTF-16LE. Both tables encode line feeds as `{lf}` and tabs as `{tab}` when present. Preserve the original ruby markup in the orphaned novel files, including extra `<R1>` tags in M07725, M07740 and M07759. See [text.md](text.md) for controls and reachability.

## Display candidates and keys

`kind=text` includes punctuation-only strings and possible diagnostics. `ascii` marks display candidates already in ASCII. The `box` assignments are provisional until marker QA. `data` protects identifiers, layout controls, asset paths, dispatch keys and lookup tables.

- In `System.Base`, speaker slots 122–222 include one empty entry. Slots 328–373 dispatch effects. Keep callers' keys intact, including CardMenu I00241.
- In `Main_Talk.Talk`, credits occupy slots 298–564. Boss Rush uses slots 584, 586 and 588–605. Keep this group separate when excluding trace strings from marker tests.
- Scene Replay has 149 titles in 49 files. The 51 entries of `SceneList.bin` agree with `Scene_num.bin` and the actual per-file counts. Positions 0 and 48 are `NODATA` with count zero. Protect both directories.
- Card fields 0 and 1 hold the name and description. Preserve attribute and type keys in fields 3 and 4. Field 10 holds a display theme or the sentinel テーマ. Keep the name-entry grid in `mojitrans.bin` synchronized with keyboard art and code. Protect ARM9's `%NAME%` and `%s<br>`.

## Coverage and limits

The extractor reserializes 247 IFBs (817 classes), 671 MOJI tables and two battle tables byte for byte. MOJI pointers cover consecutive records through EOF. ARM9's two padded pools are walked independently of the pointer lists, with a search at every byte alignment for extra or interior references. All six banner fields have checked padding.

The unmasked search for three or more consecutive kana and 131 names covered 17,285 unpacked members, 2,476 other NitroFS files including overlay 0, and both CPUs. Single-kanji names require a following NUL. Outside the slots it found 1,415 IBA, 18 ADX, 6 AHX, 6 MODS, one font bitmap, 14 TEX4x4 and five indexed texture matches. The 31 occurrences of 桜 in model data are aligned words `8D F7 00 00`. 奏 at `System/card.bin+0x2318` is the pointer to slot 2244.

This check cannot prove visibility, rule out every short or kanji-only string outside the tables, or find glyphs assembled in code. Check the marker build and [graphics survey](graphics.md) separately.
