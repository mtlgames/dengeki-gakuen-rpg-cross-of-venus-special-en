"""The translation is complete and reviewed: exits 0 only when all three hold.

    python -X utf8 tools/translation_check.py

- batches.py lint: every line has English that fits its box and follows the glossary;
- qa_gate.py: every chapter as it reads today has a story review marked ok or fixed;
- redraw.py check: every picture with Japanese text in gfx/survey.tsv is redrawn, or kept with a reason.
"""
import subprocess
import sys

from build import ROOT
from skill import SCRIPTS

PY = [sys.executable, "-X", "utf8"]
JOBS = {
    "text": [str(ROOT / "tools/batches.py"), "lint"],
    "story": [SCRIPTS + "/qa_gate.py", "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts"],
    "pictures": [str(ROOT / "tools/redraw.py"), "check"],
}


def main():
    runs = {name: subprocess.Popen(PY + job, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, encoding="utf-8", errors="replace") for name, job in JOBS.items()}
    failed = []
    for name, run in runs.items():
        output = [line for line in run.communicate()[0].splitlines() if line.strip()]
        print(f"{name}: {'ok' if run.returncode == 0 else 'FAILED'}", *output[-20 if run.returncode else -1:], sep="\n  ")
        if run.returncode:
            failed.append(name)
    print("translation incomplete: " + ", ".join(failed) if failed else "translation complete")
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
