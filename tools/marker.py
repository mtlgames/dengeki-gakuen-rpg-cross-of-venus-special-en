"""Build a disposable English width probe. Never write marker text to script/."""
import argparse
from collections import Counter
import hashlib
import re
import time

from english import ROOT, insert, rows
from marker_tour import ROM, WORK, run, tour

BOXES = ROOT / "docs/boxes.tsv"
SAMPLE = " The quick brown fox jumps over 0123456789"
TRACE = {"Actor", "ActorDevice", "BattleSystem", "MapScript", "Object", "Talk", "ScreenEffect", "Main"}


def group(r):
    box, jp, n = r["box"], r["jp"], int(r["id"][1:])
    if not box or box in TRACE or box in ("novel", "Gakuen_TanpenSelect"):
        return None
    if box == "Walk":
        return "map" if n == 11910 else None
    if r["id"] in ("I09555", "I00243", "I45560", "I45579", "I45596") or jp in ("コア=", "ユニット=", "アビリティ="):
        return None
    if box == "GameData":
        if n in (46059, 46259, 46265, 46345):
            return None
        if n in (46074, 46075):
            return "default"
        if n == 46246:
            return "notice"
        if n <= 46169 or 46210 <= n <= 46227:
            return "key-desc" if n % 2 else "key-name"
        return "key-name" if n in (46170,46177,46179,46181,46183,46186,46195,46197,46199,46201,46203,46205,46207) else "key-desc"
    if r["id"] == "A00017":
        return "drop"
    if box == "dialogue":
        if r["pack"].startswith("Rpg_") and re.match(r"^(　{2}|[０-９Ｓ]+章　)", jp):
            return "map"
        if 14796 <= n <= 14815 or jp in ("はい", "いいえ"):
            return "choice"
        return "dialogue"
    if box in ("RPG", "Gakuen_Tosyo") or jp.startswith("<SE0>"):
        return "dialogue"
    if box in ("debug", "DebugMenuBase"):
        return "cursor" if jp == "→" else "debug"
    if box in ("Menu_Name", "Rpg_Password"):
        if jp == "「":
            return "quote"
        if jp.startswith("」<BR>"):
            return "purchase"
        return "confirm" if jp.startswith("」") else "input"
    if box == "Menu_Waza":
        return "skill-name" if n == 10804 else "skill-description"
    if box == "Zukan_Character":
        return None  # CharacterList[0] lookup key and a flag trace
    if box == "Menu_SaveLoad" and n <= 10439:
        return "slot"
    if box == "Menu_SaveLoad" and n in (10451, 10452, 10463, 10475):
        return "slot-prefix" if n == 10451 else "slot-action"
    if box == "Menu_Levelup" and n != 10065:
        return "level"
    if box == "CardMenu":
        if n in (330, 336, 339):
            return "card-join"
        if n in (338, 340):
            return "card-points"
        if n in (331, 333, 487, 491):
            return "card-confirm"
        if 380 <= n <= 396:
            return "filter"
        if 455 <= n <= 458:
            return "digit"
    if jp.startswith("／"):
        return "type"
    if jp == "「":
        return "quote"
    if jp.startswith("」"):
        return "purchase"
    if box == "Zukan_Book":
        return "award"
    if box == "MiniGame_004":
        if n in (13316, 13317):
            return "bet-prefix" if n == 13316 else "bet-suffix"
        if n in (13320, 13353, 13378):
            return "dump-confirm"
        return "dump-rules"
    if box.startswith("MiniGame"):
        return "casino"
    if box in ("Menu_SaveLoad","Menu_Rpg","Menu_Item","CardMenu","Menu_Option","Menu_Levelup",
               "Menu_Logo","Gakuen_Yuugi","Gakuen_Kobai_Item","Gakuen_Kobai_Card","Zukan_Book"):
        return "notice"
    if box.startswith("BookList"):
        return "books"
    if box == "battle-name" and r["id"][0] == "A":
        return "fighter"
    if box == "theme":
        return "shop-name" if r["member"] == "card.bin" else "card-name"
    if box.startswith("card-") and r["member"] == "card.bin":
        return "shop-" + box[5:]
    return box


def windows():
    return {a: (int(c), int(e.split()[0])) for a,b,c,d,e in
            (s.split("\t") for s in BOXES.read_text("utf8").splitlines()[1:] if s and not s.startswith("#"))}


def marker(row, box, width, height):
    label = "[" + row["id"] + "]"
    if width < 8:
        label = row["id"][-width:]
    tag = re.match(r"^(?:<SE0>|<C.>)*", row["jp"])[0]
    line = (label + SAMPLE)[:width]
    # Vary byte sums to spread the probes across the VM's 1024 buckets.
    if box in ("debug", "dialogue", "shop-name", "shop-description"):
        n = int(row["id"][1:])
        fill = chr(65 + n % 26) if n % 2 else chr(97 + n % 26)
        line = (label + SAMPLE[:1+n%14]).ljust(width, fill)
    if width > len(label):
        line = line[:-1] + "W"
    if box == "banner":
        return line + "\nCross of Venus\nASCII MEDIA WORKS"
    if box == "purchase":
        return "><BR>" + line
    if box == "card-join":
        return label + "<BR>" + line
    if box == "dialogue":
        height = 3 if row["id"] == "I00532" else min(height, row["jp"].count("<BR>")+1)
        lines = [line] * height
        if height == 3:
            lines[2] = line[:33] + "W"
        if row["id"] == "I00564":
            lines[1] = "%NAME% " + line[:25]
        return tag + "<BR>".join(lines)
    if box in ("notice", "casino", "award", "dump-rules"):
        height = min(height, row["jp"].count("<BR>") + 1)
    if box == "skill-description" and row["id"][0] == "I":
        height = 1
    return tag + "<BR>".join([line] * height)


def visible(value):
    value = re.sub(r"<R2>.*?<R3>|<R1>|<C[0-9A-F]>|<SE[01]>", "", value)
    value = re.sub("<[Bb][Rr]>|[{]lf[}]", "\n", value)
    return value.replace("%NAME%", "W"*10).replace("{tab}", " ")


def measure(box, text, limits):
    """Enforce the pixel budget even for composed fields marked px."""
    width, height = limits[box]
    lines = text.split("\n")
    if len(lines) > height:
        raise ValueError(f"{box}: more than {height} lines")
    for i, line in enumerate(lines):
        cap = width
        if box == "dialogue" and i == 2:
            cap = 34
        if box == "purchase" and i == 0:
            cap = 1
        if box == "card-join" and i == 0:
            cap = 8
        pixels = len(line.encode("ascii")) * 6
        if pixels > cap * 6:
            raise ValueError(f"{box}: {pixels}px > {cap*6}px ({line})")


def export():
    WORK.mkdir(parents=True, exist_ok=True)
    lines = ["id\tgroup\tjp\ten"]
    skipped = ["id\tbox\tjp"]
    over = ["id\tgroup\tjp_cells\tbudget"]
    limits = windows()
    edits = {}
    seen = Counter()
    for row in rows():
        box = group(row)
        key = row["id"]
        if not box:
            if row["kind"] != "data":
                skipped.append("\t".join([key, row["box"], row["jp"]]))
            continue
        if box == "banner":
            edits[key] = marker(row, box, 20, 3).encode("utf-16le")
            continue
        value = marker(row, box, *limits[box])
        edits[key] = value.encode("ascii")
        jp, en = visible(row["jp"]), visible(value)
        measure(box, en, limits)
        cells = max(len(x.encode("cp932")) for x in jp.split("\n"))
        if cells > limits[box][0]:
            over.append(f"{key}\t{box}\t{cells}\t{limits[box][0]}")
        lines.append("\t".join([key, box, jp.replace("\n", r"\n"), en.replace("\n", r"\n")]))
        seen[box] += 1
    if set(seen) != set(limits) or sum(seen.values()) != 13095:
        raise ValueError(f"unexpected coverage: {seen}")
    for name, data in (("text", lines), ("excluded", skipped), ("jp-over", over)):
        (WORK / (name+".tsv")).write_text("\n".join(data)+"\n", "utf8")
    print(f"{len(seen)} boxes, {len(skipped)-1} exclusions, {len(over)-1} JP lines over English limits")
    return edits


def build():
    start = time.monotonic()
    edits = export()
    image = insert(edits)
    ROM.parent.mkdir(exist_ok=True)
    ROM.write_bytes(image)
    print(f"{ROM.name} {len(edits)} markers, "
          f"SHA-1 {hashlib.sha1(image).hexdigest()} ({time.monotonic()-start:.1f}s)", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="run cold boots, ink checks and boxes.py")
    args = parser.parse_args()
    build()
    if args.check:
        from marker_ink import check
        tour()
        check(BOXES)
        run("boxes.py", WORK / "text.tsv", BOXES)
