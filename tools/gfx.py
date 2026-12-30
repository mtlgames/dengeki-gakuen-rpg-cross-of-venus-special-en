"""The game's three picture formats: .iba (animated textured quads), .bpg (meta-tiled 8bpp) and .ebp (linear bitmap).

A picture is a list of frames; a frame is a numpy array of raw pixel values (palette index, plus alpha bits in the
A3I5/A5I3 textures). `rgba(i)` shows a frame, `set_rgba(i, image)` maps a drawn one onto the frame's own palette, and
`save()` rebuilds the file. Saving retiles the texture, so a rebuilt file differs in bytes but shows the same pixels
(`python -X utf8 tools/gfx.py [pack]` proves it for every picture in the cart).
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import struct
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BPP = {1: 8, 2: 2, 3: 4, 4: 8, 6: 8}  # iba texture format -> bits per pixel
A3I5, A5I3 = 1, 6


def rgb555(raw):
    v = np.frombuffer(raw, "<u2").astype(int)
    c = np.stack([v & 31, v >> 5 & 31, v >> 10 & 31], -1)
    return (c << 3 | c >> 2).astype(np.uint8)


def unpack(raw, bpp, w, h):
    a = np.frombuffer(raw, np.uint8)
    if bpp < 8:
        a = np.stack([a >> s & (1 << bpp) - 1 for s in range(0, 8, bpp)], -1).ravel()
    a = a[:w*h]
    return np.pad(a, (0, w*h - len(a))).reshape(h, w)  # the file leaves out unused rows at the bottom


def repack(a, bpp):
    a = a.ravel()
    if bpp == 8:
        return a.tobytes()
    n = 8 // bpp
    a = a.reshape(-1, n)
    return sum((a[:, i].astype(np.uint8) << i*bpp) for i in range(n)).astype(np.uint8).tobytes()


class Picture:
    """frames: raw pixel arrays; palette(i): that frame's colours."""

    def rgba(self, i=0):
        raw, pal = self.frames[i], self.palette(i)
        index, alpha = self.split(raw)
        rgb = np.vstack([pal, np.zeros((256 - len(pal), 3), np.uint8)])[index]
        return np.dstack([rgb, alpha])

    def split(self, raw):
        return raw, np.where(raw == 0, 0, 255).astype(np.uint8)

    def set_rgba(self, i, image):
        """Draw `image` (h x w x 4) into frame i. Pixels equal to what was there keep their exact index."""
        image = np.asarray(image, np.uint8)
        old, out = self.rgba(i), self.frames[i].copy()
        if image.shape != old.shape:
            raise ValueError(f"picture is {old.shape[1]}x{old.shape[0]}, new one {image.shape[1]}x{image.shape[0]}")
        same = (image == old).all(-1) | ((image[..., 3] == 0) & (old[..., 3] == 0))
        if not same.all():
            out[~same] = self.join(image[~same], self.palette(i))
        self.frames[i] = out

    first = 1  # index 0 is transparent

    def nearest(self, rgb, pal):
        table = pal[self.first:].astype(int)
        colours, where = np.unique(rgb, axis=0, return_inverse=True)
        out = np.empty(len(colours), np.uint8)
        for i in range(0, len(colours), 4096):
            d = colours[i:i+4096, None].astype(int) - table[None]
            out[i:i+4096] = (d*d*(3, 6, 1)).sum(-1).argmin(1) + self.first
        return out[where.ravel()]

    def join(self, rgba, pal):
        return np.where(rgba[:, 3] < 128, 0, self.nearest(rgba[:, :3], pal)).astype(np.uint8)


class Iba(Picture):
    old = None  # the original frames' tiles; None: any tile may be stored mirrored

    def __init__(self, data):
        self.fmt, count, colours, pals, w, h, meta, tex, labels, _ = struct.unpack_from("<BBBBHHIIHH", data)
        self.bpp, self.colours, self.old_size = BPP[self.fmt], colours + 1, tex
        self.first = 0 if self.fmt in (A3I5, A5I3) else 1
        p = 0x14
        for _ in range(labels):
            p = p + 4 + struct.unpack_from("<H", data, p + 2)[0] + 3 & ~3
        self.labels, self.nlabels = data[0x14:p], labels
        size = self.colours * 2
        self.pals = [data[p+i*size:p+(i+1)*size] for i in range(pals)]
        p += size * pals
        atlas = unpack(data[p+meta:p+meta+tex], self.bpp, w, h)
        self.heads, self.frames = [], []
        end = p + meta
        for _ in range(count):
            head = data[p:p+24]
            groups, (fw, fh) = struct.unpack_from("<H", head)[0], head[6:8]
            p += 24
            frame = np.zeros((fh*8, fw*8), np.uint8)
            for _ in range(groups):
                gx, gy, n = data[p:p+3]
                for i in range(n):
                    pos, word = struct.unpack_from("<BH", data, p + 3 + i*3)
                    u, v, k = (word >> 14 | (word & 15) << 2)*8, (word >> 8 & 63)*8, (word >> 4 & 7)*8 + 8
                    strip = atlas[v:v+8, u:u+k]
                    if pos & 0x80:
                        strip = strip[:, ::-1]
                    if pos & 0x40:
                        strip = strip[::-1]
                    x, y = gx*64 + (pos >> 3 & 7)*8, gy*64 + (pos & 7)*8
                    room = frame[y:y+8, x:x+k]
                    room[:] = strip[:room.shape[0], :room.shape[1]]
                p += 3 + n*3 + 3 & ~3
            self.heads.append(head)
            self.frames.append(frame)
        if p != end:
            raise ValueError(f"pattern data ends at {p:#x}, not {end:#x}")
        self.old = {f[y:y+8, x:x+8].tobytes() for f in self.frames
                    for y in range(0, f.shape[0], 8) for x in range(0, f.shape[1], 8)}

    def palette(self, i):
        return rgb555(self.pals[min(self.heads[i][4], len(self.pals) - 1)])

    def split(self, raw):
        if self.fmt == A3I5:
            a = raw >> 5
            return raw & 31, ((a.astype(int) << 5 | a << 2 | a >> 1) & 255).astype(np.uint8)
        if self.fmt == A5I3:
            a = raw >> 3
            return raw & 7, ((a.astype(int) << 3 | a >> 2) & 255).astype(np.uint8)
        return super().split(raw)

    def join(self, rgba, pal):
        shift = {A3I5: 5, A5I3: 3}.get(self.fmt)
        if shift:
            return (self.nearest(rgba[:, :3], pal) | rgba[:, 3] >> shift << shift).astype(np.uint8)
        return super().join(rgba, pal)

    def strips(self, frame, tiles, at):
        """[(group x, group y, [(position byte, cell, length)])] for one frame; new tiles join `tiles`."""
        h, w = frame.shape
        visible = self.split(frame)[1] > 0
        groups = []

        def longest(row, x):
            best = (0, 0)
            for a in at.get(row[x], ()):
                n = 1
                while x + n < len(row) and a + n < len(tiles) and tiles[a+n] == row[x+n]:
                    n += 1
                best = max(best, (n, a))
            return best

        for gy in range(0, h, 64):
            for gx in range(0, w, 64):
                quads = []
                for y in range(gy, min(gy + 64, h), 8):
                    row = [frame[y:y+8, x:x+8].tobytes() if visible[y:y+8, x:x+8].any() else None
                           for x in range(gx, min(gx + 64, w), 8)]
                    x = 0
                    while x < len(row):
                        if row[x] is None:
                            x += 1
                            continue
                        pos = x << 3 | (y - gy) // 8
                        n, cell = longest(row, x)
                        if not n:
                            n, cell, flip = 1, *self.cell(row[x], tiles, at)
                            pos |= flip
                        if quads and not (pos | quads[-1][0]) & 0xc0:
                            p, c, k = quads[-1]
                            if p + 8*k == pos and c + k == cell and k + n <= 8:
                                quads[-1] = p, c, k + n
                                x += n
                                continue
                        quads.append((pos, cell, n))
                        x += n
                if quads:
                    groups.append((gx//64, gy//64, quads))
        return groups

    def cell(self, tile, tiles, at):
        a = np.frombuffer(tile, np.uint8).reshape(8, 8)
        # The hardware draws a mirrored tile a pixel off (the originals show it too), so no new lettering is mirrored.
        for flip, b in ((0x80, a[:, ::-1]), (0x40, a[::-1]), (0xc0, a[::-1, ::-1])) if self.old is None or tile in self.old else ():
            if b.tobytes() in at:
                return at[b.tobytes()][0], flip
        tiles.append(tile)
        at[tile] = [len(tiles) - 1]
        return len(tiles) - 1, 0

    def save(self):
        """Store each distinct tile once (also mirrored), in reading order, and draw frames from runs of up to 8."""
        tiles, at = [], {}
        plans = [self.strips(frame, tiles, at) for frame in self.frames]
        # The smallest texture in bytes, then the squarest, whose sides are powers of two.
        options = []
        for w in (8, 16, 32, 64, 128, 256, 512):
            rows = max(1, -(-len(tiles) // (w//8))) * 8
            h = max(8, 1 << (rows - 1).bit_length())
            if h <= 512:
                options.append((w*rows, abs(w - h), w, h, rows))
        if not options:
            raise ValueError("picture needs more than a 512x512 texture")
        _, _, w, h, rows = min(options)
        across = w // 8
        atlas = np.zeros((rows, w), np.uint8)
        for cell, tile in enumerate(tiles):
            y, x = divmod(cell, across)
            atlas[y*8:y*8+8, x*8:x*8+8] = np.frombuffer(tile, np.uint8).reshape(8, 8)
        meta = b""
        for head, groups in zip(self.heads, plans):
            meta += struct.pack("<H", len(groups)) + head[2:]
            for gx, gy, quads in groups:
                pieces = []
                for pos, cell, n in quads:
                    while n:  # a run that passes the texture's right edge becomes two
                        v, u = divmod(cell, across)
                        k = min(n, across - u)
                        pieces.append(struct.pack("<BH", pos, (u & 3) << 14 | v << 8 | (k - 1) << 4 | u >> 2))
                        pos, cell, n = pos + 8*k if n > k else pos, cell + k, n - k
                part = bytes([gx, gy, len(pieces)]) + b"".join(pieces)
                meta += part + bytes(-len(part) % 4)
        texture = repack(atlas, self.bpp)
        self.new_size = len(texture)
        head = struct.pack("<BBBBHHIIHH", self.fmt, len(self.frames), self.colours - 1, len(self.pals), w, h,
                           len(meta), len(texture), self.nlabels, 0)
        return head + self.labels + b"".join(self.pals) + meta + texture


class Bpg(Picture):
    def __init__(self, data):
        self.head = data[:16]
        colours, _, w, h, bw, bh = struct.unpack_from("<HHHHHH", data, 4)
        self.pal = data[16:16+colours*2]
        self.order = np.empty((h, w), int)
        n = 0
        for by in range(0, h, bh):
            for bx in range(0, w, bw):
                for ty in range(by, by + bh, 8):
                    for tx in range(bx, bx + bw, 8):
                        self.order[ty:ty+8, tx:tx+8] = np.arange(n, n + 64).reshape(8, 8)
                        n += 64
        self.frames = [np.frombuffer(data, np.uint8, n, 16 + colours*2)[self.order]]
        self.tail = data[16+colours*2+n:]

    def palette(self, i):
        return rgb555(self.pal)

    def save(self):
        flat = np.empty(self.order.size, np.uint8)
        flat[self.order.ravel()] = self.frames[0].ravel()
        return self.head + self.pal + flat.tobytes() + self.tail


class Ebp(Picture):
    def __init__(self, data):
        w, h, bpp = struct.unpack_from("<III", data)
        self.colours = 256 if bpp == 8 else 16  # Special's 8bpp map textures; the interface ones say 0x35
        start = 12 + 4*self.colours
        self.head, self.bpp = data[:start], 4 if bpp == 4 else 8
        self.frames = [unpack(data[start:], self.bpp, w, h)]
        self.tail = data[start + w*h*self.bpp//8:]

    def palette(self, i):
        return np.frombuffer(self.head, np.uint8, 4*self.colours, 12).reshape(-1, 4)[:, :3]

    def save(self):
        return self.head + repack(self.frames[0], self.bpp) + self.tail


class Tex4x4(Picture):
    """Special's 3D map textures: 4x4 blocks of 2-bit texels, each block with its own 2-4 colours and a mode.

    Only blocks whose pixels change are encoded again, into colours no other block uses or, when those run out, into
    the closest colours the texture has: the palette keeps its size.
    """

    def __init__(self, data):
        self.w, self.h, tag, pal, index, texels = struct.unpack_from("<6I", data)
        if tag != 0x4444 or len(data) != 24 + pal + index + texels:
            raise ValueError("not a TEX4x4 texture")
        self.colours = rgb555(data[24:24 + pal]).astype(int)
        self.raw_pal = np.frombuffer(data, "<u2", pal//2, 24).copy()
        self.texels = np.frombuffer(data, "<u4", texels//4, 24 + pal).copy()
        self.index = np.frombuffer(data, "<u2", index//2, 24 + pal + texels).copy()
        self.frames = [self.decode()]

    def ramp(self, word):
        """The four RGBA colours of a block's palette word."""
        at, mode = 2*(int(word) & 0x3fff), int(word) >> 14
        n = 4 if mode == 2 else 3 if mode == 0 else 2
        c = np.zeros((4, 3), int)
        have = self.colours[at:at + n]
        c[:len(have)] = have
        alpha = np.full(4, 255)
        if mode < 2:
            alpha[3] = 0
        if mode == 1:
            c[2] = (c[0] + c[1])//2
        if mode == 3:
            c[2], c[3] = (5*c[0] + 3*c[1])//8, (3*c[0] + 5*c[1])//8
        return np.column_stack([c, alpha]).astype(np.uint8)

    def decode(self):
        ramps = {w: self.ramp(w) for w in np.unique(self.index)}
        colours = np.stack([ramps[w] for w in self.index])
        picks = np.stack([self.texels >> 2*i & 3 for i in range(16)], -1).astype(int)
        blocks = np.take_along_axis(colours, picks[..., None], 1)
        return (blocks.reshape(self.h//4, self.w//4, 4, 4, 4).transpose(0, 2, 1, 3, 4)
                .reshape(self.h, self.w, 4))

    def rgba(self, i=0):
        return self.frames[0].copy()

    def set_rgba(self, i, image):
        image = np.asarray(image, np.uint8)
        old = self.frames[0]
        if image.shape != old.shape:
            raise ValueError(f"picture is {old.shape[1]}x{old.shape[0]}, new one {image.shape[1]}x{image.shape[0]}")

        def blocks(a):
            return (a.reshape(self.h//4, 4, self.w//4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(-1, 16, 4).astype(int))
        new, was = blocks(image), blocks(old)
        seen = (new[..., 3] >= 128) != (was[..., 3] >= 128)
        differs = seen | ((new[..., :3] != was[..., :3]).any(-1) & (new[..., 3] >= 128))
        changed = np.flatnonzero(differs.any(1))
        used = np.zeros(len(self.raw_pal)//4 + 1, bool)  # groups of four colours still needed
        for word in self.index[np.setdiff1d(np.arange(len(self.index)), changed)]:
            at, n = 2*(int(word) & 0x3fff), {0: 3, 2: 4}.get(int(word) >> 14, 2)
            used[at//4:(at + n - 1)//4 + 1] = True
        free = [g for g in range(len(self.raw_pal)//4) if not used[g]]
        made = {}
        # The most detailed blocks get their own colours first.
        spread = [-len(np.unique(new[b, new[b, :, 3] >= 128, :3], axis=0)) for b in changed]
        for b in changed[np.argsort(spread, kind="stable")]:
            solid = new[b, :, 3] >= 128
            pixels = new[b, solid, :3]
            mode = 2 if solid.all() else 0
            want = pick_colours(pixels, 4 if mode == 2 else 3)
            packed = (want >> 3) @ np.array([1, 32, 1024])
            key = (mode, tuple(sorted(packed)))
            if key not in made and free:
                g = free.pop(0)
                self.raw_pal[4*g:4*g + 4] = 0
                self.raw_pal[4*g:4*g + len(packed)] = packed
                self.colours[4*g:4*g + 4] = rgb555(self.raw_pal[4*g:4*g + 4].tobytes())
                made[key] = 2*g | mode << 14
            words = [made[key]] if key in made else np.unique(np.concatenate([self.index, [*made.values()] or [0]]))
            best = None
            for word in words:
                ramp = self.ramp(word).astype(int)
                if solid.all() < (ramp[3, 3] == 255):  # needs a see-through texel, this mode has none
                    continue
                usable = ramp[ramp[:, 3] == 255, :3]
                far = ((new[b, :, None, :3] - usable[None])**2).sum(-1)
                cost = far.min(1)[solid].sum()
                if best is None or cost < best[0]:
                    best = cost, word, np.where(solid, far.argmin(1), 3)
            _, self.index[b], picks = best
            self.texels[b] = sum(int(p) << 2*n for n, p in enumerate(picks))
        self.frames = [self.decode()]

    def save(self):
        pal, index, texels = self.raw_pal.tobytes(), self.index.tobytes(), self.texels.tobytes()
        return struct.pack("<6I", self.w, self.h, 0x4444, len(pal), len(index), len(texels)) + pal + texels + index


def pick_colours(pixels, n):
    """At most n colours standing for these pixels (median cut, then two rounds of k-means), 5 bits a channel."""
    if not len(pixels):
        return np.zeros((n, 3), int)
    distinct = np.unique(pixels, axis=0)
    if len(distinct) > n:
        groups = [pixels]
        while len(groups) < n:
            g = max((g for g in groups if len(g) > 1), key=lambda g: np.ptp(g, axis=0).max()*len(g), default=None)
            if g is None or not np.ptp(g, axis=0).any():
                break
            groups = [x for x in groups if x is not g]
            axis = np.ptp(g, axis=0).argmax()
            g = g[g[:, axis].argsort(kind="stable")]
            cut = np.abs(np.diff(g[:, axis])).argmax() + 1 if len(g) < 5 else len(g)//2
            groups += [g[:cut], g[cut:]]
        distinct = np.array([g.mean(0) for g in groups])
        for _ in range(2):
            near = ((pixels[:, None] - distinct[None])**2).sum(-1).argmin(1)
            distinct = np.array([pixels[near == k].mean(0) if (near == k).any() else distinct[k]
                                 for k in range(len(distinct))])
    out = np.zeros((n, 3), int)
    out[:len(distinct)] = np.clip(np.rint(distinct), 0, 255)
    out[len(distinct):] = out[0]
    return out


def load(name, data):
    if name.endswith(".ebp") and data[8:12] == b"DD\0\0":
        return Tex4x4(data)
    return {"iba": Iba, "bpg": Bpg, "ebp": Ebp}[name.rsplit(".", 1)[-1]](data)


def prove(job):
    """Load, save and reload each picture of one pack: every frame must show the same pixels."""
    from pack import unpack_archive
    path, raw = job
    done, grown = 0, []
    for name, data in unpack_archive(raw):
        if name.endswith((".iba", ".bpg", ".ebp")):
            old = load(name, data)
            new = load(name, old.save())
            for i in range(len(old.frames)):
                a, b = old.rgba(i), new.rgba(i)
                seen = a[..., 3] > 0
                if not np.array_equal(a[..., 3], b[..., 3]) or not np.array_equal(a[seen], b[seen]):
                    raise ValueError(f"{path}::{name} frame {i} changed")
            done += 1
            if isinstance(old, Iba) and old.new_size > old.old_size:
                grown.append((old.new_size - old.old_size, f"{path}::{name}"))
    return done, grown


def main():
    from build import SOURCE
    import ndspy.rom
    rom = ndspy.rom.NintendoDSRom(SOURCE.read_bytes())
    jobs = [(rom.filenames.filenameOf(i) or "", bytes(f)) for i, f in enumerate(rom.files)]  # some have no name
    jobs = sorted((j for j in jobs if j[0].endswith(".pack")), key=lambda j: -len(j[1]))
    if len(sys.argv) > 1:
        jobs = [j for j in jobs if sys.argv[1] in j[0]]
    with ProcessPoolExecutor(8) as pool:
        totals = list(pool.map(prove, jobs))
    grown = sorted((g for t in totals for g in t[1]), reverse=True)
    print(f"{sum(t[0] for t in totals)} pictures rebuilt with the same pixels, "
          f"{len(grown)} need a larger texture than the original", *grown[:5])


if __name__ == "__main__":
    main()
