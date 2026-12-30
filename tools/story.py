"""Read the script bytecode: who says each line, in which event, in the order the code shows it.

    python -X utf8 tools/story.py            write docs/story.tsv from the original ROM
    python -X utf8 tools/story.py --check    fail unless docs/story.tsv is what the ROM gives

A class body is `u16 BE string count, strings`, some fields, then `u16 BE method count` and per method
`u8 flag, u16 LE name, u8 locals, u32 BE size, code`. In the code 00..08 push a small integer, 09 a byte, 0A a
u16 LE and 0C a string by u16 LE index. A message call pushes the speaker number just before the text (CHAR_TALK:
speaker, portrait, text). System.Base CharName_IndexToNickName maps the number to the plate.
"""
import sys
from collections import defaultdict
from struct import unpack_from

from ndspy import rom as nds

from build import ROOT, SOURCE
from english import rows
from marker import group
from pack import unpack_archive
import text_formats as fmt

OUT = ROOT / "docs/story.tsv"
PLATES = "CharName_IndexToNickName"


def methods(code):
    """[(name index, start, end)]: the only offset whose chain of method headers ends exactly at the end."""
    for at in range(0, min(len(code) - 1, 4000)):
        count, = unpack_from(">H", code, at)
        pos, found = at + 2, []
        while pos + 8 <= len(code) and len(found) < count:
            flag, name = unpack_from("<BH", code, pos)
            size, = unpack_from(">I", code, pos + 4)
            if flag > 1:
                break
            found.append((name, pos + 8, pos + 8 + size))
            pos += 8 + size
        if count and len(found) == count and pos == len(code):
            return found
    return []


def number(code, end):
    """The integer pushed by the instruction ending at `end`, or None."""
    if end >= 2 and code[end - 2] == 0x09:
        return code[end - 1]
    if end >= 1 and code[end - 1] < 9:
        return code[end - 1]
    return None


def plates(cls):
    name = [s.decode("cp932") for s in cls.strings]
    start, end = next((a, b) for n, a, b in methods(cls.code) if n < len(name) and name[n] == PLATES)
    out, at = {}, start
    while at < end:  # push number, load arg, compare, jump, push string, return
        at = cls.code.find(b"\x16\x79\x0d", at, end)
        if at < 0:
            return out
        out[number(cls.code, at)] = name[unpack_from("<H", cls.code, at + 6)[0]]
        at += 8


def build():
    rom = nds.NintendoDSRom(SOURCE.read_bytes())
    by = defaultdict(dict)
    for row in rows():
        if row["id"][0] == "I":
            by[row["pack"], row["member"], row["owner"]][int(row["slot"])] = row
    packs = {}

    def cls(stem, member, owner):
        if stem not in packs:
            packs[stem] = dict(unpack_archive(rom.getFileByName(f"data/{stem}.pack")))
        return fmt.read_ifb(packs[stem][member])[int(owner.split(":")[0])]

    who = plates(cls("System", "script.ifb", "0:Base"))
    lines = ["id\tevent\tspeaker\tportrait"]
    for key, slots in by.items():
        text = {i for i, r in slots.items() if group(r)}
        if not text:
            continue
        c = cls(*key)
        code, name = c.code, [s.decode("cp932") for s in c.strings]
        spans = methods(code) or [(None, 0, len(code))]
        order, seen = [], {}
        for method, start, end in spans:
            for at in range(start, end - 2):
                if code[at] != 0x0C:
                    continue
                i, = unpack_from("<H", code, at + 1)
                if i not in text:
                    continue
                spk, face = number(code, at), ""
                if at >= 3 and code[at - 3] == 0x0C:
                    p, = unpack_from("<H", code, at - 2)
                    if p < len(name) and p not in text:
                        face, spk = name[p], number(code, at - 3)
                calls = {name[unpack_from("<H", code, j + 1)[0]] for j in range(at + 3, min(at + 10, end - 4))
                         if code[j] == 0x6E and unpack_from("<H", code, j + 1)[0] < len(name)}
                talk = any("TALK" in x for x in calls)
                if i not in seen:
                    seen[i] = [name[method] if method is not None and method < len(name) else "", [], face]
                    order.append(i)
                if talk and spk in who and who[spk] not in seen[i][1]:
                    seen[i][1].append(who[spk])
        for i in order + sorted(text - set(seen)):
            event, spk, face = seen.get(i, ("", [], ""))
            lines.append("\t".join([slots[i]["id"], event, "/".join(spk), face]))
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    text = build()
    if "--check" in sys.argv:
        sys.exit(0 if OUT.read_text("utf8") == text else "docs/story.tsv is stale: run tools/story.py")
    OUT.write_text(text, encoding="utf8", newline="\n")
    print(f"{text.count(chr(10)) - 1} lines, {sum(1 for x in text.splitlines()[1:] if x.split(chr(9))[2])} with a speaker")
