"""Phase 8's one command: smoke, Visual QA gate, inkbox alignment, and text coverage.

    python -X utf8 tools/qa_check.py

Exits 0 only when all four Phase 8 gates pass on the current build/dengeki_sp_en.nds:
1. Cold-boot smoke test (emu.py --smoke)
2. Visual QA manifest & verdicts (qa_gate.py check --polish docs/polish.md, build-hash gated)
3. Centred choice / confirm / credits boxes (tools/qa_inkbox.py -> inkbox.py)
4. Text coverage across all player-reachable strings (textcover.py)
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS

PY = [sys.executable, "-X", "utf8"]
STEPS = [
    ("smoke", PY + [
        str(Path(SCRIPTS) / "emu.py"), "build/dengeki_sp_en.nds",
        "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt", "--smoke",
    ]),
    ("visual-qa", PY + [
        str(Path(SCRIPTS) / "qa_gate.py"), "check",
        "work/qa/manifest.tsv", "work/qa/verdicts", "--polish", "docs/polish.md",
    ]),
    ("inkbox", PY + [str(ROOT / "tools/qa_inkbox.py")]),
    ("textcover", PY + [
        str(Path(SCRIPTS) / "textcover.py"),
        "work/qa/cover", "build/strings.tsv", "--waive", "docs/text_unshown.tsv",
    ]),
]


def main() -> int:
    for name, cmd in STEPS:
        print(f"=== {name} ===", flush=True)
        rc = subprocess.call(cmd, cwd=ROOT, stdin=subprocess.DEVNULL)
        if rc != 0:
            print(f"qa_check FAILED at {name} (exit {rc})")
            return rc
    print("qa_check ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
