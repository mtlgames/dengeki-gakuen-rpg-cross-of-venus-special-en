"""Phase 0 check: the skill's doctor with --guard and the smoke command, runnable from any shell.

    python -X utf8 tools/doctor_check.py

No "$(...)" in the command itself, so a harness without a POSIX shell can run it. Doctor runs the smoke command
through git's sh. Smoke boots the original dump.
"""
import os
import subprocess
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from skill import SCRIPTS

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SMOKE = ('python -X utf8 "$(python tools/skill.py)/scripts/emu.py" rom/dengeki_sp.nds --out work/qa/smoke '
         '--route tools/routes/boot.txt --smoke')

if __name__ == "__main__":
    # stdin=DEVNULL: a harness may start this with no valid stdin handle (WinError 6 in emu.py's Popen)
    sys.exit(subprocess.run([sys.executable, "-X", "utf8", os.path.join(SCRIPTS, "doctor.py"), REPO,
                             "--guard", "--smoke", SMOKE], cwd=REPO, stdin=subprocess.DEVNULL).returncode)
