"""Verify centred choice, Yes/No, and confirm boxes in the QA tour with inkbox.py.

    python -X utf8 tools/qa_inkbox.py

Checks every measured centred prompt, Yes/No button pair, and typed-name display
from the latest English QA tour frames (work/qa/tour/_runs/) using $SKILL/scripts/inkbox.py.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS

PY = [sys.executable, "-X", "utf8"]
INKBOX = str(Path(SCRIPTS) / "inkbox.py")

# (label, png relative to ROOT, rects, extra inkbox flags)
# All Yes/No and warning boxes are 204 px wide (x=26..230), with Yes at x=60..116 and No at x=140..196.
CHECKS = [
    ("load_confirm", "work/qa/tour/_runs/load_screen/f001430.png",
     ["26,70,204,22", "60,97,56,10", "140,97,56,10"],
     ["--ink", "255,255,255", "--diff", "30", "--tol", "2"]),
    ("delete_confirm", "work/qa/tour/_runs/load_screen/f001680.png",
     ["26,70,204,22", "60,97,56,10", "140,97,56,10"],
     ["--ink", "255,255,255", "--diff", "30", "--tol", "2"]),
    ("name_confirm", "work/qa/tour/_runs/name_entry/f001500.png",
     ["26,262,204,22", "60,289,56,10", "140,289,56,10"],
     ["--ink", "255,255,255", "--diff", "30", "--tol", "2"]),
    ("name_typed_8ch", "work/qa/tour/_runs/name_entry/f001500.png",
     ["20,225,216,14"],
     ["--ink", "255,255,255", "--diff", "30", "--tol", "2"]),
    ("boss_rush_yn", "work/qa/tour/_runs/boss_rush/f000720.png",
     ["60,112,56,10", "140,112,56,10"],
     ["--ink", "255,255,255", "--diff", "30", "--tol", "2"]),
    ("dump_bet_yn", "work/qa/tour/_runs/minigame_4/f000620.png",
     ["49,302,62,10", "129,302,62,10"],
     ["--ink", "255,255,255", "--diff", "30", "--tol", "2"]),
]


def main() -> int:
    failed = 0
    for label, rel, rects, extra in CHECKS:
        png = ROOT / rel
        if not png.exists():
            print(f"MISSING  {label}: {rel}")
            failed += 1
            continue
        r = subprocess.run(PY + [INKBOX, str(png), *rects, *extra], cwd=ROOT,
                           capture_output=True, text=True, stdin=subprocess.DEVNULL)
        status = "ok" if r.returncode == 0 else f"FAIL ({r.returncode})"
        print(f"{label:22s} {status}")
        if r.returncode != 0:
            print(r.stdout.strip() or r.stderr.strip())
            failed += 1
    if failed:
        print(f"inkbox check FAILED ({failed} of {len(CHECKS)})")
        return 1
    print(f"inkbox check ok ({len(CHECKS)} screens)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
