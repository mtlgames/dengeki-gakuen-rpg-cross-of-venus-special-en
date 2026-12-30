# ROM Map, Archives, and Compression

All findings below apply to `rom/dengeki_sp.nds` (`DENGEKIRPGSP` / `TPGJ`, 256 MiB retail dump). Comparisons against the
original release refer to `../dengeki-gakuen-rpg-cross-of-venus-en/rom/dengeki.nds` (`DENGEKI-RPG` / `CX9J`, 128 MiB).

## 1. Prior Work
- An older fan translation patch exists for *Dengeki Gakuen RPG: Cross of Venus Special* (`TPGJ`). Per public notes, it
  translated main story, NPC, event, item, card, and encyclopedia text while leaving image-based menus, config/save
  screens, and battle tutorials in Japanese. No third-party patch binaries or source are used here; all findings below
  were verified directly against `rom/dengeki_sp.nds` and cross-checked against our sibling base-game repo (Decision D11).

## 2. NDS Header & Memory Map (**verified** — parsed directly from `rom/dengeki_sp.nds`, `ndsrom.save` byte-identical)
- **ROM size:** `268,435,456` bytes (`0x10000000`, 256.00 MiB)
- **Used ROM size (header `0x80`):** `0x0c4bbfe0` (196.73 MiB) -> **59.27 MiB** of trailing `0xFF` cart padding free
  before the 256 MiB boundary.
- **Title / Code / Maker / Version:** `'DENGEKIRPGSP'` / `'TPGJ'` / `'2J'` / `0`
- **Banner (`0xbce00`, version `0x0001`):** All 6 language slots (JP/EN/FR/DE/IT/ES, `banner + 0x240..0x83f`) hold
  `'でんげきがくえんRPG\nCross of Venus SPECIAL\nASCII MEDIA WORKS'` (UTF-16LE).
- **ARM9:**
  - ROM offset: `0x4000`, stored size: `0x7e454` (`517,204` bytes), **BLZ-compressed** (`ndspy.codeCompression.decompress`
    -> `907,384` bytes = `0xdd878`).
  - Load address: `0x02000000`, entry point: `0x02000800`.
  - `arm9PostData`: `2106c0de 880b0000 00000000` -> `ModuleParams` at `0x02000b88` (`arm9 + 0xb88`).
  - Note for Phase 3/5: `ndspy.codeCompression.compress(dec, isArm9=True)` produces a 517,204-byte BLZ stream that
    decompresses identically (`dec_eq=True`) though with minor tie-breaking byte differences vs Nintendo's compressor.
    Phase 3 identity build leaves `arm9.bin` untouched (`ndsrom.save` is 100% byte-identical to `rom/dengeki_sp.nds`).
    `crt0` decompression routine `0x02000950` checks `cmp r0, #0; beq 0x020009f8`, so Phase 5 ARM9 patches can either
    recompress with BLZ (updating `ModuleParams + 0x14`) or store uncompressed with `compressed_static_end = 0`.
- **ARM9 Overlays:** **1 overlay (`OV0`)** (`OV9` table at `0x82600`, size `0x20`; `OV7` absent).
  - `OV0`: `fileID = 0`, RAM `0x021251a0`, `ramSize = 0x1fa0` (`8,096` B), `bssSize = 0x20`, `staticInit = 0x02127134..0x02127138`,
    BLZ-compressed (`storedSize = 8,024` B). Occupies `0x021251a0..0x02127160` immediately after ARM9 static BSS.
  - Disassembly of `OV0` shows encrypted/obfuscated bytes with 0 Shift-JIS strings — standard NitroSDK 5.x DS Protect
    anti-piracy overlay. Leave `OV0` untouched.
- **ARM7:** ROM offset `0x84800`, size `0x2642c` (`156,716` B), RAM `0x02380000`, entry `0x02380000`.
- **FNT / FAT:** FNT at `0xaae00` (`0xbd0e` B); FAT at `0xb6c00` (`0x6158` B = 3,115 entries; `fileID 0` is `OV0`,
  3,114 named files under `/data`).

### ModuleParams (`0x02000b88`) & Autoload Blocks (**verified** — ARM9 crt0 `0x02000898..0x02000914`)
| Field | Offset | Value | Meaning |
|---|---|---|---|
| `autoload_list_start` | `+0x00` | `0x020dd860` | Start of 2-entry autoload table |
| `autoload_list_end` | `+0x04` | `0x020dd878` | End of autoload table |
| `autoload_info_start` | `+0x08` | `0x020d6400` | Start of autoload payload in decompressed `arm9.bin` |
| `static_bss_start` | `+0x0c` | `0x020d6400` | Zeroed by crt0 (`0x020008a8..0x020008c4`) after autoload |
| `static_bss_end` | `+0x10` | `0x021251a0` | End of static BSS (= start of `OV0`) |
| `compressed_static_end` | `+0x14` | `0x0207e454` | End of BLZ-compressed ARM9 (`0x02000000 + 0x7e454`) |
| `sdk_version` | `+0x18` | `0x05047530` | NitroSDK 5.4 (Base game used NitroSDK 4.2) |

Autoload blocks (12 bytes each at decompressed `arm9 + 0xd6400` payload / `0xdd860` table):
- `[0]` **ITCM**: RAM `0x01ff8000`, size `0x7400`, BSS `0x0` (decompressed file `0xd6400..0xdd800`) — contains hot
  `ISLIB`/`ISCRIPT` VM routines and the `.pack` LZSS decompressor (`0x01ffa558`).
- `[1]` **DTCM**: RAM `0x027e0000`, size `0x60`, BSS `0x2640` (decompressed file `0xdd800..0xdd860`).

### Free Space (**verified** — ARM9 xref scan + crt0 disassembly)
- **NitroFS / ROM space:** **59.27 MiB** free between `0x0c4bbfe0` and `0x10000000`. All `.pack` archives and loose
  files can be freely rebuilt and resized via NitroFS (`ndsrom.save`).
- **Hook RAM (Main RAM for ARM9 code, VWF width tables, relocated strings):**
  - Static BSS ends at `0x021251a0`, and `OV0` occupies `0x021251a0..0x02127160` (`ramSize 0x1fa0 + bss 0x20`).
  - `OS_GetInitArenaLo` returns **`0x02127160`** from a single literal pool word at **`0x020057f0`** (loaded at
    `0x020057c0: ldrne r0, [pc, #0x30]`). No other ARM9 instruction references `0x02127160`.
  - To reserve resident hook RAM in Phase 5: add a third autoload block at **`0x02127160`** (after `OV0`!) and raise
    **only** the literal at `0x020057f0` to its 32-byte-aligned end. Leave `ModuleParams + 0x10` (`0x02000b98 = 0x021251a0`)
    unchanged so crt0's post-autoload BSS clear (`0x020008a8..0x020008c4`) only zeroes `0x020d6400..0x021251a0` and
    leaves both `OV0` and the new hook block intact.

## 3. NitroFS File Inventory (**verified** — 3,115 FAT entries: `OV0` + 3,114 files flat in `/data`)
| Extension | Count | Total Size | Purpose / Diff vs Base (`CX9J`) |
|---|---:|---:|---|
| `.ahx` | 1,880 | 71.41 MiB | CRI ADX/AHX voiced dialogue (+53 new, -2 removed vs Base; re-encoded larger) |
| `.pack` | 639 | 43.38 MiB | Custom compressed archives (+60 new packs; 17,285 inner files total) |
| `.adx` | 568 | 63.55 MiB | CRI ADX BGM/SE/battle voices (+2 new vs Base) |
| `.mods` | 20 | 15.62 MiB | Mobiclip FMVs (`opening.mods` upgraded 20->30 fps; other 19 byte-identical to Base) |
| `.bin` | 5 | 1.28 MiB | `font15_1.bin`, `font15_2.bin`, `font8_1.bin` (identical to Base); `newfont.bin` (282 glyph diffs); `lcfont12.bin` (new, 0 xrefs, unused) |
| `.font` | 1 | 0.08 MiB | `jp.font` (86,964 B, identical to Base, 0 xrefs — unused legacy font) |
| `.ebp` | 1 | 0.02 MiB | `moji.ebp` (16,460 B, identical to Base and to `Main_Menu.pack::moji.ebp`) |
| *(overlay)* | 1 | 0.01 MiB | `fileID 0` (`OV0`, 8,024 B compressed) |

Notable Special-only `.pack` additions (+60 packs vs Base):
- `btl_ene_18_boss01..18.pack` + `*-b.pack` (36 packs): Special Boss Rush / extra boss battles.
- `MiniGame_Sub1.pack`, `MiniGame_Sub2.pack`, `MiniGame_Sub3.pack` (3 packs): revamped Casino & 4th minigame (`ダンプ`).
- `btl_help_eff_kou21..23.pack`, `sap16.pack`, `syo21.pack` (5 packs): new ability card battle effects.
- `Char_id11.pack`, `Char_it.pack` (2 packs): additional character portraits.
- `Rpg_Object_{DH15..18,DOOR,EVED,EVEN,ID11,NPC49..52,NPCF,TAKARA3}.pack` (14 packs): new 3D map objects/NPCs/events.

## 4. `.pack` Archive Format (**verified** — 639/639 packs, 17,285/17,285 members roundtripped byte-for-byte)
Same `ISLIB` directory structure as Base, with **one key difference in alignment**:
- Header (`0x00..0x0B`, big-endian): `u32 BE magic (=0)`, `u32 BE file_count`, `u32 BE data_start`.
- Directory entries (`file_count` entries, little-endian): `u16 name_len`, `char[name_len]`, `u16 flags (=0)`,
  `u32 comp_type (=2)`, `u32 stored_size`, `u32 uncomp_size`.
- **Dual alignment rule (verified across all 639 packs):**
  - **341 packs** pad the directory AND every member payload with `0xFF` to the **strict next 512-byte boundary**
    (`align = 512`, `pad = 512 - (len % 512)`, covering 7,466 members — optimized for 512-byte NDS card sectors).
  - **298 packs** pad the directory AND every member payload with `0xFF` to the **strict next 32-byte boundary**
    (`align = 32`, `pad = 32 - (len % 32)`, covering 9,819 members — same as Base).
  - Use `entries, alignment = pack.read_archive(data)` and `pack.pack_archive(entries, alignment)` when editing.
    In 13 packs, the padded directory and every stored size are compatible with both rules. Checking the exact
    padding after each LZSS EOF token resolves all 13. Use `pack.unpack_archive(data)` for read-only extraction.

Inner file breakdown across all 639 `.pack` files (17,285 total):
- `.iba`: 11,441 (NDS 3D-textured 2D sprite/UI/BG/CG animations)
- `.bin`: 2,552 (671 `MOJI` string tables + 1,881 binary battle/map/effect data files)
- `.ebp`: 1,267 (6 UI linear bitmaps + 1,261 3D map textures in `Rpg_Map_Map000..017.pack`, including 1,056 TEX4x4 and 205 indexed textures)
- `.eff`: 758 (battle effects)
- `.col`: 427 (3D map collision data, new in Special)
- `.mtd0`: 306 (3D map geometry models, new in Special — Base used 2D `.iba` maps)
- `.ifb`: 247 (`ISCRIPT` compiled bytecode + constant-pool scripts; Base had 234)
- `.deb`: 167 (3D map placement/event data, new in Special)
- `.bpg`: 108 (`BPG1` meta-tiled 8bpp battle card/icon images)
- `.str`: 10 (battle string tables; 2 contain Japanese: `Item.str`, `name.str`)
- `.ef`: 2 (0-byte dummy files)

## 5. `.pack` LZSS Compression (`comp_type = 2`) (**verified** — ITCM `0x01ffa558..0x01ffa668` + 17,285/17,285 byte-exact)
Disassembled from ITCM `0x01ffa558..0x01ffa668` (called via `ScriptEngine_File.cpp` at `0x02048254` / `0x02048798` /
`0x02048c50`). Identical algorithm to Base:
- First flag byte has high nibble `0x8` (ignored) and 4 MSB-first bits (`mask = 0x08..0x01`); subsequent flag bytes use
  all 8 MSB-first bits (`0x80..0x01`).
- Bit `1`: 1-byte literal.
- Bit `0`: `u16 LE token`. `0xFFFF` = EOF; else `length = (token >> 12) + 2` (`2..17`), `distance = 0x1000 - (token & 0x0FFF)`
  (`1..4096`), byte-by-byte copy supporting RLE overlap.
- Greedy longest-nearest matching (clamping `distance=1, length=17` to `16` to avoid `0xFFFF`) with per-pack `32`/`512`
  strict-next-boundary `0xFF` padding reproduces **639/639 packs (17,285/17,285 members) byte-for-byte**.

## 6. Leftover Developer Debug Menu (**verified** — parsed `Main_Debug.pack` & `System.pack`)
- `data/Main_Debug.pack::script.ifb` contains an expanded developer debug suite (**16 classes**, 2,428 non-ASCII strings):
  - `DebugMenu`, `ChapterSelectStart`, `MAPSelectStart`, `BattleSelectStart`, `CardDebugTest`, `CharDebugTest`,
    `PictureDebugTest`, `SpriteTest`, `VoiceDebugTest`, plus Special additions `checkMapModel`, `checkMapModelMTD`,
    `GraphicCheck`, `GetDebugTextSG`, `GetDebugText2`, `GetDebugText3`, `GetDebugTextSue`.
- `data/System.pack::script.ifb` (`Main` class) still directly references `Main_Debug`, `Debug`, `debugInfo`, and
  `m_GD_Debug_BattleSwitch`. This provides the direct entry point for Phase 2's debug/warp tool.
