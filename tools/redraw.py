"""Redraw the Japanese lettering in the game's pictures from the recipes in gfx/*.tsv.

A recipe line is tab-separated:   picture  frames  rect  erase  style  text  [box]
  picture  <pack>/<file>; `A|B/<file>` edits the copies in both packs
  frames   `0`, `0,2`, `0-7` or `*`. Several frames share one drawing: sparkles that differ between them are kept.
  rect     x,y,w,h of the old lettering
  erase    how to remove it: rows (blend the pixels left and right of the rect), cols (above and below), flat (commonest
           colour just outside), #rrggbb, clear (transparent), tile:x,y,w,h (continue the pattern found there),
           ink:#rrggbb[+#rrggbb..][:grow[:tolerance]] (only pixels of these colours, filled from their neighbours), keep,
           blank:[pack/]file[:x1:x2] (the same rect of a sister picture, blending its columns x1..x2 where it has letters),
           cover:pack/file:x,y,scale (card art: what the recipes changed on that book cover, words included, smaller)
  style    a line of gfx/styles.tsv; empty with an empty text: only erase
  text     English, \\n for a line break
  box      x,y,w,h to letter in, when it isn't the rect

A text may colour some words: `Press the {#ff3131 A Button}.` Fonts in a style: a file in fonts/, `cart` (the game's own
6x12 dialogue font), `pixel4`, `pixel3` (10 high, letters 4 or 3 wide), `tiny` (capitals 5 high). The last four are pixel
letters, never smoothed: their size and x-scale mean nothing, and an outline is a whole pixel (`#101010:1`).

    python -X utf8 tools/redraw.py check                       every recipe applies and fits; every survey row is settled
    python -X utf8 tools/redraw.py sheet REGEX --out FILE [--zoom N] [--first]     original beside English
    python -X utf8 tools/redraw.py grid PACK/FILE --out FILE [--frame N] [--zoom N]     the original with pixel rulers
--group NAME limits check and sheet to gfx/NAME.tsv, gfx/styles_NAME.tsv and the survey rows of that group.
gfx/survey.tsv lists every picture with Japanese in it: `picture<TAB>kept<TAB>reason`, or `picture<TAB>redraw<TAB>group`.
"""
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
import math
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from gfx import load

ROOT = Path(__file__).resolve().parents[1]
GFX = ROOT / "gfx"
S = 8  # letters are drawn at 8x and scaled down
GROUP = None


def tsv(path):
    for n, line in enumerate(path.read_text("utf8").splitlines(), 1):
        if line.strip() and not line.startswith("#"):
            yield n, line.split("\t")


def styles():
    """name -> (font, size, fill, outline, align, least x-scale, leading, rotation)."""
    return styles_of(GROUP)


@lru_cache(None)
def styles_of(group):
    return {c[0]: (c[1], float(c[2]), c[3], c[4].strip("-"), c[5], float(c[6]), float(c[7]), int(c[8]))
            for path in sorted(GFX.glob("styles*.tsv")) if group in (None, path.stem.partition("_")[2] or group)
            for _, c in tsv(path)}


def look(style, group="here"):
    """The line of a style, with the size, fill, outline and align that may follow its name in a recipe."""
    name, *own = style.split()
    line = list(styles_of(GROUP if group == "here" else group)[name])
    if own:
        line[1] = float(own[0])
        line[6] = float(round(line[1]*0.92)) if line[0] not in PIXELS else line[6]
    for i, value in zip((2, 3, 4), own[1:]):
        line[i] = value.strip("-") if i == 3 else value
    return tuple(line)


def recipes():
    """(pack, file) -> [(where, frames, rect, erase, style, text, box)] in file order."""
    return recipes_of(GROUP)


@lru_cache(None)
def recipes_of(group):
    out = defaultdict(list)
    for path in sorted(GFX.glob("*.tsv")):
        if path.name.startswith("styles") or path.stem == "survey" or group not in (None, path.stem):
            continue
        for n, cols in tsv(path):
            where = f"{path.name}:{n}"
            if not 4 <= len(cols) <= 7:
                raise ValueError(f"{where}: {len(cols)} columns")
            picture, frames, rect, erase, style, text, box = (cols + [""]*3)[:7]
            packs, file = picture.split("/")
            rect = tuple(map(int, rect.split(",")))
            box = tuple(map(int, box.split(","))) if box else rect
            if text and style not in styles_of(group):
                raise ValueError(f"{where}: no style {style!r}")
            for pack in packs.split("|"):
                if erase.startswith("blank:") and "/" not in erase:
                    out[pack, file].append((where, frames, rect, f"blank:{pack}/{erase[6:]}", style, text.replace("\\n", "\n"), box))
                    continue
                out[pack, file].append((where, frames, rect, erase, style, text.replace("\\n", "\n"), box))
    return dict(out)


def rgb(text):
    return tuple(int(text[i:i+2], 16) for i in (1, 3, 5))


def lettering(style, text, w, h):
    """An RGBA layer w x h with the text, and the x-scale it needed. style: a name or a line of styles()."""
    name, size, fill, outline, align, least, leading, turn = styles()[style] if isinstance(style, str) else style
    if turn % 90:  # a slant: drawn at 4x, turned about the middle of the box; as long as the box is wide along the slope
        if outline:
            raise ValueError(f"style {style}: a slant of {turn} degrees can't have outlines")
        long = round(w / abs(math.cos(math.radians(turn))))
        layer, scale = lettering_flat(name, size*4, fill, outline, align, leading*4, text, long*4, h*4)
        layer = layer.rotate(turn, Image.BICUBIC, expand=True)
        x, y = (layer.width - w*4) // 2, (layer.height - h*4) // 2
        return layer.crop((x, y, x + w*4, y + h*4)).resize((w, h), Image.BOX), scale
    if turn:
        layer, scale = lettering_flat(name, size, fill, outline, align, leading, text, h, w)
        return layer.transpose(Image.ROTATE_270 if turn == 90 else Image.ROTATE_90), scale
    return lettering_flat(name, size, fill, outline, align, leading, text, w, h)


class Drawn:
    """A TrueType font: strips of one line at screen height, `scale` narrower."""
    def __init__(self, name, size):
        self.font = ImageFont.truetype(str(ROOT / "fonts" / name), round(size*S))
        self.cap = -self.font.getbbox("H", anchor="ls")[1] / S

    def length(self, line):
        return self.font.getlength(line) / S

    def strip(self, line, scale, margin, stroke, h, base):
        """(L image, x of the text inside it)."""
        length = self.length(line)
        wide = Image.new("L", (max(1, round((length + 2*margin + 2)*S)), h*S))
        ImageDraw.Draw(wide).text((round((margin + 1)*S), base*S), line, font=self.font, fill=255, anchor="ls",
                                  stroke_width=round(stroke*S))
        # The outline is condensed with the letters.
        shown = max(1, round(length*scale + 2*margin + 2))
        return wide.resize((shown, h), Image.BOX, box=(0, 0, wide.width, wide.height))


class Cart:
    """The game's own 6x12 dialogue letters, read from the player's cart; no outline, never condensed."""
    cap = 9

    def __init__(self):
        import narrow
        self.data = narrow.original()

    def length(self, line):
        return 6*len(line) - 1

    def strip(self, line, scale, margin, stroke, h, base):
        out = np.zeros((h + 12, 6*len(line) + 1 + 2*round(margin)), np.uint8)
        for i, ch in enumerate(line):
            if not 32 < ord(ch) < 127:
                if ch == " ":
                    continue
                raise ValueError(f"no letter {ch!r} in the game font")
            at = (ord(ch) + 0x213) * 18
            bits = int.from_bytes(self.data[at:at+18], "little")
            for x in range(6):
                for y in range(12):
                    if bits >> (12*x + y) & 1 and 0 <= base - 10 + y < h:
                        out[base-10+y, 1+round(margin)+6*i+x] = 255
        return Image.fromarray(out[:h])


class Pixels:
    """Hand-set pixel letters, never smoothed or condensed: `tiny` capitals 5 high, `pixel4` and `pixel3` 10 high with
    letters 4 or 3 wide. An outline of 1 is a whole pixel."""
    def __init__(self, name):
        import narrow
        import tinyfont
        self.cap = 5 if name == "tiny" else 10
        self.draw = tinyfont.draw if name == "tiny" else lambda line: narrow.draw(line, int(name[-1]))

    def length(self, line):
        return len(self.draw(line))

    def strip(self, line, scale, margin, stroke, h, base):
        columns, edge = self.draw(line), 1 + round(margin)
        out = np.zeros((h + 4, len(columns) + 2*edge), bool)
        for x, bits in enumerate(columns):
            for y in range(12):
                if bits >> y & 1 and 0 <= base - self.cap + y < h:
                    out[base - self.cap + y, edge + x] = True
        for _ in range(round(stroke)):
            out = out | sum(np.roll(np.roll(out, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1)) > 0
        return Image.fromarray(out[:h].astype(np.uint8)*255)


PIXELS = ("tiny", "pixel3", "pixel4")


@lru_cache(None)
def typeface(name, size):
    return Cart() if name == "cart" else Pixels(name) if name in PIXELS else Drawn(name, size)


MARK = re.compile(r"\{(#[0-9a-fA-F]{6}) ([^}]*)\}")  # {#ff3030 words in another colour}


def lettering_flat(name, size, fill, outline, align, leading, text, w, h):
    font = typeface(name, size)
    shadows = [(rgb(p.split("@")[0]), tuple(map(int, p.split("@")[1].split("/")))) for p in outline.split(",") if "@" in p]
    rings = [(rgb(p.split(":")[0]), float(p.split(":")[1])) for p in outline.split(",") if ":" in p]
    margin = max([r[1] for r in rings], default=0)
    cap, marked = font.cap, text.split("\n")
    lines = [MARK.sub(r"\2", line) for line in marked]
    room = w - 2*margin
    widest = max(font.length(line) for line in lines)
    scale = min(1, room / widest) if widest else 1
    top = margin if "t" in align else (h - cap - leading*(len(lines) - 1)) / 2
    if top + cap + leading*(len(lines) - 1) > h:
        raise ValueError(f"{len(lines)} lines don't fit {h} pixels")
    side, masks, starts = align.strip("t"), [], []
    for width in [r[1] for r in sorted(rings, key=lambda r: -r[1])] + [0]:
        mask = Image.new("L", (w, h))
        for i, line in enumerate(lines):
            strip = font.strip(line, scale, margin, width, h, round(top + cap + leading*i))
            x = {"l": -1, "c": round((w - strip.width) / 2), "r": w - strip.width + 1}[side]
            starts.append(x + 1 + margin)
            part = Image.new("L", (w, h))
            part.paste(strip, (x, 0))
            mask = Image.fromarray(np.maximum(np.asarray(mask), np.asarray(part)))
        masks.append(np.asarray(mask).astype(float) / 255)
    out, alpha = np.zeros((h, w, 3)), np.zeros((h, w))
    colours = [np.broadcast_to(np.array(c, float), (h, w, 3)) for c, _ in sorted(rings, key=lambda r: -r[1])]
    stops = [np.array(rgb(c), float) for c in re.findall(r"#[0-9a-fA-F]{6}", fill)]
    shade = np.empty((h, w, 3))
    for y in range(h):
        line = min(max(0, int((y - top + leading/2 - cap/2) // leading)) if leading else 0, len(lines) - 1)
        t = min(1, max(0, (y - top - leading*line) / max(1, cap - 1)))
        shade[y] = stops[0]*(1 - t) + stops[-1]*t
    for i, line in enumerate(marked):
        y = round(top + cap + leading*i)
        for m in MARK.finditer(line):
            before = MARK.sub(r"\2", line[:m.start()])
            a, b = (starts[i] + font.length(t)*scale for t in (before, before + m[2]))
            shade[max(0, round(y - cap - 2)):y + 4, max(0, int(a)):int(b) + 1] = rgb(m[1])
    for colour, (dx, dy) in shadows:  # the widest shape so far, moved
        moved = np.zeros((h, w))
        moved[max(dy, 0):h+min(dy, 0), max(dx, 0):w+min(dx, 0)] = masks[0][max(-dy, 0):h-max(dy, 0), max(-dx, 0):w-max(dx, 0)]
        masks.insert(len(shadows) - 1, moved)
        colours.insert(len(shadows) - 1, np.broadcast_to(np.array(colour, float), (h, w, 3)))
    for mask, colour in zip(masks, colours + [shade]):
        mask = np.clip(mask*1.25 - 0.08, 0, 1)  # crisper than plain averaging at these sizes
        total = mask + alpha*(1 - mask)
        out = np.where(total[..., None] > 0, (colour*mask[..., None] + out*(alpha*(1 - mask))[..., None])
                       / np.maximum(total, 1e-6)[..., None], 0)
        alpha = total
    return Image.fromarray(np.dstack([out, alpha*255]).round().astype(np.uint8), "RGBA"), scale


@lru_cache(None)
def original(name):
    """First frame of `pack/file` in the Japanese cart."""
    from gfxsheet import pictures
    pack, file = name.split("/")
    for _, _, picture in pictures(f"^{re.escape(pack)}/{re.escape(file)}$"):
        return picture.rgba(0).astype(float)
    raise ValueError(f"no picture {name}")


def erase(image, rect, how):
    """Remove the lettering inside rect from an h x w x 4 float array."""
    x, y, w, h = rect
    H, W = image.shape[:2]
    if x < 0 or y < 0 or x + w > W or y + h > H:
        raise ValueError(f"rect {rect} leaves the {W}x{H} picture")
    part = image[y:y+h, x:x+w]
    if how == "keep":
        return
    if how == "clear":
        part[:] = 0
    elif how == "rows":
        a, b = image[y:y+h, max(x-1, 0)], image[y:y+h, min(x+w, W-1)]
        t = np.linspace(0, 1, w)[None, :, None]
        part[:] = a[:, None]*(1 - t) + b[:, None]*t
    elif how == "cols":
        a, b = image[max(y-1, 0), x:x+w], image[min(y+h, H-1), x:x+w]
        t = np.linspace(0, 1, h)[:, None, None]
        part[:] = a[None]*(1 - t) + b[None]*t
    elif how == "flat":
        ring = image[max(y-1, 0):y+h+1, max(x-1, 0):x+w+1].copy()
        ring[y-max(y-1, 0):y-max(y-1, 0)+h, x-max(x-1, 0):x-max(x-1, 0)+w] = -1
        seen, n = np.unique(ring[ring[..., 0] >= 0], axis=0, return_counts=True)
        part[:] = seen[n.argmax()]
    elif how.startswith("#"):
        part[:] = (*rgb(how), 255)
    elif how.startswith("tile:"):
        tx, ty, tw, th = map(int, how[5:].split(","))
        source = image[ty:ty+th, tx:tx+tw].copy()
        rows, cols = (np.arange(y, y+h) - ty) % th, (np.arange(x, x+w) - tx) % tw
        part[:] = source[rows[:, None], cols[None]]
    elif how.startswith("blank:"):
        file, *columns = how[6:].split(":")
        sister = original(file).copy()
        if sister.shape != image.shape:
            raise ValueError(f"{file} has another size")
        if columns:
            a, b = map(int, columns)
            t = np.linspace(0, 1, b - a + 1)[None, :, None]
            sister[:, a:b+1] = sister[:, a-1:a]*(1 - t) + sister[:, b+1:b+2]*t
        part[:] = sister[y:y+h, x:x+w]
    elif how.startswith("cover:"):
        cover(image, rect, how)
    elif how.startswith("ink:"):
        inks, grow, near = (how[4:].split(":") + ["1", "40"][len(how.split(":")) - 2:])[:3]
        mask = np.zeros((h, w), bool)
        for ink in inks.split("+"):
            mask |= np.abs(part[..., :3] - np.array(rgb(ink), float)).max(-1) <= int(near)
        for _ in range(int(grow)):
            mask |= sum(np.roll(mask, s, a) for s in (1, -1) for a in (0, 1)) > 0
        fill_in(image, mask, rect)
    else:
        raise ValueError(f"unknown erase {how!r}")


def cover(image, rect, how):
    """Card art: a smaller copy of a book cover. Take over what the recipes changed on `cover:pack/file:x,y,scale`, where
    x,y is the cover's corner on the card, and letter its words again at the card's size (pixel letters are left out)."""
    name, place = how[6:].rsplit(":", 1)
    ox, oy, scale = map(float, place.split(","))
    old = original(name)
    bare, ops = old.copy(), recipes_of(None)[tuple(name.split("/"))]
    for _, _, area, erasing, *_ in ops:
        erase(bare, area, erasing)
    x, y, w, h = rect
    pad = 8
    at = tuple(v / scale + pad for v in (x - ox, y - oy, x + w - ox, y + h - oy))
    small = lambda a: np.asarray(Image.fromarray(np.pad(a.astype(np.float32), pad, "edge")).resize((w, h), Image.BOX, box=at))
    changed = np.clip(small((np.abs(bare - old).max(-1) > 0)*1.0)*2, 0, 1)[..., None]
    part = image[y:y+h, x:x+w]
    part[..., :3] = part[..., :3]*(1 - changed) + np.dstack([small(bare[..., i]) for i in range(3)])*changed
    layers = Image.new("RGBA", (image.shape[1], image.shape[0]))
    for _, _, _, _, style, text, box in ops:
        if not text:
            continue
        font, size, fill, outline, align, least, leading, turn = styles_of(None)[style]
        if font in PIXELS or font == "cart" or size*scale < 6:
            continue
        rings = re.sub(r":([\d.]+)", lambda m: f":{float(m[1])*scale:.2f}", outline)
        rings = re.sub(r"@(-?\d+)/(-?\d+)", lambda m: "@" + "/".join(str(round(int(v)*scale)) for v in m.groups()), rings)
        a, b, c, d = (round(v) for v in (box[0]*scale + ox, box[1]*scale + oy, box[2]*scale, box[3]*scale))
        layer, _ = lettering((font, size*scale, fill, rings, align, least, leading*scale, turn), text, c, d)
        layers.alpha_composite(layer, (max(a, 0), max(b, 0)), (max(-a, 0), max(-b, 0)))
    layer = np.asarray(layers).astype(float)[y:y+h, x:x+w]
    part[..., :3] += (layer[..., :3] - part[..., :3])*layer[..., 3:]/255


def fill_in(image, mask, rect):
    """Fill masked pixels from their nearest unmasked neighbours, working inwards."""
    x, y, w, h = rect
    todo = np.zeros(image.shape[:2], bool)
    todo[y:y+h, x:x+w] = mask
    while todo.any():
        total, count = np.zeros(image.shape), np.zeros(image.shape[:2])
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            good = np.roll(~todo, (dy, dx), (0, 1))
            weight = good * (2 if 0 in (dy, dx) else 1)
            total += np.roll(image, (dy, dx), (0, 1)) * weight[..., None]
            count += weight
        ready = todo & (count > 0)
        if not ready.any():
            break
        image[ready] = total[ready] / count[ready][:, None]
        todo &= ~ready


def spread(frames, count):
    if frames == "*":
        return list(range(count))
    out = []
    for part in frames.split(","):
        a, _, b = part.partition("-")
        out += range(int(a), int(b or a) + 1)
    return out


def apply(picture, ops, log=None):
    """Edit a gfx.Picture in place. log collects (where, x-scale) of each text."""
    groups = defaultdict(list)
    for op in ops:
        groups[op[1]].append(op)
    for frames, todo in groups.items():
        ids = spread(frames, len(picture.frames))
        old = [picture.rgba(i) for i in ids]
        stack = np.stack(old).astype(int)
        # The still picture: at each pixel, the frame closest to the median (sparkles cover it in few frames).
        middle = np.median(stack, 0)
        still = np.take_along_axis(stack, np.abs(stack - middle).sum(-1).argmin(0)[None, ..., None], 0)[0]
        image = still.astype(float)
        for where, _, rect, how, style, text, box in todo:
            try:
                erase(image, rect, how)
                if text:
                    x, y, w, h = box
                    layer, scale = lettering(style, text, w, h)
                    layer = np.asarray(layer).astype(float)
                    a = layer[..., 3:] / 255
                    under = image[y:y+h, x:x+w]
                    if under.shape != layer.shape:
                        raise ValueError(f"box {box} leaves the picture")
                    ua = under[..., 3:] / 255
                    total = a + ua*(1 - a)
                    under[..., :3] = (layer[..., :3]*a + under[..., :3]*ua*(1 - a)) / np.maximum(total, 1e-6)
                    under[..., 3:] = total*255
                    if log is not None:
                        log.append((where, style, scale, text))
            except (ValueError, KeyError) as error:
                raise ValueError(f"{where}: {error}") from None
        new = image.round().clip(0, 255).astype(np.uint8)
        touched = np.zeros(new.shape[:2], bool)
        for _, _, rect, _, _, text, box in todo:
            for x, y, w, h in (rect, box) if text else (rect,):
                touched[y:y+h, x:x+w] = True
        for i, frame in zip(ids, old):
            # What this frame adds to the still picture. Averaged over 3x3, dithering cancels out and a sparkle doesn't.
            extra = frame.astype(int) - still
            near = sum(np.roll(extra.mean(-1), (dy, dx), (0, 1)) for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9
            lit = np.where((near > 5)[..., None], new + np.maximum(extra, 0), new).clip(0, 255).astype(np.uint8)
            picture.set_rgba(i, np.where(touched[..., None], lit, frame))


def redraw(file, data, ops):
    picture = load(file, data)
    apply(picture, ops)
    return picture.save()


def originals(regex="."):
    from gfxsheet import pictures
    wanted = recipes()
    packs = "|".join(sorted({re.escape(p) for p, f in wanted if re.search(regex, f"{p}/{f}")}))
    if packs:
        for pack, file, picture in pictures(f"^({packs})/."):
            if (pack, file) in wanted and re.search(regex, f"{pack}/{file}"):
                yield pack, file, picture, wanted[pack, file]


def try_pack(job):
    """(problems, pictures done, labels) of one pack's recipes; its own process."""
    global GROUP
    GROUP, pack = job
    bad, done, log = [], set(), []
    for pack, file, picture, ops in originals(f"^{re.escape(pack)}/"):
        try:
            apply(picture, ops, log)
            picture.save()
        except ValueError as error:
            bad.append(str(error))
        done.add((pack, file))
        if getattr(picture, "new_size", 0) > 2*max(getattr(picture, "old_size", 0), 2048):
            bad.append(f"{pack}/{file}: texture grew from {picture.old_size} to {picture.new_size} bytes")
    return bad, done, log


def check():
    from collections import Counter
    from concurrent.futures import ProcessPoolExecutor
    bad, done, log = [], set(), []
    with ProcessPoolExecutor(4) as pool:
        for a, b, c in pool.map(try_pack, [(GROUP, pack) for pack, _ in Counter(p for p, _ in recipes()).most_common()]):
            bad, done, log = bad + a, done | b, log + c
    for where, style, scale, text in log:
        if scale < styles()[style][5]:
            bad.append(f"{where}: {text!r} is squeezed to {scale:.2f}, {style} allows {styles()[style][5]}")
    bad += [f"{p}/{f}: no such picture" for p, f in recipes() if (p, f) not in done]
    rows = kept = 0
    for n, cols in tsv(GFX / "survey.tsv"):
        packs, file = cols[0].split("/")
        for pack in packs.split("|"):
            if GROUP and cols[2] != GROUP:
                continue
            rows += 1
            if cols[1] == "kept" and len(cols) > 2 and cols[2].strip():
                kept += 1
            elif (pack, file) not in recipes():
                bad.append(f"survey.tsv:{n}: {pack}/{file} still Japanese")
    print(*bad, sep="\n")
    print(f"{len(done)} pictures redrawn, {len(log)} labels; survey: {rows} pictures, {kept} kept; {len(bad)} problems")
    return 1 if bad else 0


def compare(regex, out, zoom, first):
    from gfxsheet import sheet
    items = []
    for pack, file, picture, ops in originals(regex):
        frames = range(1) if first else sorted({i for op in ops for i in spread(op[1], len(picture.frames))})
        old = {i: picture.rgba(i) for i in frames}
        apply(picture, ops)
        for i in frames:
            both = np.hstack([old[i], np.zeros((old[i].shape[0], 4, 4), np.uint8), picture.rgba(i)])
            items.append((f"{file}.{i}", Image.fromarray(both, "RGBA")))
    done = sheet(items, 1560, zoom)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    done.save(out)
    print(out, done.size, len(items), "frames")


def grid(name, frame, zoom, out):
    """The original picture enlarged, on magenta where transparent, with a line every 8 pixels and numbers every 16."""
    from gfxsheet import pictures
    pack, file = name.split("/")
    a = next(pictures(f"^{re.escape(pack)}/{re.escape(file)}$"))[2].rgba(frame)
    h, w = a.shape[:2]
    left, top = 26, 14
    image = Image.new("RGB", (left + w*zoom, top + h*zoom), "white")
    big = Image.fromarray(a, "RGBA").resize((w*zoom, h*zoom), Image.NEAREST)
    image.paste((255, 0, 255), (left, top, image.width, image.height))
    image.paste(big, (left, top), big)
    draw = ImageDraw.Draw(image, "RGBA")
    for x in range(0, w, 8):
        draw.line((left + x*zoom, top, left + x*zoom, image.height), (0, 255, 255, 70 if x % 16 else 150))
        if x % 16 == 0:
            draw.text((left + x*zoom + 1, 1), str(x), "black")
    for y in range(0, h, 8):
        draw.line((left, top + y*zoom, image.width, top + y*zoom), (0, 255, 255, 70 if y % 16 else 150))
        if y % 16 == 0:
            draw.text((1, top + y*zoom), str(y), "black")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    image.save(out)
    print(out, image.size, f"picture {w}x{h}")


def main(argv):
    global GROUP
    if "--group" in argv:
        GROUP = argv[argv.index("--group") + 1]
    if argv[:1] == ["grid"]:
        opt = lambda flag, default: argv[argv.index(flag) + 1] if flag in argv else default
        grid(argv[1], int(opt("--frame", 0)), int(opt("--zoom", 4)), opt("--out", "work/gfx/grid.png"))
        return 0
    if argv[:1] == ["check"]:
        return check()
    if argv[:1] == ["sheet"]:
        opt = lambda flag, default: argv[argv.index(flag) + 1] if flag in argv else default
        return compare(argv[1], opt("--out", "work/gfx/compare.png"), int(opt("--zoom", 2)), "--first" in argv)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
