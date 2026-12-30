"""The words drawn into pictures and videos spell names the way the script does.

    python -X utf8 tools/labels.py

Reads the texts of gfx/*.tsv and gfx/video/*.tsv. A word the script never uses that is one letter or so away from a name
of glossary.md or script/names.txt is a misspelling ("Ryuuji" for Ryuji). An ability card's art, in the encyclopedia and
in the battle, must carry the whole name that the card's record in script/moji.tsv has. A special move's plate in the
opening movie must read like a move of script/battle.tsv.
"""
from difflib import get_close_matches
import re
import sys

import batches
from redraw import GFX, ROOT, recipes, tsv

WORD = re.compile(r"[A-Za-z][A-Za-z'-]{3,}")
NEAR = 0.88  # Ryuuji:Ryuji is 0.91, Quantity:Quality 0.80


def words(text):
    text = re.sub(r"<[^>]*>|\\n|\n", " ", re.sub(r"\{\S+ |\}", "", text))
    return [re.sub(r"'[sS]$|[-']+$", "", w) for w in WORD.findall(text)]


def labels():
    for ops in recipes().values():
        for op in ops:
            if op[5]:
                yield op[0], op[5]
    for path in sorted((GFX / "video").glob("*.tsv")):
        for n, cols in tsv(path):
            yield f"{path.name}:{n}", cols[-1]


def misspelt(texts):
    names = {}
    lines = (ROOT / "script/names.txt").read_text("utf8").splitlines()
    for text in [line.split(" = ", 1)[1].replace("/", " ") for line in lines if " = " in line] + \
            [en for _, ens, _ in batches.glossary() for en in ens]:
        names |= {w.lower(): w for w in words(text) if w[0].isupper()}
    used = set(names)
    for path in (ROOT / "script").glob("*.tsv"):
        head, *rows = path.read_text("utf8").splitlines()
        if "en" in (head := head.split("\t")):
            used |= {w.lower() for row in rows for w in words(row.split("\t")[head.index("en")])}
    for where, text in texts:
        for word in words(text):
            if not used & {word.lower(), word.lower().removesuffix("s"), word.lower() + "s"} and (near := get_close_matches(word.lower(), names, 1, NEAR)):
                yield f"{where}: {word!r} is close to the name {names[near[0]]!r}"


def card_names():
    """(picture, name) of every ability card: its record in the encyclopedia names the picture."""
    records = {}
    for line in (ROOT / "script/moji.tsv").read_text("utf8").splitlines()[1:]:
        _, pack, member, *_, box, jp, en, _ = line.split("\t")
        if pack.startswith("Main_Zukan_card") and member.startswith("CD_"):
            record = records.setdefault((pack, member), {})
            if box == "card-name":
                record["name"] = en
            elif jp.endswith(".iba"):
                record["picture"] = jp[:-4]
    return [(r["picture"], r["name"]) for r in records.values() if len(r) == 2 and r["picture"][:2] not in ("c_", "u_")]


def shortened(cards):
    """An ability card carries its whole name, in the encyclopedia and in the battle."""
    drawn = {key: " ".join(re.sub(r"\\n|\n", " ", op[5]) for op in ops if op[5]) for key, ops in recipes().items()}
    for picture, name in cards:
        for key in (("Main_Zukan_card1", picture + ".iba"), ("btl_help", picture + ".bpg")):
            if drawn.get(key) != " ".join(re.sub(r"<BR>|\\n|\n", " ", name).split()):
                yield f"{'/'.join(key)} reads {drawn.get(key)!r}, the card is {name!r}"


def moves():
    """The English names the battle can show on a special move's plate."""
    rows = [line.split("\t") for line in (ROOT / "script/battle.tsv").read_text("utf8").splitlines()[1:]]
    return {row[10] for row in rows if row[8] in ("battle-name", "battle-Item")}


def plates():
    """(place, name) of every special move's plate in the opening movie."""
    return [(f"opening.tsv:{n}", cols[-1]) for n, cols in tsv(GFX / "video/opening.tsv") if cols[0] == "plate"]


def main():
    texts, cards, shown, names = list(labels()), card_names(), plates(), moves()
    bad = [*misspelt(texts), *shortened(cards)] if cards else ["no ability cards found in script/moji.tsv"]
    bad += [f"{where}: {name!r} is no move of script/battle.tsv" for where, name in shown if name not in names]
    print(*bad, f"{len(texts)} texts on pictures and videos, {len(cards)} ability cards, {len(shown)} move plates, {len(bad)} problems", sep="\n")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
