"""The story notes one batch needs: python -X utf8 tools/notes.py  -> build/notes_<batch>.md for every batch.

Takes the batch's chapter section of docs/synopsis.md, the voices of the characters who speak in it and every trap,
puzzle or repeated line of docs/story-notes.md that cites a row of the batch. A repeated line lists all its rows, so two
agents who each hold one of them write the same English.
"""
import re

import batches as b

ROOT = b.ROOT
IDS = re.compile(r"([IM]\d{5})(?:[–-]([IM]?\d{5}))?")


def cites(text):
    for m in IDS.finditer(text):
        first = int(m[1][1:])
        last = int(m[2].lstrip("IM")) if m[2] else first
        yield m[1][0], first, last


def blocks(text):
    """(heading, [note lines]) of story-notes; a table row or bullet is one note, a paragraph another."""
    top = head = ""
    for line in text.splitlines():
        if line.startswith("## "):
            top, head = line[3:], ""
        elif line.startswith("### "):
            head = line[4:]
        elif line.strip() and not re.fullmatch(r"[|\s:-]+", line):
            yield top, head, line.strip()


def main():
    synopsis = (ROOT / "docs/synopsis.md").read_text("utf8")
    notes = list(blocks((ROOT / "docs/story-notes.md").read_text("utf8")))
    sections = {}
    for part in re.split(r"(?m)^## ", synopsis)[1:]:
        for label in re.search(r"(?m)^scripts: (.*)$", part)[1].split():
            sections[label] = part
    entries = b.index()
    for path in b.existing():
        ids = [row[0] for row in b.read_tsv(path)]
        mine = {(i[0], int(i[1:])) for i in ids}
        rows = [entries[i] for i in ids]
        names = {n.replace("Fake ", "") for e in rows for n in (e["speaker"] or "").split("/") if n}
        out = [f"# Notes for {path.stem}\n\nGlossary wins over any wording here.\n",
               "## " + sections.get(rows[0]["chapter"], "")]
        voices, traps = [], []
        for top, head, line in notes:
            if top.startswith("Who"):
                m = re.match(r"[|*\s-]*\*\*(.+?)\*\*", line)
                if m and any(n in m[1] or n.split()[0] == m[1].split()[0] for n in names):
                    voices.append(line)
            elif any(k == t and a <= n <= z for k, a, z in cites(line) for t, n in mine):
                traps.append(line)
        for title, found in (("Who speaks here", voices), ("Lines to watch in this batch", traps)):
            if found:
                out.append(f"## {title}\n\n" + "\n".join(found) + "\n")
        target = ROOT / f"build/notes_{path.stem}.md"
        target.write_text("\n".join(out), "utf8", newline="\n")
        print(target.name, len(voices), "voices,", len(traps), "traps,", target.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
