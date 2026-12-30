"""This game's side of tools/batches.py, which imports * from here after its generic ADAPTER section.

Entries are the rows the player can see: marker.group() decides, and the developer menu (Main_Debug, unreachable on a
retail cart) is left out. `jp` is the readable form (entext.plain), the raw row stays in `_row`. The English is kept
unwrapped; tools/entext.py wraps and measures it.
"""
import csv
import fnmatch
import re
from functools import lru_cache
from pathlib import Path

import entext
from entext import cells, group, layout_problems, plain

ROOT = Path(__file__).resolve().parents[1]
FILES = ("ifb", "moji", "battle", "arm9", "banner")
TOKEN = re.compile(r"<C[0-9A-F]>|%NAME%")
NEWLINE = entext.HARD
FREE = set()
VARIABLE = "%NAME%"
HONORIFICS = {"ちゃん": "-chan", "くん": "-kun", "さん": "-san", "様": "-sama", "先生": "-sensei", "先輩": "-senpai"}
SPEAKERS = {"%NAME%": "HERO"}
UNREACHABLE = {"debug", "cursor"}


@lru_cache(None)
def story_rows():
    """id -> (order, event, speaker) from tools/story.py."""
    rows = (ROOT / "docs/story.tsv").read_text("utf8").splitlines()[1:]
    return {r.split("\t")[0]: (n, *r.split("\t")[1:3]) for n, r in enumerate(rows)}


@lru_cache(None)
def speaker_names():
    out = dict(SPEAKERS)
    for line in (ROOT / "script/names.txt").read_text("utf8").splitlines():
        if " = " in line and not line.startswith("# "):
            jp, en = line.split(" = ")[:2]
            out[jp] = en
    return out


def speaker(names):
    table = speaker_names()
    norm = {"あら☆びっと（仮）": "あら☆びっと(仮)", "とかげ３２６号": "とかげ326号", "ぱぴおＺ": "ぱぴおZ", "？？？": "???"}
    return "/".join(table.get(norm.get(n, n), n) for n in names.split("/")) if names else ""


def chapter(row, box):
    """Section of the script a row belongs to; batches and story-pass chapters never mix two."""
    pack = row["pack"]
    if box in ("dialogue", "choice"):
        if m := re.match(r"(?:Chapter|Rpg)_Ep(\d\d)(_Area\d)?", pack):
            return "hub" + m[2][-1] if m[2] else "ep" + m[1]
        return "system"
    if box == "novel":
        return "novel" + (re.search(r"\d", row["member"]) or ["0"])[0]
    if box in ("synopsis", "profile", "credits"):
        return box
    return "tables"


@lru_cache(None)
def story_order():
    """id -> (chapter, segment number, label) from docs/story-order.tsv, the scenes in the order a player meets them.
    A segment runs in the order of the code from its line to the next listed line of the same scene, or to its end."""
    rows = [r.split("\t") for r in (ROOT / "docs/story-order.tsv").read_text("utf8").splitlines() if r and r[0] != "#"]
    order = {line: (where, n, label) for n, (where, line, label) in enumerate(rows, 1)}
    if len(order) != len(rows):
        raise SystemExit("docs/story-order.tsv lists a line twice")
    return order


def place(entries):
    """Story order and scene label of every entry. A scene is one event of one script; the game's maps and cutscenes are
    stored by map number, so docs/story-order.tsv says when each is met, and which are branches, endings or optional."""
    order, scenes, used, lost = story_order(), {}, set(), []
    for entry in entries:
        row = entry["_row"]
        entry["rank"] = entry["chapter"], 0, story_rows().get(row["id"], (0,))[0]
        if entry["box"] in ("dialogue", "choice"):
            scenes.setdefault((row["pack"], row["member"], row["owner"], entry["event"]), []).append(entry)
    for (_, _, owner, event), lines_ in scenes.items():
        now = None
        for entry in sorted(lines_, key=lambda e: e["rank"]):
            if entry["id"] in order:
                now = order[entry["id"]]
                used.add(entry["id"])
                if now[0] != entry["chapter"]:
                    lost.append(f"{entry['id']} is in {entry['chapter']}, not {now[0]}")
            elif now is None:
                if entry["chapter"] != "system":
                    lost.append(f"{entry['id']} starts a scene of {entry['chapter']} that is not listed")
                now = "", 0, " ".join(filter(None, (owner.split(":")[-1], event)))
            entry["rank"] = entry["chapter"], now[1], entry["rank"][2]
            entry["scene"] = now[2]
    if scenes:
        lost += [f"{line} is no line of dialogue" for line in order if line not in used]
    if lost:
        raise SystemExit("\n".join(["docs/story-order.tsv:", *lost[:20]]))


def docs():
    loaded = []
    for name in FILES:
        path = ROOT / "script" / (name + ".tsv")
        with open(path, encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE, quotechar=None)
            doc = {"fields": reader.fieldnames, "rows": list(reader)}
        entries = []
        for row in doc["rows"]:
            box = group(row) if row["kind"] != "data" else None
            if not box or box in UNREACHABLE:
                continue
            _, event, spk = story_rows().get(row["id"], (0, "", ""))
            entries.append({"id": row["id"], "jp": plain(row["jp"]), "en": row["en"], "box": box, "event": event,
                            "speaker": speaker(spk), "chapter": chapter(row, box), "_row": row})
        place(entries)
        entries.sort(key=lambda e: e["rank"])  # stable: tables keep file order
        loaded.append((path, doc, entries))
    yield from loaded


def entry_key(entry):
    return entry["id"]


def twin(entry):
    """Rows that take one translation: same Japanese in the same kind of box from the same speaker."""
    return entry["jp"], entry["box"], entry["speaker"]


def limit_label(entry):
    box = entry["box"]
    return f"{entext.max_lines(box, entry['_row']['jp'])}x{entext.cap(box, 1)}"


def lines(en):
    return TOKEN.sub("", en.replace(NEWLINE, "\n")).split("\n")


def width(line, entry):
    return cells(line)


def width_problems(entry, en):
    out = layout_problems(entry["box"], en, entry["_row"]["jp"]) if entry.get("box") else []
    if entry.get("box") == entext.NOVEL and (bad := sorted({c for c in en if c in entext.SYMBOLS})):
        out.append(f"the novel font has no {bad}")
    if entry.get("box") == "battle-Item" and len(en) > 31 and not entext.narrowed("battle-Item", en):
        out.append("over the 31-byte record")
    return out


def stub(en, jp=""):
    return []  # entext.wrap() balances an orphaned last word itself


def encodable(char):
    return " " <= char <= "~" or char in entext.SYMBOLS


def story(synopsis):
    """Each `## heading` with a `scripts: LABEL ..` line; labels are the chapter() names, globs allowed."""
    entries = [e for _, _, es in docs() for e in es]
    out, heading = [], None
    for line in synopsis.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            heading = line[3:].strip()
        elif heading and line.lower().startswith("scripts:"):
            globs = line.split(":", 1)[1].split()
            out.append((heading, [e for e in entries if any(fnmatch.fnmatch(e["chapter"], g) for g in globs)]))
    return out
