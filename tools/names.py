"""Fill the name tables (cards, attacks, items, titles, plates) from script/names.txt: one full name everywhere.

    python -X utf8 tools/names.py           report names with no English, or too wide even for tools/narrow.py
    python -X utf8 tools/names.py --write   also write them into script/*.tsv (overwrites: edit names.txt, not the tsv)

Also fills lines that hold only punctuation, digits or Latin letters. Everything else, the map strip included, belongs to
tools/batches.py.
"""
import re
import sys

import batches
from batches import ROOT
from entext import ascii_form, layout_problems, plain, punctuation

BOXES = {"fighter", "battle-name", "battle-Item", "card-name", "CardList", "shop-name", "theme", "item-name", "key-name",
         "skill-name", "books", "book-title", "series", "CharacterList", "character", "speaker", "default",
         "Gakuen_TanpenSelect"}
ROW = re.compile(r"[A-Z]\d{5}")


def key(text):
    text = ascii_form(re.sub("<BR>", "/", text, flags=re.I)).replace("〜", "~").replace("〇", "○")
    return re.sub(r"[\s　]", "", text)


def table():
    out = {}
    for line in (ROOT / "script/names.txt").read_text("utf8").splitlines():
        if line and not line.startswith("# "):
            jp, *name = line.split(" = ")
            # "battle-Item:JP = English" holds for that box only, "B00117:JP = English" for that row
            box, _, rest = jp.partition(":")
            jp = f"{box}:{key(rest)}" if rest and (box in BOXES or ROW.fullmatch(box)) else key(jp)
            if len(name) != 1 or out.get(jp, name[0]) != name[0]:
                raise ValueError(f"names.txt: bad or conflicting row {line!r}")
            out[jp] = name[0]
    return out


def english(e, names):
    box, jp = e["box"], e["_row"]["jp"]
    if box == "choice" and jp in ("はい", "いいえ"):
        return "Yes" if jp == "はい" else "No"
    if box == "dialogue":  # "<item> を手に入れました", "<person> が仲間になりました"
        text = plain(jp).replace(" / ", "")
        for tail, line in (("を手に入れました", "You got {}!"), ("が仲間になりました", "{} joined the party!")):
            if text.endswith(tail) and (name := names.get(key(text[:-len(tail)]))):
                return line.format(name)
    name = next((names[k] for k in (f"{e['id']}:{key(jp)}", f"{box}:{key(jp)}", key(jp)) if k in names), None) if box in BOXES else None
    if name:
        if breaks := len(re.findall("<BR>", jp, re.I)):
            name = "\\n".join(name.rsplit("/", breaks))
        if problems := layout_problems(box, name, jp):
            print(f"{box} {e['id']} {jp}: {problems}")
            return None
        return name
    if not batches.JAPANESE.search(jp):
        return punctuation(jp) if box != "books" else ascii_form(plain(jp))
    return None


def main():
    names, new, missing = table(), {}, []
    for _, _, entries in batches.docs():
        for e in entries:
            en = english(e, names)
            if en is not None:
                new[batches.entry_key(e)] = en
                if e["box"] in BOXES and en != e["en"]:
                    missing.append(f"{e['id']}\t{e['box']}\t{e['jp']}\tthe script says {e['en']!r}, names.txt {en!r}")
            elif e["box"] in BOXES:
                missing.append(f"{e['id']}\t{e['box']}\t{e['jp']}")
    print("\n".join(missing))
    print(f"{len(new)} filled, {len(missing)} without English or spelled differently in the script")
    if "--write" in sys.argv:
        batches.merge(new, True)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
