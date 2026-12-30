"""The opening (data/opening.mods) with its few Japanese words in English, from gfx/video/opening.tsv.

    python -X utf8 tools/opening.py sheet --out FILE [--frames 508,560,..] [--draft]     Japanese above English
    python -X utf8 tools/opening.py build --out FILE.mods

Only the stretches between two stand-alone pictures that hold a word are encoded again; all other pictures and the whole
sound stay as they are on the player's cart. Finished videos are kept in work/cache/warp like the word tunnels.
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import os
import sys

import numpy as np
from PIL import Image

from redraw import apply, lettering_flat, recipes_of
from warp import CACHE, H, ROOT, W, decode, digest, to_rgb

TABLE = ROOT / "gfx/video/opening.tsv"
FONT = "FiraSansCondensed-Bold.ttf"
SIZE = W*H*3//2
Q = 26  # the finest quantizer; the original's pictures use 27 and 28
ROOM = 1.35  # how much longer than the original a stretch may get: the busiest then needs what the film's busiest part needs


def table():
    for line in TABLE.read_text("utf8").splitlines():
        if line and not line.startswith("#"):
            kind, start, end, left, right, text = line.split("\t")
            yield kind, int(start), int(end), left, right, text.replace("\\n", "\n")


def cover(name, size, text, w, h, ring=0.0, turn=0, leading=11):
    """Coverage 0..1 of the letters, and of the letters with a ring around them, centred in w x h."""
    outline = f"#000000:{ring}" if ring else ""
    if turn:
        layer = lettering_flat(name, size*4, "#ffffff", "", "c", leading*4, text, w*4, h*4)[0]
        layer = layer.rotate(turn, Image.BICUBIC)
        return np.asarray(layer.resize((w, h), Image.BOX), float)[..., 3]/255, None
    layer = np.asarray(lettering_flat(name, size, "#ffffff", outline, "c", leading, text, w, h)[0], float)/255
    return layer[..., 3]*layer[..., 0], layer[..., 3]


def full(raw):
    """One picture's bytes -> 3 x H x W"""
    raw = raw.astype(np.float32)
    small = raw[W*H:].reshape(2, H//2, W//2).repeat(2, 1).repeat(2, 2)
    return np.concatenate([raw[:W*H].reshape(1, H, W), small])


def halves(planes):
    planes = planes.clip(0, 255)
    return (planes[0].round(), *(p.reshape(H//2, 2, W//2, 2).mean((1, 3)).round() for p in planes[1:]))


def windows(a, r):
    """a's neighbours within r pixels, along a new first axis"""
    p = np.pad(a, r, "edge")
    return np.stack([p[y:y+a.shape[0], x:x+a.shape[1]] for y in range(2*r + 1) for x in range(2*r + 1)])


def closing(a, r):
    """a without its dark details thinner than 2r + 1 pixels"""
    return windows(windows(a, r).max(0), r).min(0)


def mix(part, colour, amount):
    for plane, c in zip(part, colour):
        plane += (c - plane)*amount


def plate(planes, t, start, end, left, right, text):
    """White letters on the dark plate. The plate is drawn anew between the pixels left and right of the old name; the
    new letters are as bright as the old ones were, so they fade in with the plate."""
    a, b, y0, y1 = int(left) - 4, int(right) + 4, 4, 19
    part = planes[:, y0:y1, a:b]
    core = part[0, 2:-2, 4:-4]
    bright = np.percentile(core, 98)
    before, after = (planes[:, y0:y1, x:x+4].mean(2) for x in (a - 4, b))
    ramp = np.linspace(0, 1, b - a)
    part[:] = before[..., None]*(1 - ramp) + after[..., None]*ramp
    wide = 6*len(text) + 6
    x = 129 - wide//2
    letters, _ = cover("cart", 12, text, wide, y1 - y0)
    under = planes[:, y0:y1, x:x+wide]
    mix(under, (bright, 128, 128), letters)


def between(pair, share):
    a, _, b = pair.partition("/")
    return float(a) + (float(b or a) - float(a))*share


def logo(planes, t, start, end, left, right, text):
    """Letters in the blue the old ones have in this picture, so they fade with the title. The ground is drawn anew
    between the pixels left and right of the old line. Before picture 1000 the title still shrinks a little."""
    share = (t - start)/(end - start)
    a, b = round(between(left, share)) - 2, round(between(right, share)) + 3
    y0, y1 = (67, 82 + round(share)) if t < 1000 else (65, 81)
    part = planes[:, y0:y1, a:b]
    before, after = (planes[:, y0:y1, x:x+3].mean(2) for x in (a - 3, b))
    ramp = np.linspace(0, 1, b - a)
    ground = before[..., None]*(1 - ramp) + after[..., None]*ramp
    apart = np.abs(part - ground).sum(0)
    colour = np.median(part[:, apart >= np.percentile(apart, 85)], 1)
    part[:] = ground
    wide = b - a + 16
    x = round((a + b)/2 - wide/2)
    letters, _ = cover(FONT, 13, text, wide, y1 - y0)
    mix(planes[:, y0:y1, x:x+wide], colour, letters)


def reading(planes, t, start, end, left, right, text):
    """The tiny katakana hang on the line under SPECIAL: every row goes on as it is left of them."""
    share = (t - start)/(end - start)
    a, b = round(between(left, share)), round(between(right, share))
    y0 = round(128.5 - 2*share) if t < 1000 else 127
    y1 = y0 + 8
    before, after = (planes[:, y0:y1, x:x+2].mean(2) for x in (a - 2, b))
    ramp = np.linspace(0, 1, b - a)
    planes[:, y0:y1, a:b] = before[..., None]*(1 - ramp) + after[..., None]*ramp


# --- the paper of the science club: it slides to the left while it fades in

ANGLE = 22.5
STAR = (175, 14, 40, 26)  # x, y, w, h around the star at picture STILL
STILL, SEEN, SOLID = 2325, 2298, 2310  # the star is where STAR says; it can be found; the paper has faded in


def dents(luma):
    return closing(luma, 3) - luma


def slide(raw, start, end):
    """x offset of the paper in every picture, against picture STILL: the star is found again, then a smooth curve."""
    x, y, w, h = STAR
    star = dents(full(raw[STILL])[0])[y:y+h, x-10:x+w-10]
    seen = []
    for t in range(SEEN, end + 1):
        now = dents(full(raw[t])[0])
        score = [np.corrcoef(star.ravel(), now[y:y+h, x-10+d:x-10+d+w].ravel())[0, 1] for d in range(-14, 26)]
        seen.append((t, int(np.argmax(score)) - 14))
    curve = np.polyfit(*zip(*seen), 2)
    return {t: float(np.polyval(curve, t)) for t in range(start, end + 1)}


def form(planes, t, offsets, letters, strength):
    """The old heading is a band of thin dark strokes along a slope; they are filled from the lighter pixels around."""
    ys, xs = np.mgrid[0:H, 0:W].astype(float)
    slope = np.tan(np.radians(ANGLE))
    middle = 47 - (xs - 206 - offsets[t])*slope
    band = (np.abs(ys - middle) < 12) & (xs > 145 + offsets[t])
    y0, y1, x0 = 0, 96, 130
    area = band[y0:y1, x0:]
    part = planes[:, y0:y1, x0:]
    smooth = closing(part[0], 2)
    ink = windows((smooth - part[0] > 9) & area, 1).any(0) & area
    part[0] = np.where(ink, smooth, part[0])
    for plane in part[1:]:
        near = windows(np.where(ink, np.nan, plane), 3)
        lost = np.isnan(near).all(0)
        plane[:] = np.where(ink & ~lost, np.nanmean(np.where(lost, 0, near), 0), plane)
    x = round(offsets[t])
    moved = np.zeros((H, W))
    a, b = max(0, 146 + x), min(W, 146 + x + letters.shape[1])
    moved[:letters.shape[0], a:b] = letters[:, a - 146 - x:b - 146 - x]
    mix(planes, (62, 112, 142), moved*0.85*strength)


def icons(names):
    """[(old, new)] 9x9 masks 0..1 of the attribute icons in the battle display, as redrawn in the game."""
    from gfxsheet import pictures
    out = []
    for name in names:
        picture = next(p for _, _, p in pictures(f"^btl_uni_ini/{name}.iba$"))
        pair = [picture.rgba(0)]
        apply(picture, recipes_of(None)["btl_uni_ini", name + ".iba"])
        pair.append(picture.rgba(0))
        out.append([(a[:9, :9, :3].mean(-1) > 100).astype(float) for a in pair])
    return out


def badge(planes, marks):
    """Attribute icons beside the fighters' faces: the letter takes over the two colours the old sign has just now, so it
    fades with the display. A sign that is hidden or absent doesn't match and nothing is drawn."""
    changed = False
    for x in (20, 84, 148, 212):
        part = planes[:, 181:190, x:x+9]
        if part[0].std() < 2:
            continue
        fits = [np.corrcoef(old.ravel(), part[0].ravel())[0, 1] for old, _ in marks]
        if max(fits) < 0.7:
            continue
        old, new = marks[int(np.argmax(fits))]
        for plane in part:
            low, high = np.median(plane[old == 0]), np.median(plane[old == 1])
            plane[:] = low + (high - low)*new
        changed = True
    return changed


def english(raw):
    """{number: planes} of every picture that changes. raw: all pictures of the original."""
    out = {}
    for kind, start, end, left, right, text in table():
        if kind == "badge":
            marks = icons(text.split())
            for t in range(start, end + 1):
                planes = out.get(t, full(raw[t]))
                if badge(planes, marks):
                    out[t] = planes
            continue
        if kind == "form":
            offsets = slide(raw, start, end)
            letters, _ = cover(FONT, 12, text, 120, 96, turn=ANGLE)
            depth = {t: np.percentile(dents(full(raw[t])[0])[16:36, round(178 + offsets[t]):round(200 + offsets[t])], 85)
                     for t in range(start, end + 1)}
            most = np.median([depth[t] for t in range(SOLID, end + 1)])
        for t in range(start, end + 1):
            planes = out.setdefault(t, full(raw[t]))
            if kind == "form":
                form(planes, t, offsets, letters, min(1, max(0, (t - start + 1)/12)) if t < SEEN + 3 else min(1, depth[t]/most))
            else:
                {"plate": plate, "logo": logo, "reading": reading}[kind](planes, t, start, end, left, right, text)
    return {t: halves(p) for t, p in out.items()}


def stretch(job):
    """Encode the pictures from one stand-alone picture to the next in about the bytes they had."""
    import mobiclip
    frames, limits, budget, first = job
    q = Q
    while True:
        pictures = [p for p, _ in mobiclip.encode(frames, {0}, limits, q)[0]]
        size = sum(map(len, pictures))
        if size <= budget*ROOM + 2000 or q >= 40:
            return first, q, pictures, f"{size} bytes, was {budget}"
        q += max(1, int(5*np.log2(size/budget/ROOM)))


def rebuild(data):
    import mobiclip
    video = mobiclip.Mods(data)
    raw = decode(data)
    new, old = english(raw), video.split()
    alone = [n for n, p in enumerate(old) if p[3]] + [len(old)]
    largest = max(len(packet) for packet, _ in video.packets)  # the game's buffer may be no bigger
    plain = lambda t: (raw[t, :W*H].reshape(H, W), *raw[t, W*H:].reshape(2, H//2, W//2))
    jobs = [([new.get(t) or plain(t) for t in range(a, b)], [largest - len(p[1]) for p in old[a:b]],
             sum(len(p[0]) for p in old[a:b]), a) for a, b in zip(alone, alone[1:]) if any(a <= t < b for t in new)]
    # Compile here first: workers that all write numba's cache at once leave broken code in it.
    mobiclip.encode([jobs[0][0][0]]*2, {0}, [W*H]*2, 40)
    with ProcessPoolExecutor(4) as pool:
        for a, q, pictures, line in pool.map(stretch, jobs):
            print(f"pictures {a}-{a + len(pictures) - 1}: quantizer {q}, was {old[a][2]}; {line}", flush=True)
            for t, picture in enumerate(pictures, a):
                video.packets[t] = picture + old[t][1], video.packets[t][1]
    made = video.save()
    print(f"opening.mods: {len(made)} bytes, was {len(data)}")
    return made


def build(data):
    CACHE.mkdir(parents=True, exist_ok=True)
    code = [(ROOT / "tools" / n).read_bytes().replace(b"\r\n", b"\n") for n in ("opening.py", "mobiclip.py")]
    font = (ROOT / "fonts" / FONT).read_bytes()
    badges = sorted((key, [op[2:] for op in ops]) for key, ops in recipes_of(None).items()
                    if key[0] == "btl_uni_ini" and "zoku" in key[1])
    path = CACHE / f"opening-{digest(data, *code, font, badges, list(table()))}.mods"
    if not path.exists():
        made = rebuild(data)
        temporary = path.with_suffix(f".{os.getpid()}")
        temporary.write_bytes(made)
        for old in CACHE.glob("opening-*.mods"):
            old.unlink()
        temporary.replace(path)
    return path.read_bytes()


def from_cart():
    from build import SOURCE
    from gfxsheet import cart_files  # ndspy keeps several copies of the 256 MB cart
    names, read = cart_files(SOURCE)
    return bytes(read(names.index("data/opening.mods")))


def main(argv):
    opt = lambda flag, default: argv[argv.index(flag) + 1] if flag in argv else default
    if argv[:1] == ["build"]:
        Path(opt("--out", "work/opening.mods")).write_bytes(build(from_cart()))
        return 0
    if argv[:1] != ["sheet"]:
        print(__doc__)
        return 2
    ask = opt("--frames", "757,767,810,854,1185,1260,1500,1524,1590,1710,1733,1793,1866,1886,1935,2292,2298,2325,2355,3036,3040,3062,3090,3130,3195")
    frames = [int(f) for f in ask.split(",")]
    data = from_cart()
    raw = decode(data)
    if "--draft" in argv:  # what will be encoded, without waiting for it
        made = np.array(raw)
        for t, planes in english(raw).items():
            made[t] = np.concatenate([p.ravel() for p in planes])
    else:
        made = decode(build(data))
        kept = {t for t in range(len(raw)) if np.array_equal(raw[t], made[t])}
        print(len(kept), "pictures exactly as they were,", len(raw) - len(kept), "encoded again")
    rows = []
    for i in range(0, len(frames), 6):
        some = frames[i:i+6]
        for source in (raw, made):
            rows.append(np.hstack(to_rgb(source, some) + [np.zeros((H, W, 3), np.uint8)]*(6 - len(some))))
    Image.fromarray(np.vstack(rows)).save(opt("--out", "work/gfx/opening.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
