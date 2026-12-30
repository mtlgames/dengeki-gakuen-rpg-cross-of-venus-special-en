"""The 18 word tunnels (data/warp*.mods), lettered in English from gfx/video/warp.tsv.

    python -X utf8 tools/warp.py sheet [VIDEO ...] --out FILE [--frames 14,40,64,96,118]     Japanese above English
    python -X utf8 tools/warp.py build VIDEO --out FILE.mods

All videos show one tunnel that repeats every 32 pictures, each in its own colours. Taking what most of them agree on
gives the tunnel without letters; each video's three planes are then a smooth function of it. Nothing of the originals
is kept in this repo: the tunnel, the colours and the sound come from the player's cart at build time, and finished
videos are kept in work/cache/warp under the hash of everything that went into them. ffmpeg reads the originals.
"""
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import hashlib
import os
from pathlib import Path
import random
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
TABLE, CACHE = ROOT / "gfx/video/warp.tsv", ROOT / "work/cache/warp"
W, H, LOOP, Z = 256, 192, 32, 4
FONTS = {"serif": "CrimsonText-SemiBold.ttf", "bold": "CrimsonText-Bold.ttf", "slant": "CrimsonText-BoldItalic.ttf",
         "fira": "FiraSans-ExtraBold.ttf"}
WHITE_FROM, WHITE_FULL, TITLE_IN, TITLE_OUT = 101, 113, 103, 121
SPEED = 1.12  # how much a phrase grows while it can be read
Q = 33  # the finest quantizer; the originals' moving pictures use the same


def table():
    out = {}
    for line in TABLE.read_text("utf8").splitlines():
        if line and not line.startswith("#"):
            videos, kind, start, end, size, text = line.split("\t")
            for video in videos.split(","):
                out.setdefault(video, []).append((kind, int(start or 0), int(end or 0), size, text.split("\\n")))
    return out


# --- the tunnel

def decode(data):
    """n x (3/2 H) x W planes, as 4:2:0 bytes"""
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"in-{os.getpid()}.mods"
    path.write_bytes(data)
    try:
        done = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
                              capture_output=True, stdin=subprocess.DEVNULL)
    except FileNotFoundError:
        raise SystemExit("the build needs ffmpeg on the PATH to read the game's videos") from None
    finally:
        path.unlink()
    if done.returncode or done.stderr:
        raise ValueError("ffmpeg: " + done.stderr[-300:].decode("utf8", "replace"))
    return np.frombuffer(done.stdout, np.uint8).reshape(-1, W*H*3//2)


def fit(x, y):
    good = np.ones(len(x), bool)
    for _ in range(4):
        k, m = np.polyfit(x[good], y[good], 1)
        off = np.abs(y - k*x - m)
        good = off < 2.5*np.median(off) + 1
    return k, m


def tunnel(raws):
    """32 x H x W: what the videos share. Letters are brighter than it in most, so the lower half of the samples decides."""
    luma = np.stack([raw[4:4 + 3*LOOP, :W*H] for raw in raws]).astype(np.float32)
    middle = np.median(luma[:, 0], 1)[:, None, None]
    spread = np.subtract(*np.percentile(luma[:, 0], [95, 5], axis=1))[:, None, None]
    shared = np.quantile((luma[:, :, ::5] - middle) / spread, 0.35, axis=0)  # a first guess on every fifth pixel
    line = [fit(shared[::3].ravel(), one[::3, ::5].ravel()) for one in luma]
    use = [i for i, (k, _) in enumerate(line) if k > 0]  # in the red ones the rays are darker than the ground
    out = np.empty((LOOP, W*H), np.float32)
    for t in range(LOOP):
        out[t] = np.quantile(np.concatenate([(luma[i, t::LOOP] - line[i][1]) / line[i][0] for i in use]), 0.4, axis=0)
    return out.reshape(LOOP, H, W)


def colours(raw, loop):
    """For each plane the points (shared value, plane value) of a curve through this video's tunnel."""
    half = (loop[:, ::2, ::2] + loop[:, 1::2, ::2] + loop[:, ::2, 1::2] + loop[:, 1::2, 1::2]) / 4
    size, out = W*H, []
    for shared, plane in ((loop, raw[4:4+LOOP, :size]), (half, raw[4:4+LOOP, size:size*5//4]), (half, raw[4:4+LOOP, size*5//4:])):
        shared, plane = shared.ravel(), plane.ravel()
        edges = np.percentile(shared, [0, 1, 3, 6, 10, 16, 24, 34, 45, 56, 67, 77, 85, 91, 95, 98, 99.5, 100])
        bins = np.digitize(shared, edges[1:-1])
        out.append([(np.median(shared[bins == b]), np.median(plane[bins == b])) for b in range(len(edges) - 1)])
    return out


def ground(raw, loop):
    """32 x 3 x H x W, the tunnel in this video's colours."""
    return np.stack([np.interp(loop, *zip(*curve)) for curve in colours(raw, loop)], 1)


# --- lettering

@lru_cache(None)
def font(name, size):
    return ImageFont.truetype(str(ROOT / "fonts" / FONTS[name]), round(size*Z))


def note(draw, x, base, size):
    """The eighth note no font here has."""
    r = size*0.17
    draw.ellipse((x, base - 1.5*r, x + 2.4*r, base + 0.3*r), fill=255)
    draw.rectangle((x + 2*r, base - size*0.78, x + 2.4*r, base - 0.6*r), fill=255)
    draw.polygon([(x + 2.4*r, base - size*0.78), (x + 4*r, base - size*0.45), (x + 3.6*r, base - size*0.2),
                  (x + 3.4*r, base - size*0.42), (x + 2.4*r, base - size*0.55)], fill=255)


def words(name, size, lines):
    """L mask of the screen at 4x, the lines centred, no wider than the screen once the phrase has grown."""
    room = (W - 8) / SPEED
    while max(font(name, size).getlength(line) for line in lines) / Z > room:
        size -= 0.5
    mask = Image.new("L", (W*Z, H*Z))
    draw, face = ImageDraw.Draw(mask), font(name, size)
    cap = -face.getbbox("H", anchor="ls")[1]
    steps = [0]
    for line in lines[1:]:
        steps.append(steps[-1] + size*Z*(1.02 if line else 0.55))
    top = (H*Z - steps[-1] - cap) / 2 + cap
    for line, y in zip(lines, steps):
        draw.text((W*Z/2, top + y), line, font=face, fill=255, anchor="ms")
    return mask


def zoomed(image, scale, dx=0, dy=0):
    """What the screen shows of a 4x picture at this size, about its middle."""
    w, h = W*Z/scale, H*Z/scale
    x, y = (W*Z - w)/2 - dx*Z/scale, (H*Z - h)/2 - dy*Z/scale
    if x < 0 or y < 0 or x + w > W*Z or y + h > H*Z:
        moved = Image.new(image.mode, image.size)
        moved.paste(image, (round(dx*Z/scale), round(dy*Z/scale)))
        image, x, y = moved, (W*Z - w)/2, (H*Z - h)/2
    return image.resize((W, H), Image.BOX, box=(x, y, x + w, y + h))


def lay(planes, colour, mask, alpha=1.0):
    a = np.asarray(mask, np.float32)/255*alpha
    for plane, c in zip(planes, colour):
        plane += (c - plane)*a


LIGHT, DARK = (253, 128, 128), (6, 128, 128)
ramp = lambda t, a, b: min(1.0, max(0.0, (t - a) / (b - a)))


def phrase(planes, t, start, end, mask):
    leave = end - 7
    if t < leave:
        scale = 1 + (SPEED - 1)*ramp(t, start, leave)
    else:
        scale = SPEED*(1 + 2.2*ramp(t, leave, end)**1.5)
    alpha = ramp(t, start, start + 5) * (1 - ramp(t, end - 5, end))
    if alpha:
        lay(planes, LIGHT, zoomed(mask, scale), alpha)


def final(planes, t, start, end, mask):
    """The shadow comes first, then the letters, then an echo of them that grows and fades."""
    leave = end - 6
    scale = 1 + (SPEED - 1)*ramp(t, start, leave) + 2.4*ramp(t, leave, end)**1.5
    gone = 1 - ramp(t, end - 4, end)
    lay(planes, DARK, zoomed(mask, min(scale, SPEED), 3, 3), 0.85*ramp(t, start, start + 5)*(1 - ramp(t, leave, end)))
    if start + 6 < t < start + 14:
        lay(planes, LIGHT, zoomed(mask, scale*(1 + 0.6*ramp(t, start + 6, start + 14))), 0.45*(1 - ramp(t, start + 6, start + 14)))
    lay(planes, LIGHT, zoomed(mask, scale), ramp(t, start + 3, start + 7)*gone)


def banner(size, text):
    """A long strip for the scroll: L mask at 1x, drawn at 4x."""
    face, cut = font("fira", size), text.endswith("♪")
    length = face.getlength(text.rstrip("♪"))
    mask = Image.new("L", (round(length + size*Z), round(size*Z*1.4)))
    draw = ImageDraw.Draw(mask)
    draw.text((0, size*Z), text.rstrip("♪"), font=face, fill=255, anchor="ls")
    if cut:
        note(draw, length + size*Z*0.12, size*Z, size*Z)
    return mask.resize((mask.width // Z, mask.height // Z), Image.BOX)


def scroll(planes, t, start, end, strip):
    x = round(W - (W + strip.width + 8)*(t - start)/(end - start))
    for colour, d in ((DARK, 4), (LIGHT, 0)):
        mask = Image.new("L", (W, H))
        mask.paste(strip, (x + d, (H - strip.height)//2 + d))
        lay(planes, colour, mask)


def to_planes(rgb):
    r, g, b = (np.asarray(rgb, np.float32)[..., i] for i in range(3))
    return (r + 2*g + b)/4, (2*g - r - b)/4 + 128, (r - b)/2 + 128


def hexes(text):
    return [tuple(int(c[i:i+2], 16) for i in (1, 3, 5)) for c in text.split("-")]


def title(rows):
    """RGB picture and L mask at 4x of the work's title."""
    specs = []
    for size, text in rows:
        name, points, colour, *ring = size.split()
        ring_colour, width = (hexes(ring[0].split(":")[0])[0], float(ring[0].split(":")[1])) if ring else ((0, 0, 0), 0)
        points = float(points)
        while font(name, points).getlength(text)/Z + 2*width > W - 12:
            points -= 0.5
        specs.append((text, name, points, hexes(colour), ring_colour, width))
    total = sum(s[2] for s in specs)
    y, picture, mask = (H - total)/2, Image.new("RGB", (W*Z, H*Z), "white"), Image.new("L", (W*Z, H*Z))
    for ring in (True, False):
        at = y
        for text, name, points, fill, ring_colour, width in specs:
            base = (at + points*0.8)*Z
            part = Image.new("L", mask.size)
            ImageDraw.Draw(part).text((W*Z/2, base), text, font=font(name, points), fill=255, anchor="ms",
                                      stroke_width=round(width*Z) if ring else 0)
            if ring:
                shade = Image.new("RGB", mask.size, ring_colour)
            else:
                t = np.clip((np.arange(H*Z) - base + points*Z*0.68) / (points*Z*0.68), 0, 1)[:, None, None]
                rows_ = np.array(fill[0])*(1 - t) + np.array(fill[-1])*t
                shade = Image.fromarray(np.broadcast_to(rows_, (H*Z, W*Z, 3)).astype(np.uint8).copy(), "RGB")
            if width or not ring:
                picture.paste(shade, (0, 0), part)
                mask.paste(255, (0, 0), part)
            at += points
    # Colour a little past the letters, so that shrinking doesn't mix in white.
    return picture, mask.filter(ImageFilter.GaussianBlur(0.5))


def drift(video, letters, busy):
    """Single letters flying out of the tunnel: per picture [(letter, x, y, size, alpha)]. They stay clear of the phrases."""
    dice, out = random.Random("warp" + video), [[] for _ in range(WHITE_FULL)]
    for start in range(-20, WHITE_FROM):
        for _ in range(1 if start % 3 else 2):
            angle, life, letter = dice.uniform(0, 2*np.pi), dice.randint(20, 30), dice.choice(letters)
            for age in range(life):
                t = start + age
                if 0 <= t < WHITE_FULL:
                    far = (age/life)**1.5
                    x, y = W/2 + np.cos(angle)*(24 + 150*far), H/2 + np.sin(angle)*(24 + 130*far)
                    if not (0 < x < W and 0 < y < H) or busy[t] and abs(y - H/2) < busy[t] + 9:
                        continue
                    out[t].append((letter, x, y, 9 + 13*far, 0.75*min(1, age/6)))
    return out


def compose(video, rows, back, count=160):
    """[(luma, second, third plane)] of the English video."""
    parts, busy = [], [0]*count
    for kind, start, end, size, lines in rows:
        if kind == "title":
            continue
        if kind == "scroll":
            strip = banner(float(size), lines[0])
            parts.append((scroll, start, end, strip))
            tall = strip.height/2
        else:
            mask = words("fira" if kind == "bold" else "serif", float(size), lines)
            parts.append((phrase if kind == "phrase" else final, start, end, mask))
            tall = (mask.getbbox()[3] - mask.getbbox()[1])/2/Z*SPEED
            tall = max(tall, H/2 - mask.getbbox()[1]/Z)
        for t in range(start, end):
            busy[t] = max(busy[t], tall)
    letters = [c for kind, *_, lines in rows if kind != "title" for c in "".join(lines) if c.isalnum()]
    flying = drift(video, letters, busy)
    logo, shape = title([(size, lines[0]) for kind, _, _, size, lines in rows if kind == "title"])
    frames = []
    for t in range(count):
        if t < WHITE_FULL:
            planes = back[(t - 4) % LOOP].astype(np.float32).copy()
            specks = Image.new("L", (W*2, H*2))
            draw = ImageDraw.Draw(specks)
            for letter, x, y, size, alpha in flying[t]:
                draw.text((x*2, y*2), letter, font=font("serif", size*2/Z), fill=round(255*alpha), anchor="mm")
            lay(planes, LIGHT, specks.resize((W, H), Image.BOX))
            for draw_part, start, end, art in parts:
                if start <= t <= end:
                    draw_part(planes, t, start, end, art)
            lay(planes, LIGHT, np.full((H, W), 255), ramp(t, WHITE_FROM, WHITE_FULL))
        else:
            planes = np.stack([np.full((H, W), c, np.float32) for c in LIGHT])
        shown = ramp(t, TITLE_IN, TITLE_IN + 8)*(1 - ramp(t, TITLE_OUT + 4, TITLE_OUT + 14))
        if shown:
            scale = 1 + 0.02*ramp(t, TITLE_IN, TITLE_OUT) + 3*ramp(t, TITLE_OUT, TITLE_OUT + 14)**1.6
            colour = to_planes(zoomed(logo, scale))
            lay(planes, colour, zoomed(shape, scale), shown)
        planes = planes.clip(0, 255)
        frames.append((planes[0].round(), *(p.reshape(H//2, 2, W//2, 2).mean((1, 3)).round() for p in planes[1:])))
    return frames


# --- the build

def digest(*parts):
    h = hashlib.sha1()
    for part in parts:
        h.update(hashlib.sha1(part if isinstance(part, bytes) else repr(part).encode()).digest())
    return h.hexdigest()


def job(args):
    video, data, rows, loop, path = args
    import mobiclip
    source = mobiclip.Mods(data)
    old = source.split()
    frames = compose(video, rows, ground(decode(data), loop), len(old))
    largest = max(len(packet) for packet, _ in source.packets)  # picture and sound; the game's buffer may be no bigger
    sounds = [packet[1] for packet in source.packets]
    for q in range(Q, Q + 6):  # no longer than the original, which the card had to deliver in time
        pictures, _ = mobiclip.encode(frames, {n for n, p in enumerate(old) if p[3]}, [largest - len(p[1]) for p in old], q)
        source.packets = [(new + p[1], sound) for (new, _), p, sound in zip(pictures, old, sounds)]
        made = source.save()
        if len(made) <= len(data):
            break
    else:
        raise ValueError(f"warp{video}: {len(made)} bytes, was {len(data)}")
    temporary = path.with_suffix(f".{os.getpid()}")
    temporary.write_bytes(made)
    temporary.replace(path)
    return video


def english(originals, jobs=3):
    """{video: original .mods} -> {video: English .mods}"""
    rows = table()
    if set(rows) != set(originals):
        raise ValueError(f"gfx/video/warp.tsv and the cart differ: {sorted(set(rows) ^ set(originals))}")
    CACHE.mkdir(parents=True, exist_ok=True)
    everything = [originals[v] for v in sorted(originals)]
    code = [(ROOT / "tools" / n).read_bytes().replace(b"\r\n", b"\n") for n in ("warp.py", "mobiclip.py")]
    fonts = [(ROOT / "fonts" / n).read_bytes() for n in FONTS.values()]
    common = digest(*everything, *code, *fonts)
    paths = {v: CACHE / f"warp{v}-{digest(common, rows[v])}.mods" for v in originals}
    missing = [v for v in sorted(originals) if not paths[v].exists()]
    if missing:
        import mobiclip
        # Compile here first: workers that all write numba's cache at once leave broken code in it.
        mobiclip.Mods(everything[0]).split()
        blank = [np.full((H, W), 90), np.full((H//2, W//2), 128), np.full((H//2, W//2), 128)]
        mobiclip.encode([blank, blank], {0}, [W*H]*2, Q)
        loop = tunnel([decode(data) for data in everything])
        with ProcessPoolExecutor(jobs) as pool:
            for video in pool.map(job, [(v, originals[v], rows[v], loop, paths[v]) for v in missing]):
                print(f"warp{video}.mods drawn", flush=True)
        for v in missing:
            for old in CACHE.glob(f"warp{v}-*.mods"):
                if old != paths[v]:
                    old.unlink()
    return {v: p.read_bytes() for v, p in paths.items()}


def from_cart():
    from ndspy import rom as nds
    from build import SOURCE
    rom = nds.NintendoDSRom(SOURCE.read_bytes())
    folder = rom.filenames["data"]
    return {n[4:-5]: bytes(rom.files[folder.idOf(n)]) for n in folder.files if n.startswith("warp") and n.endswith(".mods")}


def to_rgb(raw, frames):
    out = []
    for f in frames:
        y = raw[f, :W*H].reshape(H, W).astype(int)
        a, b = (raw[f, W*H + i*W*H//4:][:W*H//4].reshape(H//2, W//2).repeat(2, 0).repeat(2, 1).astype(int) - 128 for i in (0, 1))
        out.append(np.stack([y - a + b, y + a, y - a - b], -1).clip(0, 255).astype(np.uint8))
    return out


def main(argv):
    opt = lambda flag, default: argv[argv.index(flag) + 1] if flag in argv else default
    originals = from_cart()
    names = [a for a in argv[1:] if a in originals] or sorted(originals)
    if argv[:1] == ["build"]:
        Path(opt("--out", "work/warp.mods")).write_bytes(english(originals)[names[0]])
        return 0
    if argv[:1] != ["sheet"]:
        print(__doc__)
        return 2
    frames = [int(f) for f in opt("--frames", "14,40,64,96,118").split(",")]
    if "--draft" in argv:  # what will be encoded, without waiting for it
        loop, rows = tunnel([decode(originals[v]) for v in sorted(originals)]), table()
        made = {v: np.stack([np.concatenate([p.ravel() for p in f]) for f in
                             compose(v, rows[v], ground(decode(originals[v]), loop))]) for v in names}
    else:
        done = english(originals)
        made = {v: decode(done[v]) for v in names}
    lines = []
    for v in names:
        for raw in ([] if "--english" in argv else [decode(originals[v])]) + [made[v]]:
            lines.append(np.hstack(to_rgb(raw, frames)))
    Image.fromarray(np.vstack(lines)).save(opt("--out", "work/gfx/warp/sheet.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
