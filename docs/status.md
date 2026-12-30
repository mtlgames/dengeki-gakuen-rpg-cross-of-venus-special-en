# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started (phase 0 passed 2026-12-31). No build yet.
- **Done:**
  - Phase 0 (setup): repo wired (hooks, `rom.sha1`, DeSmuME QA fork qa-6), `emu.py --selfcheck` ok, `tools/doctor_check.py` 10/10 PASS, in-session guard canary blocked. The boot route `tools/routes/boot.txt` (same as the base game's) goes title -> New Game -> name entry -> first dialogue.
  - `rom/dengeki_sp.nds` is a hardlink to the original file name in `rom/`; every command uses the short name.
- **Next:** phase 1. Start from the base game's repo, `../dengeki-gakuen-rpg-cross-of-venus-en` (docs/decisions.md D11; it had passed phase 5 on 2026-12-31 and may be further along): its `docs/re/`, `tools/pack.py`, `tools/text_formats.py`, `tools/gfx.py`. First comparison of the two dumps (whole files by SHA-1, archives not unpacked):

  | | Base | Special |
  |---|---|---|
  | Header | `DENGEKI-RPG`, `CX9J` | `DENGEKIRPGSP`, `TPGJ` |
  | ROM size | 128 MiB | 256 MiB |
  | ARM9 | 759,192 B, no overlays | 517,204 B, 1 overlay |
  | Files | 3,000 (126.6 MB) | 3,115 (204.8 MB) |

  - By name: 234 files are identical, 2,764 have the same name but different bytes, 2 are only in the base game, 116 only in Special (many are `btl_ene_18_boss*.pack`).
  - Addresses from the base game's notes don't apply: the ARM9 differs. Whether it is compressed is not checked, nor whether the `.pack`/LZSS, `.ifb`, `MOJI`, `.ebp`/`.bpg`/`.iba` formats carry over. Prove each one here.
  - Measure how many Japanese lines match the base game's script before planning phase 6.
- **Open bugs:** none.
- **Waiting on the user:**
  - non-blocking: keyboard input in the DeSmuME window (`tools/desmume/desmume-qa/DeSmuME.exe`) is not checked, since this ran unattended; scripted input works.
- **Machine load:** other projects' jobs can starve the emulator, which runs at idle priority (`docs/skill-gotchas.md`). `tools/doctor_check.py` therefore smokes through `tools/smoke_run.py`, which is `emu.py` with the emulator at normal priority. Tested on two cores shared with six busy processes: normal passed in 37 s, idle got 4 s of CPU and timed out at 65 s. Use it only for a single short gate run; everything else stays on `emu.py`.
