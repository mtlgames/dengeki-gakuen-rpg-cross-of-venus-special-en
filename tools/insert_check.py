"""Phase 7's one command: the English build is made of the checked text and pictures and touches nothing else.

    python -X utf8 tools/insert_check.py

1. tools/check.py: tests and batches.py lint (every line fits its box, control codes and glossary);
2. tools/translation_check.py: story verdicts, every picture and video redrawn, names in pictures;
3. tools/build.py: the script and the redrawn graphics go back into the cart;
4. the built cart against the dump, file by file (romdiff.py's byte ranges can't be used: packs change size and move).
   Only the files, pack member types and header fields listed below may differ;
5. docs/polish.md has no open line.
"""
from collections import Counter
from fnmatch import fnmatch
from pathlib import Path
import subprocess
import sys

import ndspy.rom

from build import OUTPUT, ROOT, SOURCE
from pack import unpack_archive

PY = [sys.executable, "-X", "utf8"]
FILES = ("data/*.pack", "data/font15_1.bin", "data/newfont.bin", "data/moji.ebp", "data/opening.mods", "data/warp*.mods")
MEMBERS = {".bin", ".bpg", ".ebp", ".iba", ".ifb", ".str"}  # text, pictures and script classes
# arm9: code patches and its strings; iconBanner: the title on the console's menu; pad088: rewritten with the header
FIELDS = {"arm9", "iconBanner", "pad088", "files", "filenames"}


def stray(source=SOURCE, built=OUTPUT):
    """What differs between the two carts and may not."""
    a, b = (ndspy.rom.NintendoDSRom(Path(p).read_bytes()) for p in (source, built))
    bad = [f"header field {key}" for key in vars(a) if key not in FIELDS and getattr(a, key) != getattr(b, key)]
    if str(a.filenames) != str(b.filenames) or len(a.files) != len(b.files):
        return bad + ["the file table's names or count"], Counter()
    changed = Counter()
    for i, (old, new) in enumerate(zip(a.files, b.files)):
        if old == new:
            continue
        name = a.filenames.filenameOf(i) or f"file {i}"
        if not any(fnmatch(name, pattern) for pattern in FILES):
            bad.append(name)
            continue
        changed["files"] += 1
        if not name.endswith(".pack"):
            continue
        before, after = unpack_archive(bytes(old)), unpack_archive(bytes(new))
        if [n for n, _ in before] != [n for n, _ in after]:
            bad.append(f"{name}: member names or count")
            continue
        for (member, x), (_, y) in zip(before, after):
            if x != y:
                kind = Path(member).suffix
                changed[kind] += 1
                if kind not in MEMBERS:
                    bad.append(f"{name}::{member}")
    return bad, changed


def main():
    for tool in ("check.py", "translation_check.py", "build.py"):
        if subprocess.call(PY + [str(ROOT / "tools" / tool)], cwd=ROOT, stdin=subprocess.DEVNULL):
            print(f"insert check FAILED: {tool}")
            return 1
    bad, changed = stray()
    print("changed:", ", ".join(f"{n} {kind}" for kind, n in sorted(changed.items())))
    if bad:
        print("insert check FAILED: written outside the allowed places", *bad, sep="\n  ")
        return 1
    polish = (ROOT / "docs/polish.md").read_text("utf8").splitlines()
    if left := [line for line in polish if line.lstrip().startswith("- [ ]")]:
        print("insert check FAILED: open lines in docs/polish.md", *left, sep="\n  ")
        return 1
    print("insert check ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
