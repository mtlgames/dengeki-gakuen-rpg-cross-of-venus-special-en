# Skill Gotchas

Rough edges met while running the `translate-retro-game` skill on this project, for whoever maintains it.

- **`references/pipeline.md` §Identity build** In Special, checking directory padding and stored sizes alone leaves 13 archives ambiguous between 32 and 512 bytes. Check the padding after the LZSS EOF token as well.

- **`references/emulator-qa.md`, `scripts/emu.py`** Emulators run at idle priority. While another project ran a normal-priority job on every core (a six-process OCR sweep, 600 threads), a DeSmuME run got 0-6 s of CPU in 100 s and was reported as "the emulator froze: no CPU used for 180 s", although the ROM was fine: a known-good ROM stalled the same way. Check the machine's load before suspecting the ROM or route. A harness re-running a phase check can't raise a PID by hand, so the phase 0 check failed there: `tools/smoke_run.py` sets `emu.LOW_PRIORITY` to normal for that one smoke. An `emu.py --priority normal` option would replace it.

- **`references/pipeline.md` §Extract** Single-kanji names followed by NUL can also be valid MOJI pointer words (奏 at `System/card.bin+0x2318`) or aligned 3D model values (桜). Verify the surrounding records before excluding a hit.

- **`references/pipeline.md` §Marker** A scene flag can pass even with a broken string heap. Validate the live allocator chain. Special's lazy constructors have many copies of the pool size, so changing one literal had no effect.
- **`references/pipeline.md` §Width gate** Check repeated rows separately. Special's ability card at frame 1380 showed the ID and only 27 of 34 cells on the last row. By 1450 the same card showed all 34.
