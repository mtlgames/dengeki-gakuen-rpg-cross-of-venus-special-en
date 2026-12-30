"""Carry the base game's English over to the rows Special shares with it (docs/decisions.md D11). Only reads that repo.

    python -X utf8 tools/reuse.py             how many rows match, and how; lists rows whose English differs from Base's
    python -X utf8 tools/reuse.py --write     fill rows that have no English yet
    python -X utf8 tools/reuse.py --map FILE  base id<TAB>Special id for every aligned row, protected ones included
    --base DIR  the base repo or a snapshot of it (default ../dengeki-gakuen-rpg-cross-of-venus-en)

Ids differ between the games, so rows are aligned by their Japanese: first inside the same script class or table, in
order, then the same line in the same file, then the same line anywhere if Base has one English for it in that kind
of box. A line Base words in several ways is left out.
"""
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path
import sys

import batches
from build import ROOT
from english import rows

BASE = ROOT.parent / "dengeki-gakuen-rpg-cross-of-venus-en"


def load(folder):
    for name in ("arm9", "banner", "battle", "ifb", "moji"):
        with (Path(folder) / "script" / (name + ".tsv")).open(encoding="utf8") as f:
            header = next(f).rstrip("\n").split("\t")
            for line in f:
                yield dict(zip(header, line.rstrip("\n").split("\t"), strict=True))


def table(row):
    """The string pool a row sits in; class numbers may shift between the games, names don't."""
    return row["pack"], row["member"], row["owner"].split(":")[-1], row["id"][0]


def align(old, new):
    """Special id -> base row, for lines at the same place in the same table."""
    a, b = defaultdict(list), defaultdict(list)
    for part, source in ((a, old), (b, new)):
        for row in source:
            part[table(row)].append(row)
    out = {}
    for key in a.keys() & b.keys():
        x, y = [r["jp"] for r in a[key]], [r["jp"] for r in b[key]]
        for i, j, n in SequenceMatcher(None, x, y, autojunk=False).get_matching_blocks():
            out.update((b[key][j+k]["id"], a[key][i+k]) for k in range(n))
    return out


def english(old, new, pairs):
    """Special id -> (English, how it was found)."""
    near, far, out = defaultdict(Counter), defaultdict(Counter), {}
    for row in old:
        if row["en"]:
            near[row["pack"], row["member"], row["box"], row["jp"]][row["en"]] += 1
            far[row["box"], row["jp"]][row["en"]] += 1
    boxless = defaultdict(set)
    for (_, jp), texts in far.items():
        boxless[jp].update(texts)
    for row in new:
        old_row = pairs.get(row["id"])
        if row["kind"] == "data" or not batches.JAPANESE.search(row["jp"]):
            continue
        if old_row and old_row["en"] and old_row["box"] == row["box"]:
            out[row["id"]] = old_row["en"], "same place"
            continue
        for texts, how in ((near[row["pack"], row["member"], row["box"], row["jp"]], "same file"),
                           (far[row["box"], row["jp"]], "same box"), (boxless[row["jp"]], "other box")):
            if texts:
                out[row["id"]] = (next(iter(texts)), how) if len(texts) == 1 else ("", "several wordings")
                break
    return out


def main(argv):
    base = Path(argv[argv.index("--base") + 1]) if "--base" in argv else BASE
    old, new = list(load(base)), list(rows())
    pairs = align(old, new)
    if "--map" in argv:
        Path(argv[argv.index("--map") + 1]).write_text(
            "".join(f"{b['id']}\t{i}\n" for i, b in sorted(pairs.items())), "utf8", newline="\n")
        return 0
    found = english(old, new, pairs)
    counts, fill = Counter(), {}
    for _, _, entries in batches.docs():
        for e in entries:
            if not batches.JAPANESE.search(e["jp"]):
                continue
            en, how = found.get(e["id"], ("", "new line"))
            counts[how] += 1
            if how not in ("new line", "same place", "same file"):
                print(f"{how}: {e['id']}\t{e['box']}\t{e['jp']}\t{en}")
            if en and not e["en"]:
                fill[batches.entry_key(e)] = en
            elif en and e["en"] != en:
                print(f"differs: {e['id']}\t{e['jp']}\n    here {e['en']}\n    base {en}")
    print(dict(counts), len(fill), "to fill")
    if "--write" in argv:
        batches.merge(fill, True)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
