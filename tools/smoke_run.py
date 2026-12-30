"""The skill's emu.py with the emulator at normal instead of idle priority. Same arguments.

    python -X utf8 tools/smoke_run.py rom/dengeki_sp.nds --out work/qa/smoke --route tools/routes/boot.txt --smoke

For one short gate run only (tools/doctor_check.py). At idle priority a normal-priority job on every core starves the
emulator until emu.py calls it frozen. Tours, warps and playtests keep calling emu.py itself: many emulators at
normal priority would do the same to everybody else.
"""
import subprocess
import sys

from skill import SCRIPTS

sys.path.append(SCRIPTS)
import emu

if __name__ == "__main__":
    if not hasattr(emu, "LOW_PRIORITY"):
        sys.exit("smoke_run.py: emu.py no longer has LOW_PRIORITY; see how it sets the emulator's priority now")
    emu.LOW_PRIORITY = getattr(subprocess, "NORMAL_PRIORITY_CLASS", 0)
    sys.exit(emu.main())
