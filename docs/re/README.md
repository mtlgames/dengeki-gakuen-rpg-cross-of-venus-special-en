# Reverse-engineering notes

One file per subsystem (ROM map/archives/compression, text engine/fonts/pointers, graphics/FMVs). Every finding is
marked with its verification level:

- **verified** — proven by ARM9/ITCM disassembly, full-ROM parse/decompression/recompression with 0 errors, decoded
  known strings, pixel-exact asset rendering, or visual contact-sheet + OCR inspection.
- **guess** — inferred from patterns or not yet booted/tested in-game; promote to verified before code depends on it.

Addresses are for the clean Japanese dump (`DENGEKIRPGSP` / `TPGJ`, SHA-1 in `rom.sha1`) unless noted otherwise.

| File | Covers | State |
|---|---|---|
| [rom_map.md](rom_map.md) | Prior work, NDS header, BLZ ARM9, Overlay 0, autoload & free hook RAM, NitroFS diff vs Base, `.pack` (32/512 B alignment) & LZSS, `Main_Debug.pack` | verified |
| [text.md](text.md) | Text containers (`.ifb`, `MOJI`, `.str`, ARM9 `.rodata`, DS banner), encoding, control codes, `newfont.bin` & `NSC_Message`, novel reader (`font15`/`font8`), name entry, Base-script overlap | verified |
| [extraction.md](extraction.md) | TSV fields, table codec, protected keys, Special-only groups and original ROM coverage | verified layout, provisional display groups |
| [marker.md](marker.md) | ARM9 insertion, VM string pool, measured windows, exclusions, marker and glyph checks | emulator measurements |
| [graphics.md](graphics.md) | `.ebp` (UI & 3D `TEX4x4`), `.bpg` (`BPG1`), `.iba` (`NSC_IBAPlayer`), complete Special graphics-text survey, duplicate assets, `.mods` FMVs | verified |
