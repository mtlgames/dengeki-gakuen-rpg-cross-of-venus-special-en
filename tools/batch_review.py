"""Batch review by the review agent: each pairs file of work/review/ that has no report yet is read.

    python -X utf8 tools/batches.py pairs b001 b002 --out work/review/r01.txt
    python -X utf8 tools/batch_review.py [--jobs N]        -> work/review/r01.md
    python -X utf8 tools/batch_review.py --fixes FILE      the reports' suggested lines as id<TAB>English

A report belongs to the exact pairs file it read: its first line keeps that file's SHA-1.
"""
from concurrent.futures import ThreadPoolExecutor
import argparse
from pathlib import Path
import re
import subprocess
import sys

from build import ROOT
from skill import SCRIPTS
from story_review import AGENT, BLOCK, PY, sha

FOLDER = ROOT / "work/review"


def current(pairs):
    report = pairs.with_suffix(".md")
    return report.exists() and report.read_text("utf8").startswith(f"<!-- text {sha(pairs)} -->")


def review(pairs):
    prompt = ((ROOT / "docs/reviewer-brief.md").read_text("utf8") + "\n\n## Your dispatch\nReview the pairs file "
              + pairs.relative_to(ROOT).as_posix() + " (relative to the repo root, your working folder). Read long files in "
              "parts. The file is UTF-8: in PowerShell use Get-Content -Encoding utf8.")
    text, draft = sha(pairs), pairs.with_suffix(".draft")
    done = subprocess.run(PY + [SCRIPTS + "/review_agent.py", AGENT, "--out", str(draft)], cwd=ROOT,
                          input=prompt.encode("utf8"), capture_output=True)
    if done.returncode:
        return f"{pairs.stem}: FAILED {done.stderr[-300:].decode('utf8', 'replace')}"
    pairs.with_suffix(".md").write_bytes(f"<!-- text {text} -->\n{draft.read_text('utf8')}".encode("utf8"))
    draft.unlink()
    found = re.search(r"^#+ Assessment\s*\n+(.*)", pairs.with_suffix(".md").read_text("utf8"), re.M)
    return f"{pairs.stem}: {found[1] if found else 'unreadable report'}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--fixes", type=Path)
    args = ap.parse_args()
    files = sorted(FOLDER.glob("r*.txt"))
    if args.fixes:
        rows = [row.split("\t") for p in files if current(p)
                for row in (BLOCK.search(p.with_suffix(".md").read_text("utf8")) or ["", ""])[1].splitlines()]
        rows = [r for r in rows if len(r) == 3]
        args.fixes.write_bytes("".join(f"{i}\t{en}\n" for i, _, en in rows).encode("utf8"))
        print(args.fixes, len(rows), "lines")
        return 0
    failed = 0
    with ThreadPoolExecutor(args.jobs) as pool:
        for line in pool.map(review, [p for p in files if not current(p)]):
            failed += "FAILED" in line or "unreadable" in line
            print(line, flush=True)
    return bool(failed)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
