"""Verify actual letters in the cold-boot marker shots against the built ROM font."""
from functools import lru_cache
import shutil
from struct import unpack_from
import sys
import zlib

from ndspy.rom import NintendoDSRom
from skill import SCRIPTS
from marker_tour import ASCII, ROM, WORK

sys.path.append(SCRIPTS)
from sheet import read_png


@lru_cache(maxsize=16)
def masks(path):
    w, h, stride, scan = read_png(str(path))
    if (w, h) != (256, 384):
        raise ValueError(path)
    # Red is at full strength in the white and gold glyphs. Black text on
    # cream panels (including the dimmed book list) has zero red.
    tables = [bytes(int(i == ink) for i in range(256)) for ink in (0, 255)]
    if str(path).endswith("ending.png"):
        tables.append(bytes(int(i > 127) for i in range(256)))
    return [[row[::stride].translate(table) for row in scan] for table in tables]


def glyphs(font, text):
    columns = []
    for c in text:
        at = 0 if c == " " else (ord(c) + 0x213)*18
        bits = int.from_bytes(font[at:at+9], "little")
        columns.extend((bits >> (12*x)) & 4095 for x in range(6))
    lines = [bytes((col >> y) & 1 for col in columns) for y in range(12)]
    return lines


def positions(font, path, text):
    lines = glyphs(font, text)
    key = max(range(12), key=lambda i: sum(lines[i]))
    for scan in masks(path):
        for y in range(len(scan)-11):
            x = scan[y+key].find(lines[key])
            while x >= 0:
                if all(scan[y+i].startswith(line, x) for i,line in enumerate(lines)):
                    yield x,y
                x = scan[y+key].find(lines[key], x+1)


def locate(font, path, text):
    return next(positions(font, path, text), None)


def labels(font, path):
    """Read marker IDs without assuming where the game placed them."""
    atlas = {b"".join(glyphs(font, c)): c for c in "[IAMB0123456789]"}
    bracket = glyphs(font, "[")
    key = max(range(12), key=lambda i: sum(bracket[i]))
    for scan in masks(path):
        for y in range(len(scan)-11):
            row = scan[y+key]
            x = row.find(bracket[key])
            while 0 <= x <= 208:
                if all(scan[y+i].startswith(line, x) for i,line in enumerate(bracket)):
                    value = "".join(atlas.get(b"".join(line[j:j+6] for line in scan[y:y+12]), "?")
                                    for j in range(x+6, x+48, 6))
                    if value.endswith("]") and "?" not in value:
                        yield value[:-1], x, y
                x = row.find(bracket[key], x+1)


def battle_shots(font, route, frames, targets):
    # The first attack and each result stay on screen for different intervals.
    for frame in frames:
        path = WORK / route / f"f{frame:06d}.png"
        seen = {key for key, x, y in labels(font, path)}
        for name, expected in list(targets.items()):
            if expected <= seen:
                shutil.copyfile(path, WORK / (name + ".png"))
                del targets[name]
        if not targets:
            return
    raise ValueError(f"missing {route} shots: {targets}")


def pool_free(path):
    """Validate every block link in the live VM pool, including freed entries."""
    state = zlib.decompress(path.read_bytes()[32:])
    # DeSmuME qa-6 stores the main RAM chunk here. Check the SDK magic first.
    ram = memoryview(state)[50848:50848 + 0x400000]

    def word(addr):
        return unpack_from("<I", ram, addr - 0x02000000)[0]

    if word(0x02000BA8) != 0x2106C0DE:
        raise ValueError(f"{path}: unexpected state layout")
    pool = word(word(0x020DFBC4))
    size = word(pool)
    if size != 0x50000 or word(pool + 4) >= size:
        raise ValueError(f"{path}: damaged string pool")
    pos, free = 4, 0
    while pos < size - 8:
        block = word(pool + 8 + pos)
        following = block >> 8
        if following % 4 or not pos < following <= size - 8:
            raise ValueError(f"{path}: invalid pool link {pos:#x} -> {following:#x}")
        if not block & 1:
            free += following - pos
        pos = following
    return free


def check(boxes):
    font = NintendoDSRom.fromFile(ROM).getFileByName("data/newfont.bin")
    free = min((pool_free(path), path.stem) for path in (WORK / "states").glob("*.dst"))
    print(f"Least free space at scene checkpoints: {free[0]} bytes in {free[1]}")
    battle_shots(font, "special", range(800, 1240, 10), {"attack": {"B00269"}})
    battle_shots(font, "combat", range(1850, 3390, 8),
                 {"levelup": {"A00007", "A00012"}, "player": {"I46075"}, "loot": {"B00217", "A00017"}})
    missing = []
    text = (WORK / "text.tsv").read_text("utf8").splitlines()[1:]
    probes = {key: (box, en) for key, box, jp, en in (line.split("\t") for line in text)}
    for line in boxes.read_text("utf8").splitlines()[1:]:
        group, _, _, shot, note = line.split("\t")
        code = note.split()[1]
        if len(code) == 6:
            box, value = probes[code]
            if group != box:
                raise ValueError(f"{code} is {box}, expected {group}")
        else:
            value = code  # one- and two-cell components carry trailing digits
        rows = value.split(r"\n")
        starts = [{y - 16*i for x, y in positions(font, shot, label)} for i, label in enumerate(rows)]
        if not set.intersection(*starts):
            missing.append(group + " " + code)
    for i in range(0, 96, 32):
        if not locate(font, WORK / "probes/m0001_ascii.png", ASCII[i:i+32]):
            missing.append(f"ASCII row {i//32 + 1}")
    if missing:
        raise ValueError("missing marker ink: " + ", ".join(missing))
    print("Full probe lines and printable ASCII matched the game font in emulator shots.")


if __name__ == "__main__":
    font = NintendoDSRom.fromFile(ROM).getFileByName("data/newfont.bin")
    for pattern in sys.argv[1:]:
        for path in sorted(WORK.glob(pattern)):
            print(path.relative_to(WORK), *labels(font, path))
