# Skill Gotchas

Rough edges met while running the `translate-retro-game` skill on this project, for whoever maintains it.

- **`references/emulator-qa.md`, `scripts/emu.py`** Emulators run at idle priority. While another project ran a normal-priority job on every core (a six-process OCR sweep, 600 threads), a DeSmuME run got 0-6 s of CPU in 100 s and was reported as "the emulator froze: no CPU used for 180 s", although the ROM was fine: a known-good ROM stalled the same way. Check the machine's load before suspecting the ROM or route. Raising the one emulator PID that emu.py prints gets a short run through.
