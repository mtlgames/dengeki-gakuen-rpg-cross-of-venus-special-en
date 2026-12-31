"""Full names in lists that are too narrow for them.

The message font draws a double-byte character as a 12x12 cell and a letter as a 6x12 one. A name wider than its list is
drawn in letters 4 or 3 pixels wide across a row of 12x12 cells, and those pictures take the places of kanji the English
game never shows. The game needs no new code: it prints the name as if it were a few kanji.

    python -X utf8 tools/narrow.py [--out FILE]      the names drawn this way, enlarged beside their lists' widths
"""
from functools import lru_cache
from pathlib import Path
import sys

NAMES = {"CardList", "shop-name", "books", "battle-name", "battle-Item", "speaker"}  # boxes that may use it, one line each
SPEAKER_CAP = 14  # event cutscenes (e.g. Baccano!) have an 84 px interior nameplate
ROWS = 12
# Letters that don't survive losing the middle columns of the 5-pixel game letter. Rows from the top, 12 at most.
DRAWN = {
    4: {
        "I": "# # # # # # # # # #", "i": ". # . # # # # # # #", "l": "# # # # # # # # # #", "!": "# # # # # # # # . #",
        "'": "# # #", ",": ". . . . . . . .# .# #.", "-": ". . . . . ###",
        "j": "..# ... ..# ..# ..# ..# ..# ..# ..# ..# #.# .#.", "f": ".## #.. #.. ### #.. #.. #.. #.. #.. #..",
        "t": "... #.. #.. ### #.. #.. #.. #.. #.. .##", "r": "... ... ... #.# ##. #.. #.. #.. #.. #..",
        "T": "##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
        "Y": "#...# #...# #...# .#.#. .#.#. ..#.. ..#.. ..#.. ..#.. ..#..",
        "A": ".##. .##. #..# #..# #..# #..# #### #..# #..# #..#",
        "K": "#..# #..# #.#. #.#. ##.. ##.. #.#. #.#. #..# #..#", "k": "#... #... #... #..# #.#. ##.. ##.. #.#. #..# #..#",
        "N": "#..# ##.# ##.# ##.# #.## #.## #.## #..# #..# #..#", "R": "###. #..# #..# #..# ###. #.#. #.#. #..# #..# #..#",
        "S": ".##. #..# #... #... .#.. ..#. ...# ...# #..# .##.", "s": ".... .... .... .##. #..# #... .##. ...# #..# .##.",
        "Z": "#### ...# ..#. ..#. .#.. .#.. #... #... #... ####", "z": ".... .... .... #### ...# ..#. .#.. .#.. #... ####",
        "&": ".#.. #.#. #.#. #.#. .#.. .#.. #.## #.#. #.#. .#.#", "x": ".... .... .... #..# #..# .##. .##. .##. #..# #..#",
        "J": "...# ...# ...# ...# ...# ...# ...# #..# #..# .##.",
    },
    3: {
        "I": "# # # # # # # # # #", "i": ". # . # # # # # # #", "l": "# # # # # # # # # #", "!": "# # # # # # # # . #",
        "'": "# # #", ",": ". . . . . . . .# .# #.", "-": ".. .. .. .. .. ##",
        "j": ".# .. .# .# .# .# .# .# .# .# #.", "f": ".# #. #. ## #. #. #. #. #. #.", "t": ".. #. #. ## #. #. #. #. #. .#",
        "r": ".. .. .. ## #. #. #. #. #. #.",
        "T": "### .#. .#. .#. .#. .#. .#. .#. .#. .#.", "Y": "#.# #.# #.# #.# .#. .#. .#. .#. .#. .#.",
        "A": ".#. .#. #.# #.# #.# #.# ### #.# #.# #.#",
        "K": "#.# #.# #.# ##. ##. ##. #.# #.# #.# #.#", "k": "#.. #.. #.. #.# #.# ##. ##. #.# #.# #.#",
        "N": "#..# ##.# ##.# ##.# #.## #.## #.## #..# #..# #..#", "R": "##. #.# #.# #.# ##. ##. #.# #.# #.# #.#",
        "S": ".## #.. #.. #.. .#. .#. ..# ..# ..# ##.", "s": "... ... ... .## #.. #.. .#. ..# ..# ##.",
        "Z": "### ..# ..# .#. .#. .#. .#. #.. #.. ###", "z": "... ... ... ### ..# .#. .#. .#. #.. ###",
        "&": ".#. #.# #.# #.# .#. .#. #.# #.# #.# .##", "x": "... ... ... #.# #.# .#. .#. .#. #.# #.#",
        "B": "##. #.# #.# #.# ##. #.# #.# #.# #.# ##.", "E": "### #.. #.. #.. ##. #.. #.. #.. #.. ###",
        "F": "### #.. #.. #.. #.. ##. #.. #.. #.. #..", "G": ".#. #.# #.# #.. #.. #.# #.# #.# #.# .##",
        "J": "..# ..# ..# ..# ..# ..# ..# #.# #.# .#.", "y": "... ... ... #.# #.# #.# #.# #.# .#. .#. #..",
        "e": "... ... ... .#. #.# #.# ### #.. #.# .#.", "g": "... ... ... .## #.# #.# #.# .## ..# #.# .#.",
    },
}
WIDE = "MWmw"  # keep the game's own five columns
SPACE = {4: 3, 3: 2}


@lru_cache(None)
def original():
    from build import SOURCE
    from gfxsheet import cart_files
    names, read = cart_files(SOURCE)
    return read(names.index("data/newfont.bin"))


def columns(ch, face):
    """The letter as 12-bit columns, top pixel in bit 0."""
    if rows := DRAWN[face].get(ch):
        rows = rows.split()
        return [sum((row[x] == "#") << y for y, row in enumerate(rows)) for x in range(len(rows[0]))]
    if not "!" <= ch <= "~":
        raise ValueError(f"no narrow {ch!r}")
    at = (ord(ch) + 0x213) * 18
    bits = int.from_bytes(original()[at:at+9], "little")
    full = [bits >> 12*x & 0xFFF for x in range(5)]
    return full if ch in WIDE else [full[i] for i in ((0, 1, 3, 4) if face == 4 else (0, 2, 4))]


def draw(text, face):
    out = []
    for ch in text:
        out += [0]*SPACE[face] if ch == " " else columns(ch, face) + [0]
    while out and not out[-1]:
        out.pop()
    return out


@lru_cache(None)
def fitted(text, width):
    """The text as 12-pixel cells of the widest face that fits `width` pixels, or None."""
    for face in DRAWN:
        line = draw(text, face)
        if len(line) <= width:
            line += [0] * (-len(line) % 12)
            if len(line) <= width:
                return tuple(tuple(line[i:i+12]) for i in range(0, len(line), 12))
    return None


def index(code):
    """Glyph number of a double-byte character, as 0x02053590 computes it."""
    a, b = code
    row = a - 0xC5 if a >= 0xE0 else a - 0x81 if a < 0x88 else a - 0x85
    return row*188 + b - (0x41 if b >= 0x80 else 0x40)


@lru_cache(None)
def codes():
    """12x12 picture -> the two bytes that print it. Takes rare kanji found nowhere in the game's text."""
    from english import rows
    from entext import cap, cells, group
    used, wanted = set(), {}
    for row in rows():
        used.update(row["jp"], row["en"])
        box = group(row) if row["kind"] != "data" else None
        limit = SPEAKER_CAP if box == "speaker" else (cap(box, 0) if box in NAMES else 0)
        if box in NAMES and cells(row["en"]) > limit:
            wanted.update(dict.fromkeys(fitted(row["en"], 6*limit) or ()))
    free = (bytes((a, b)) for a in (*range(0x99, 0xA0), *range(0xE0, 0xEA)) for b in (*range(0x40, 0x7F), *range(0x80, 0xFD)))
    free = [code for code in free if code.decode("cp932", "replace") not in used and 0x5C not in code]
    if len(wanted) > len(free):
        raise ValueError(f"{len(wanted)} narrow cells, room for {len(free)}")
    return dict(zip(sorted(wanted), free))


def encode(text, width):
    return b"".join(codes()[cell] for cell in fitted(text, width))


def patch(font):
    """Draw the cells into a copy of data/newfont.bin."""
    for cell, code in codes().items():
        at = index(code) * 18
        if at + 18 > len(font):
            raise ValueError(f"no glyph for {code.hex()}")
        font[at:at+18] = sum(column << 12*x for x, column in enumerate(cell)).to_bytes(18, "little")


def main(argv):
    from PIL import Image, ImageDraw
    from english import rows
    from entext import cap, cells, group
    names = {}
    for row in rows():
        box = group(row) if row["kind"] != "data" else None
        limit = SPEAKER_CAP if box == "speaker" else (cap(box, 0) if box in NAMES else 0)
        if box in NAMES and cells(row["en"]) > limit:
            names[box, row["en"]] = limit * 6
    image = Image.new("RGB", (640, 40*len(names) + 10), "#203050")
    pen = ImageDraw.Draw(image)
    for n, ((box, text), width) in enumerate(sorted(names.items())):
        y = 40*n + 14
        pen.text((4, y - 13), f"{box} {width}px  {text}", "#90a8d0")
        pen.rectangle((4, y, 4 + 3*width, y + 25), "#101828")
        for x, column in enumerate(sum(fitted(text, width) or (), ())):
            for dot in range(ROWS):
                if column >> dot & 1:
                    pen.rectangle((4 + 2*x, y + 2*dot, 5 + 2*x, y + 2*dot + 1), "white")
    out = Path(argv[argv.index("--out") + 1] if "--out" in argv else "work/gfx/narrow.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    image.save(out)
    print(out, len(names), "names,", len(codes()), "cells")


if __name__ == "__main__":
    main(sys.argv[1:])
