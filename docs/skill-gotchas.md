# Skill Gotchas

Rough edges met while running the `translate-retro-game` skill on this project, for whoever maintains it.

- **`references/pipeline.md` §Identity build** In Special, checking directory padding and stored sizes alone leaves 13 archives ambiguous between 32 and 512 bytes. Check the padding after the LZSS EOF token as well.

- **`references/emulator-qa.md`, `scripts/emu.py`** Emulators run at idle priority. While another project ran a normal-priority job on every core (a six-process OCR sweep, 600 threads), a DeSmuME run got 0-6 s of CPU in 100 s and was reported as "the emulator froze: no CPU used for 180 s", although the ROM was fine: a known-good ROM stalled the same way. Check the machine's load before suspecting the ROM or route. A harness re-running a phase check can't raise a PID by hand, so the phase 0 check failed there: `tools/smoke_run.py` sets `emu.LOW_PRIORITY` to normal for that one smoke. An `emu.py --priority normal` option would replace it.

- **`references/pipeline.md` §Extract** Single-kanji names followed by NUL can also be valid MOJI pointer words (奏 at `System/card.bin+0x2318`) or aligned 3D model values (桜). Verify the surrounding records before excluding a hit.

- **`references/pipeline.md` §Marker** A scene flag can pass even with a broken string heap. Validate the live allocator chain. Special's lazy constructors have many copies of the pool size, so changing one literal had no effect.
- **`references/pipeline.md` §Width gate** Check repeated rows separately. Special's ability card at frame 1380 showed the ID and only 27 of 34 cells on the last row. By 1450 the same card showed all 34.

- **`references/platform-nds.md`** Special's TEX4x4 map textures store palette, then texels, then palette indices, unlike the usual texels, indices, palette. Read in the wrong order they decode to noise without any error.
- **`references/platform-nds.md`** Special's cart holds nameless files, so `rom.filenames.filenameOf(i)` returns None. Copied tools that do `name.endswith(...)` crash on them.
- **`references/graphics.md`** `ndspy.NintendoDSRom` keeps a 256 MB cart in memory several times over. Six worker processes ran the machine out of memory; reading only the FAT and FNT through `mmap` fixed it (`gfxsheet.cart_files`).
- **`references/translation.md` §Review** Sixteen `codex exec` reviews at once next to an emulator run ended two of them with "memory allocation of 536870912 bytes failed". Eight ran through. A run over an empty folder exits 0 and says nothing, so check that the reports exist.
- **`references/graphics.md` §Survey** A faint watermark (the logo on the Dump table's felt, `mg04_00.iba`) was missed on a contact sheet of 1,000 pictures and found on the first in-game shot. Look at full-screen backgrounds at 1x or larger on a sheet of their own.
- **`assets/batches.py` `fix`** A fix also goes to every other row with the same Japanese and the same English. When the fix depends on the row (a wrong label in the original, a message shared by two screens), list the twins with their own English in the same file, and read `N entries changed` against the number of lines.

- **`references/translation.md` §Story pass** A script stored by map or event doesn't export in play order: here the ending came before its setup, and every chapter still got an `ok`. Keep a list of scenes in play order in the repo (`docs/story-order.tsv`), print each scene's label (branch, repeat, optional, ending) in the chapter file, and stop when a scene isn't listed.
- **`references/graphics.md` §Survey** A survey check that accepts any reason lets agents waive work. Give the rows states (redrawn, nothing Japanese, never loaded, left in Japanese) and accept the last one only with a ruling of the owner that names the picture.
- **`references/graphics.md` §Parallel redraws** The plugin's `hooks/tsv_cols.py` flags every edit of a recipe file whose erase-only rows have 4 columns, although the format allows them. Seven agents reported it and each had to decide to ignore it.
- **`references/translation.md` §Review** `cmd > log; tail log` returns tail's exit code. A background encode that died with a MemoryError was reported as "completed (exit code 0)".
- **`references/graphics.md` §Parallel redraws** Erasing that eats the art (an eye, half a face) passed both the agents and a look at contact sheets; an outside reviewer found it. Rank the pictures by how many art pixels the erase rows change outside the new letters, and look at the top of that list zoomed.

- **`references/translation.md` §Story pass** A reviewer reading one chapter at a time reports a rule broken in many places (a villain gendered before the reveal) a few lines per round, so the rounds repeat. After the first such finding, search every chapter for the pattern and fix all of them before the next run.
- **`references/emulator-qa.md` §Debug tool** A warp script that queues its own presses didn't reach its scene when `emu.py --route` was given too (the run stayed on the title). Load the scene's savestate with `--state-in` and play the route from there.
- **`assets/release.py`** `release.py --version X.Y` refuses to overwrite existing files in `release/` without `--force`, so a `docs/status.json` phase-9 `check` that a harness re-runs after the zip exists must include `--force`.
