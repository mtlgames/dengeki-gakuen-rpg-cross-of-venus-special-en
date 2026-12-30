"""Which pictures of Special are the base game's, pixel by pixel: the ground for reusing its gfx/ recipes.

    python -X utf8 tools/gfxdiff.py [--base ROM]     writes work/gfx/diff.tsv

One row per picture of Special: pack/file, size, frames, how it relates to Base (same, moved, changed, new), and the
Base picture it matches. Rows starting with `gone` are pictures of Base whose path no longer exists.
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import hashlib
import sys

import ndspy.rom

from build import ROOT, SOURCE
from gfx import load
from pack import unpack_archive

BASE = ROOT.parent / "dengeki-gakuen-rpg-cross-of-venus-en/rom/dengeki.nds"
OUT = ROOT / "work/gfx/diff.tsv"


def digest(picture):
    h = hashlib.sha1()
    for i in range(len(picture.frames)):
        a = picture.rgba(i).copy()
        a[a[..., 3] == 0] = 0
        h.update(repr(a.shape).encode() + a.tobytes())
    return h.hexdigest()


def read(job):
    path, raw = job
    name = path.removeprefix("data/")
    files = unpack_archive(raw) if name.endswith(".pack") else [(name, raw)]
    stem = name[:-5] if name.endswith(".pack") else "data"
    out = []
    for file, data in files:
        if file.endswith((".iba", ".bpg", ".ebp")):
            try:
                picture = load(file, data)
                shape = picture.rgba(0).shape
                out.append((f"{stem}/{file}", f"{shape[1]}x{shape[0]}", len(picture.frames), digest(picture)))
            except Exception as error:  # 3D textures the codec doesn't know
                out.append((f"{stem}/{file}", type(error).__name__, 0, hashlib.sha1(data).hexdigest()))
    return out


def pictures(path, pool):
    rom = ndspy.rom.NintendoDSRom(Path(path).read_bytes())
    jobs = [(rom.filenames.filenameOf(i) or "", bytes(f)) for i, f in enumerate(rom.files)]
    jobs = sorted((j for j in jobs if j[0].endswith((".pack", ".ebp"))), key=lambda j: -len(j[1]))
    return [row for rows in pool.map(read, jobs) for row in rows]


def main(argv):
    base = argv[argv.index("--base") + 1] if "--base" in argv else BASE
    with ProcessPoolExecutor(8) as pool:
        old, new = pictures(base, pool), pictures(SOURCE, pool)
    by_path = {r[0]: r for r in old}
    by_hash = {}
    for r in old:
        by_hash.setdefault(r[3], r[0])
    lines = []
    for path, size, frames, sha in sorted(new):
        there = by_path.get(path)
        if there and there[3] == sha:
            how, where = "same", path
        elif sha in by_hash:
            how, where = "moved", by_hash[sha]
        else:
            how, where = ("changed", path) if there else ("new", "")
        lines.append(f"{path}\t{size}\t{frames}\t{how}\t{where}")
    have = {r[0] for r in new}
    lines += [f"{r[0]}\t{r[1]}\t{r[2]}\tgone\t" for r in sorted(old) if r[0] not in have]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", "utf8", newline="\n")
    counts = {}
    for line in lines:
        how = line.split("\t")[3]
        counts[how] = counts.get(how, 0) + 1
    print(OUT.relative_to(ROOT), counts)


if __name__ == "__main__":
    main(sys.argv[1:])
