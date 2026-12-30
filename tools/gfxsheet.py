"""Export game pictures as PNGs, or as one labelled contact sheet.

    python -X utf8 tools/gfxsheet.py REGEX --out DIR [--rom ROM]          one PNG per frame, DIR/<pack>/<name>.f<n>.png
    python -X utf8 tools/gfxsheet.py REGEX --sheet FILE [--first] [--zoom N] [--width PX] [--rom ROM]
REGEX matches `<pack>/<file>` (Main_Menu/mn10_01on.iba). --first shows only each picture's first frame.
"""
import argparse
from functools import lru_cache
import mmap
from pathlib import Path
import re
from struct import unpack_from

import ndspy.fnt
from PIL import Image, ImageDraw

from build import SOURCE
from gfx import load
from pack import unpack_archive


@lru_cache(None)
def cart_files(rom):
    """(path of every file id, a function id -> bytes) without reading the 256 MB cart into memory."""
    with open(rom, "rb") as f:
        view = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    fnt, fnt_size, fat, fat_size = unpack_from("<4I", view, 0x40)
    tree = ndspy.fnt.load(view[fnt:fnt + fnt_size])

    def read(i):
        start, end = unpack_from("<2I", view, fat + 8*i)
        return view[start:end]
    # some of Special's files have no name
    return [tree.filenameOf(i) or "" for i in range(fat_size // 8)], read


def pictures(regex, rom=SOURCE):
    """(pack, file, Picture) of every match, in cart order."""
    names, files = cart_files(rom)
    rx = re.compile(regex)
    # "Main_Menu/..." only needs the packs whose name ends in the part before the slash.
    packs = rx
    if re.fullmatch(r"\^?[\w.|()*]+/.*", regex):
        try:
            packs = re.compile(f"({regex.split('/')[0].lstrip('^')})$")
        except re.error:  # the first slash is inside a group
            pass
    for i, path in enumerate(names):
        name = path.removeprefix("data/")
        if path.endswith(".pack"):
            pack = name[:-5]
            if packs is not rx and not packs.search(pack):
                continue
            for file, data in unpack_archive(files(i)):
                if file.endswith((".iba", ".bpg", ".ebp")) and rx.search(f"{pack}/{file}"):
                    yield pack, file, load(file, data)
        elif name.endswith(".ebp") and rx.search(f"data/{name}"):
            yield "data", name, load(name, files(i))


def sheet(items, width, zoom):
    pad, x, y, row, places = 14, 0, 0, 0, []
    for label, image in items:
        w, h = max(image.width*zoom, 6*len(label)) + 6, image.height*zoom + pad
        if x and x + w > width:
            x, y, row = 0, y + row, 0
        places.append((x, y))
        x, row = x + w, max(row, h + 2)
    out = Image.new("RGB", (width, y + row), (70, 90, 140))
    draw = ImageDraw.Draw(out)
    for (label, image), (x, y) in zip(items, places):
        draw.text((x, y), label, fill="yellow")
        big = image.resize((image.width*zoom, image.height*zoom), Image.NEAREST)
        out.paste(big, (x, y + pad - 2), big)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("regex")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--sheet", type=Path)
    ap.add_argument("--rom", default=SOURCE)
    ap.add_argument("--first", action="store_true")
    ap.add_argument("--zoom", type=int, default=1)
    ap.add_argument("--width", type=int, default=1560)
    args = ap.parse_args()
    items = []
    for pack, file, picture in pictures(args.regex, args.rom):
        for i in range(1 if args.first else len(picture.frames)):
            image = Image.fromarray(picture.rgba(i), "RGBA")
            items.append((f"{pack}/{file}.f{i}", image))
            if args.out:
                path = (args.out / pack / f"{file}.f{i}.png").resolve()
                if not path.is_relative_to(args.out.resolve()):  # names come from the ROM given with --rom
                    raise ValueError(f"picture name leaves the output folder: {pack}/{file}")
                path.parent.mkdir(parents=True, exist_ok=True)
                image.save(path)
    if args.sheet:
        args.sheet.parent.mkdir(parents=True, exist_ok=True)
        done = sheet([(label.split("/")[1], im) for label, im in items], args.width, args.zoom)
        done.save(args.sheet)
        print(args.sheet, done.size)
    print(len(items), "frames")


if __name__ == "__main__":
    main()
