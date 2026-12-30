"""Story pass by the review agent: every chapter whose text changed since its last report is read again.

    python -X utf8 tools/story_review.py export         write today's chapters and refresh the manifest
    python -X utf8 tools/story_review.py run [--jobs N] review the chapters that have no report on today's text
    python -X utf8 tools/story_review.py status         assessment per chapter, and the open findings
    python -X utf8 tools/story_review.py fixes FILE     collect the reports' suggested lines as id<TAB>English

A report counts only for the exact text it read: its first line keeps the SHA-1 of the chapter file. `run` writes the
verdict that qa_gate.py checks, straight from the report's assessment; nothing here marks a chapter as fixed by hand.
"""
from concurrent.futures import ThreadPoolExecutor
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

from build import ROOT
from skill import SCRIPTS

STORY = ROOT / "work/qa/story"
MANIFEST, VERDICTS, REPORTS = STORY / "manifest.tsv", STORY / "verdicts", STORY / "reports"
DECLINED = ROOT / "docs/story-declined.md"  # suggestions turned down, with the reason
AGENT = "codex"  # docs/decisions.md D8
PY = [sys.executable, "-X", "utf8"]
BLOCK = re.compile(r"^#+ Fixes\s*\n+```\w*\n(.*?)^```", re.S | re.M)


def sha(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()


def write_chapters(folder):
    subprocess.run(PY + [str(ROOT / "tools/batches.py"), "chapters", "--out", str(folder)], cwd=ROOT, check=True,
                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)


def stale():
    """Differences between today's script and the exported chapters. tools/translation_check.py fails on any."""
    with tempfile.TemporaryDirectory(dir=ROOT / "work") as folder:
        write_chapters(folder)
        now = {p.name: sha(p) for p in Path(folder).glob("*.txt")}
    kept = {p.name: sha(p) for p in (STORY / "chapters").glob("*.txt")}
    listed = {Path(line.split("\t")[1]).name: line.split("\t")[2] for line in MANIFEST.read_text("utf8").splitlines() if line}
    return sorted({name for name in now.keys() | kept.keys() | listed.keys()
                   if not now.get(name) == kept.get(name) == listed.get(name)})


def export():
    write_chapters(STORY / "chapters")
    subprocess.run(PY + [SCRIPTS + "/qa_gate.py", "init", str(MANIFEST), str(STORY / "chapters"), "--glob", "*.txt"],
                   cwd=ROOT, check=True, stdin=subprocess.DEVNULL)


def current(chapter):
    report = REPORTS / (chapter.stem + ".md")
    return report if report.exists() and report.read_text("utf8").startswith(f"<!-- text {sha(chapter)} -->") else None


def assessment(report):
    return note(report)[0]


def note(report):
    """(ok, issue or unreadable, the assessment on one line)"""
    found = re.search(r"^#+ Assessment\s*\n+([\s*`_]*(ok|issue).*)", report.read_text("utf8"), re.M | re.I)
    return (found[2].lower(), " ".join(found[1].split())) if found else ("unreadable", "")


def verdict(chapter):
    """The verdict file of a chapter, from its report's own words."""
    report = REPORTS / (chapter.stem + ".md")
    result, words = note(report)
    text = report.read_text("utf8").split()[2]
    (VERDICTS / (chapter.stem + ".tsv")).write_bytes(
        f"{chapter.stem}\t{'ok' if result == 'ok' else 'issue'}\t{AGENT} on text {text[:10]}: {words}\n".encode("utf8"))
    return result


def review(chapter):
    start, report = time.time(), REPORTS / (chapter.stem + ".md")
    prompt = "\n\n".join([(ROOT / "docs/story-reviewer-brief.md").read_text("utf8"), DECLINED.read_text("utf8"),
                          "## Your dispatch\nReview the file " + chapter.relative_to(ROOT).as_posix() + " (relative to the "
                          "repo root, your working folder). Read long files in parts. The file is UTF-8: in PowerShell use "
                          "Get-Content -Encoding utf8."])
    text, draft = sha(chapter), REPORTS / (chapter.stem + ".draft")
    done = subprocess.run(PY + [SCRIPTS + "/review_agent.py", AGENT, "--out", str(draft)], cwd=ROOT,
                          input=prompt.encode("utf8"), capture_output=True)
    if done.returncode:
        return f"{chapter.stem}: FAILED {done.stderr[-300:].decode('utf8', 'replace')}"
    report.write_bytes(f"<!-- text {text} -->\n{draft.read_text('utf8')}".encode("utf8"))
    draft.unlink()
    result = verdict(chapter)
    return f"{chapter.stem}: {result} ({time.time() - start:.0f}s)"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("export", "run", "status", "fixes"))
    ap.add_argument("file", nargs="?", type=Path)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--only", default=".", help="regex on chapter file names")
    args = ap.parse_args()
    if args.command == "export":
        return export()
    chapters = [c for c in sorted((STORY / "chapters").glob("*.txt")) if re.search(args.only, c.name)]
    if args.command == "run":
        for folder in (REPORTS, VERDICTS):
            folder.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(args.jobs) as pool:
            for line in pool.map(review, [c for c in chapters if not current(c)]):
                print(line, flush=True)
        return
    lines = []
    for chapter in chapters:
        report = current(chapter)
        if args.command == "status":
            if report:
                verdict(chapter)
            print(f"{chapter.stem}: {assessment(report) if report else 'no report on this text'}")
        if not report:
            continue
        for row in (BLOCK.search(report.read_text("utf8")) or ["", ""])[1].splitlines():
            if len(cols := row.split("\t")) == 3:
                lines.append((chapter.stem, *cols))
                if args.command == "status" and cols[1] != "M":
                    print("   ", *cols)
    if args.command == "fixes":
        args.file.write_bytes("".join(f"{i}\t{en}\n" for _, i, _, en in lines).encode("utf8"))
        print(args.file, len(lines), "lines")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
