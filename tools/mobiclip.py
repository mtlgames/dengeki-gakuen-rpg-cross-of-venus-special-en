"""Read and write the game's .mods videos (Mobiclip, 256x192, 4:2:0 YCgCo).

    python -X utf8 tools/mobiclip.py FILE.mods       frames, quantizers, coding tools and packet sizes of a video

`Mods` splits a file into packets and puts them back; every packet is one picture followed by its sound blocks.
`encode` writes pictures with a subset of the format: 8x8 transforms, vertical, horizontal and flat prediction, and one
motion vector per 16x16 block into the picture before. `parse` walks a packet's picture and returns where it ends.
The bitstream layout and the code tables follow FFmpeg's libavcodec/mobiclip.c.
"""
from pathlib import Path
from struct import pack, unpack_from
import sys

from numba import njit
import numpy as np

W, H = 256, 192
Q8 = np.array([
    [20, 19, 19, 25, 18, 25, 19, 24, 24, 19, 20, 18, 32, 18, 20, 19, 19, 24, 24, 19, 19, 25, 18, 25, 18, 25, 18, 25, 19, 24, 24, 19,
     19, 24, 24, 19, 18, 32, 18, 20, 18, 32, 18, 24, 24, 19, 19, 24, 24, 18, 25, 18, 25, 18, 19, 24, 24, 19, 18, 32, 18, 24, 24, 18],
    [22, 21, 21, 28, 19, 28, 21, 26, 26, 21, 22, 19, 35, 19, 22, 21, 21, 26, 26, 21, 21, 28, 19, 28, 19, 28, 19, 28, 21, 26, 26, 21,
     21, 26, 26, 21, 19, 35, 19, 22, 19, 35, 19, 26, 26, 21, 21, 26, 26, 19, 28, 19, 28, 19, 21, 26, 26, 21, 19, 35, 19, 26, 26, 19],
    [26, 24, 24, 33, 23, 33, 24, 31, 31, 24, 26, 23, 42, 23, 26, 24, 24, 31, 31, 24, 24, 33, 23, 33, 23, 33, 23, 33, 24, 31, 31, 24,
     24, 31, 31, 24, 23, 42, 23, 26, 23, 42, 23, 31, 31, 24, 24, 31, 31, 23, 33, 23, 33, 23, 24, 31, 31, 24, 23, 42, 23, 31, 31, 23],
    [28, 26, 26, 35, 25, 35, 26, 33, 33, 26, 28, 25, 45, 25, 28, 26, 26, 33, 33, 26, 26, 35, 25, 35, 25, 35, 25, 35, 26, 33, 33, 26,
     26, 33, 33, 26, 25, 45, 25, 28, 25, 45, 25, 33, 33, 26, 26, 33, 33, 25, 35, 25, 35, 25, 26, 33, 33, 26, 25, 45, 25, 33, 33, 25],
    [32, 30, 30, 40, 28, 40, 30, 38, 38, 30, 32, 28, 51, 28, 32, 30, 30, 38, 38, 30, 30, 40, 28, 40, 28, 40, 28, 40, 30, 38, 38, 30,
     30, 38, 38, 30, 28, 51, 28, 32, 28, 51, 28, 38, 38, 30, 30, 38, 38, 28, 40, 28, 40, 28, 30, 38, 38, 30, 28, 51, 28, 38, 38, 28],
    [36, 34, 34, 46, 32, 46, 34, 43, 43, 34, 36, 32, 58, 32, 36, 34, 34, 43, 43, 34, 34, 46, 32, 46, 32, 46, 32, 46, 34, 43, 43, 34,
     34, 43, 43, 34, 32, 58, 32, 36, 32, 58, 32, 43, 43, 34, 34, 43, 43, 32, 46, 32, 46, 32, 34, 43, 43, 34, 32, 58, 32, 43, 43, 32],
], np.int64)
ZIGZAG = np.array([0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5, 12, 19, 26, 33, 40, 48, 41, 34, 27, 20, 13, 6, 7, 14, 21,
                   28, 35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51, 58, 59, 52, 45, 38, 31, 39, 46, 53, 60, 61,
                   54, 47, 55, 62, 63], np.int64)
CBP_I = np.array([
    0x00, 0x1F, 0x3F, 0x0F, 0x08, 0x04, 0x02, 0x01, 0x0B, 0x0E, 0x1B, 0x0D, 0x03, 0x07, 0x0C, 0x17, 0x1D, 0x0A, 0x1E, 0x05, 0x10,
    0x2F, 0x37, 0x3B, 0x13, 0x3D, 0x3E, 0x09, 0x1C, 0x06, 0x15, 0x1A, 0x33, 0x11, 0x12, 0x14, 0x18, 0x20, 0x3C, 0x35, 0x19, 0x16,
    0x3A, 0x30, 0x31, 0x32, 0x27, 0x34, 0x2B, 0x2D, 0x39, 0x38, 0x23, 0x36, 0x2E, 0x21, 0x25, 0x22, 0x24, 0x2C, 0x2A, 0x28, 0x29,
    0x26], np.int64)
CBP_P = np.array([
    0x00, 0x0F, 0x04, 0x01, 0x08, 0x02, 0x0C, 0x03, 0x05, 0x0A, 0x0D, 0x07, 0x0E, 0x0B, 0x1F, 0x09, 0x06, 0x10, 0x3F, 0x1E, 0x17,
    0x1D, 0x1B, 0x1C, 0x13, 0x18, 0x1A, 0x12, 0x11, 0x14, 0x15, 0x20, 0x2F, 0x16, 0x19, 0x37, 0x3D, 0x3E, 0x3B, 0x3C, 0x33, 0x35,
    0x21, 0x24, 0x22, 0x28, 0x23, 0x2C, 0x30, 0x27, 0x2D, 0x25, 0x3A, 0x2B, 0x2E, 0x2A, 0x31, 0x34, 0x38, 0x32, 0x29, 0x26, 0x39,
    0x36], np.int64)
SUB_I = np.array([15, 0, 2, 1, 4, 8, 12, 3, 11, 13, 14, 7, 10, 5, 9, 6], np.int64)      # after ue 1..16
SUB_P = np.array([0, 4, 1, 8, 2, 12, 3, 5, 10, 15, 7, 13, 14, 11, 9, 6], np.int64)
# Run/level codes: lengths and symbols (last << 11 | run << 5 | level) of table 0, codes in order.
RL_LENGTH = [9, 11, 11, 11, 11, *[10]*12, *[11]*8, *[12]*16, 7, 10, 10, *[9]*21, *[8]*13, *[7]*8, *[6]*10, 5, 5, 5, 4, 2, 3, 4, 4]
RL_SYMBOL = [
    0x0, 0x822, 0x803, 0xB, 0xA, 0xB81, 0xB61, 0xB41, 0xB21, 0x122, 0x102, 0xE2, 0xC2, 0xA2, 0x63, 0x43, 0x24, 0xC, 0x25, 0x2E1,
    0x301, 0xBA1, 0xBC1, 0xBE1, 0xC01, 0x26, 0x44, 0x83, 0xA3, 0xC3, 0x142, 0x321, 0x341, 0xC21, 0xC41, 0xC61, 0xC81, 0xCA1, 0xCC1,
    0xCE1, 0xD01, 0x0, 0x9, 0x8, 0xB01, 0xAE1, 0xAC1, 0xAA1, 0xA81, 0xA61, 0xA41, 0xA21, 0x802, 0x2C1, 0x2A1, 0x281, 0x261, 0x241,
    0x221, 0x201, 0x1E1, 0x82, 0x62, 0x7, 0x6, 0xA01, 0x9E1, 0x9C1, 0x9A1, 0x981, 0x961, 0x941, 0x921, 0x1C1, 0x1A1, 0x42, 0x23,
    0x5, 0x901, 0x8E1, 0x8C1, 0x8A1, 0x181, 0x161, 0x141, 0x4, 0x881, 0x861, 0x841, 0x821, 0x121, 0x101, 0xE1, 0xC1, 0x22, 0x3,
    0xA1, 0x81, 0x61, 0x801, 0x1, 0x21, 0x41, 0x2]
# Table 1, which some intra pictures use.
RL_SYMBOL1 = [
    0x0, 0x807, 0x806, 0x16, 0x15, 0x842, 0x823, 0x805, 0x1A1, 0xA3, 0x102, 0x83, 0x64, 0x44, 0x27, 0x14, 0x13, 0x17, 0x18, 0x28,
    0x122, 0x862, 0x882, 0x9E1, 0xA01, 0x19, 0x1A, 0x1B, 0x29, 0xC3, 0x2A, 0x45, 0xE3, 0x1C1, 0x808, 0x8A2, 0x8C2, 0xA21, 0xA41,
    0xA61, 0xA81, 0x0, 0x12, 0x11, 0x9C1, 0x9A1, 0x981, 0x961, 0x941, 0x822, 0x804, 0x181, 0x161, 0xE2, 0xC2, 0xA2, 0x63, 0x43,
    0x26, 0x25, 0x10, 0x82, 0xF, 0xE, 0xD, 0x901, 0x8E1, 0x8C1, 0x803, 0x141, 0x121, 0x101, 0x921, 0x62, 0x24, 0xC, 0xB, 0xA, 0x881,
    0x861, 0xC1, 0x8A1, 0xE1, 0x42, 0x23, 0x9, 0x802, 0xA1, 0x841, 0x821, 0x81, 0x61, 0x8, 0x7, 0x22, 0x6, 0x41, 0x5, 0x4, 0x801,
    0x1, 0x2, 0x21, 0x3]
# How much an escaped level grows, table 0: by run, then by run for the last coefficient.
GROW = np.array([[12, 6, 4, 3, 3, 3, 3, 2, 2, 2, 2] + [1]*16 + [0]*37, [3, 2] + [1]*39 + [0]*23], np.int64)
# Block modes of moving pictures: 0 predicted vector, 1-5 vector into the picture that many before, 6 and 7 intra, 8 and 9
# split in two (by height, by width). One code table per block size, index = height class * 4 + width class (16, 8, 4, 2).
MODE_LENGTH = [
    [2, 3, 3, 5, 5, 4, 4, 5, 5, 2], [2, 3, 4, 4, 3, 4, 4, 2], [3, 4, 4, 2, 4, 4, 3, 2], [1, 3, 4, 5, 5, 3, 3],
    [2, 4, 4, 3, 3, 4, 4, 2], [2, 3, 4, 4, 4, 4, 3, 2], [2, 3, 4, 4, 4, 4, 3, 2], [2, 2, 3, 4, 5, 5, 2],
    [2, 3, 4, 4, 3, 4, 4, 2], [2, 4, 4, 3, 4, 4, 3, 2], [2, 3, 3, 5, 5, 4, 3, 2], [2, 3, 4, 4, 3, 3, 2],
    [1, 4, 4, 3, 3, 4, 4], [2, 3, 4, 4, 3, 3, 2], [2, 3, 4, 4, 3, 3, 2], [3, 3, 2, 2, 3, 3]]
MODE_SYMBOL = [
    [1, 8, 9, 4, 3, 2, 7, 5, 6, 0], [0, 9, 5, 4, 2, 3, 8, 1], [3, 9, 5, 0, 4, 8, 2, 1], [1, 3, 4, 8, 5, 2, 0],
    [0, 5, 4, 8, 2, 3, 9, 1], [0, 3, 5, 9, 4, 8, 2, 1], [0, 3, 9, 5, 8, 4, 2, 1], [0, 2, 3, 4, 8, 5, 1],
    [0, 3, 8, 4, 2, 5, 9, 1], [2, 8, 9, 3, 5, 4, 0, 1], [0, 4, 3, 8, 9, 5, 2, 1], [0, 4, 8, 5, 3, 2, 1],
    [1, 9, 4, 2, 0, 5, 3], [2, 4, 9, 5, 3, 0, 1], [0, 4, 9, 5, 3, 2, 1], [5, 4, 1, 0, 3, 2]]


def ordered(lengths):
    """Codes handed out in order: each takes the next free value of its length."""
    code, out = 0, []
    for n in lengths:
        out.append(code >> 32 - n)
        code += 1 << 32 - n
    if code != 1 << 32:
        raise ValueError(f"code table leaves a gap: {code:#x}")
    return out


def lookup(lengths, symbols, bits):
    """next `bits` bits -> symbol << 8 | length"""
    table = np.zeros(1 << bits, np.int64)
    for n, code, symbol in zip(lengths, ordered(lengths), symbols):
        table[code << bits - n:(code + 1) << bits - n] = symbol << 8 | n
    return table


RL = np.stack([lookup(RL_LENGTH, s, 12) for s in (RL_SYMBOL, RL_SYMBOL1)])
MODES = np.stack([lookup(n, s, 6) for n, s in zip(MODE_LENGTH, MODE_SYMBOL)])
RL_CODE = np.zeros((4096, 2), np.int64)  # symbol -> code, length
for _n, _c, _s in zip(RL_LENGTH, ordered(RL_LENGTH), RL_SYMBOL):
    if _s:  # symbol 0 is the escape code
        RL_CODE[_s] = _c, _n
MODE_CODE = np.zeros((10, 2), np.int64)
for _n, _c, _s in zip(MODE_LENGTH[0], ordered(MODE_LENGTH[0]), MODE_SYMBOL[0]):
    MODE_CODE[_s] = _c, _n
SIZE = np.array([0, 0, 3, 0, 2, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0], np.int64)  # class of 16, 8, 4, 2
CBP_I_INDEX, CBP_P_INDEX =np.argsort(CBP_I), np.argsort(CBP_P)


# --- reading: `at` is a one-element array with the bit position

@njit(cache=True)
def get(b, at, n):
    v = 0
    for i in range(n):
        v = v << 1 | b[at[0] + i]
    at[0] += n
    return v


@njit(cache=True)
def ue(b, at):
    n = 0
    while not b[at[0]]:
        n += 1
        at[0] += 1
    return get(b, at, n + 1) - 1


@njit(cache=True)
def code(b, at, table, bits):
    v = 0
    for i in range(bits):
        v = v << 1 | b[at[0] + i]
    at[0] += table[v] & 255
    return table[v] >> 8


@njit(cache=True)
def skip_coefficients(b, at, rl):
    while True:
        n = code(b, at, rl, 12)
        if n & 31:
            at[0] += 1
        elif not get(b, at, 1):
            n = code(b, at, rl, 12)
            at[0] += 1
        elif not get(b, at, 1):
            n = code(b, at, rl, 12)
            at[0] += 1
        else:
            n = get(b, at, 1) << 11
            at[0] += 18
        if n >> 11 == 1:
            return


@njit(cache=True)
def read_intra_mode(b, at, before, x, y, size):
    i = (y & 12) | (x // 4 % 4)
    v = min(before[i], 9 if i % 4 == 0 else before[i + 3])
    if v == 9:
        v = 3
    if not get(b, at, 1):
        n = get(b, at, 3)
        v = n + (n >= v)
    before[i + 4] = v
    if size == 8:
        before[i + 5] = before[i + 8] = before[i + 9] = v
    return v


@njit(cache=True)
def skip_block(b, at, rl, before, x, y, mode, full, used, SUB_I):
    """One 8x8 block of an intra macroblock; mode -1: each block names its own."""
    if not full:
        m = read_intra_mode(b, at, before, x, y, 8) if mode < 0 else mode
        used[m] += 1
        if m == 2:
            ue(b, at)
        return
    n = ue(b, at)
    if n == 0:
        m = read_intra_mode(b, at, before, x, y, 8) if mode < 0 else mode
        used[m] += 1
        if m == 2:
            ue(b, at)
        skip_coefficients(b, at, rl)
        return
    flags = SUB_I[n - 1]
    used[10] += 1
    for i in range(4):
        m = read_intra_mode(b, at, before, x + i % 2 * 4, y + i // 2 * 4, 4) if mode < 0 else mode
        if m == 2:
            ue(b, at)
        if flags >> i & 1:
            skip_coefficients(b, at, rl)


@njit(cache=True)
def skip_macroblock(b, at, rl, before, x, y, own, used, CBP_I, SUB_I):
    flags = CBP_I[ue(b, at)]
    mode = -1
    if not own:
        mode = get(b, at, 3)
        if mode == 2:
            ue(b, at)
            mode = 9
    for i in range(4):
        skip_block(b, at, rl, before, x + i % 2 * 8, y + i // 2 * 8, mode, flags >> i & 1, used, SUB_I)
    mode = get(b, at, 3)
    if mode == 2:
        ue(b, at)
        ue(b, at)
        mode = 9
    skip_block(b, at, rl, before, x, y, mode, flags >> 4 & 1, used, SUB_I)
    skip_block(b, at, rl, before, x, y, mode, flags >> 5 & 1, used, SUB_I)


@njit(cache=True)
def skip_motion(b, at, w, h, mode, used, MODES):
    # Halves still to read, the next one last; each is read with everything below it. Not recursive: numba 0.68 crashes
    # when it loads a recursive function from its cache.
    waiting = np.zeros((32, 2), np.int64)
    n = 0
    while True:
        used[20 + mode] += 1
        if mode > 5:
            if mode == 8:
                h //= 2
            else:
                w //= 2
            waiting[n:n+2, 0] = w
            waiting[n:n+2, 1] = h
            n += 2
        elif mode:
            ue(b, at)
            ue(b, at)
        if not n:
            return
        n -= 1
        w, h = waiting[n]
        mode = code(b, at, MODES[SIZE[h]*4 + SIZE[w]], 6)


@njit(cache=True)
def walk(b, start_q, used, RL, MODES, CBP_I, CBP_P, SUB_I, SUB_P):
    """(end bit, quantizer, intra)."""
    at = np.zeros(1, np.int64)
    before = np.full(32, 9, np.int64)
    if get(b, at, 1):
        used[30] = get(b, at, 1)
        rl = RL[get(b, at, 1)]
        q = get(b, at, 6)
        for y in range(0, H, 16):
            for x in range(0, W, 16):
                own = get(b, at, 1)
                skip_macroblock(b, at, rl, before, x, y, own, used, CBP_I, SUB_I)
        return at[0], q, 1
    n = ue(b, at)
    q = start_q + ((n + 1) // 2 if n & 1 else -(n // 2))
    rl = RL[0]
    for y in range(0, H, 16):
        for x in range(0, W, 16):
            mode = code(b, at, MODES[0], 6)
            if mode in (6, 7):
                used[20 + mode] += 1
                skip_macroblock(b, at, rl, before, x, y, mode == 7, used, CBP_I, SUB_I)
                continue
            skip_motion(b, at, 16, 16, mode, used, MODES)
            flags = CBP_P[ue(b, at)]
            for i in range(6):
                if flags >> i & 1:
                    n = ue(b, at)
                    if n == 0:
                        used[11] += 1
                        skip_coefficients(b, at, rl)
                    else:
                        used[12] += 1
                        for j in range(4):
                            if SUB_P[n] >> j & 1:
                                skip_coefficients(b, at, rl)
    return at[0], q, 0


def bits_of(data):
    words = np.frombuffer(data[:len(data) & ~1], "<u2").astype(">u2")
    return np.concatenate([np.unpackbits(words.view(np.uint8)), np.zeros(64, np.uint8)]).astype(np.int64)


def parse(packet, q=0, used=None):
    """(length of the picture in bits, its quantizer, whether it stands alone)"""
    used = np.zeros(32, np.int64) if used is None else used
    return walk(bits_of(packet), q, used, RL, MODES, CBP_I, CBP_P, SUB_I, SUB_P)


def whole(bits):
    """Bytes a picture takes: its sound starts on the next multiple of four."""
    return (int(bits) + 31) // 32 * 4


class Mods:
    """header, packets [(picture and sound, number of sound blocks)], numbers of the pictures that stand alone."""
    def __init__(self, data):
        self.header = data[:0x30]
        if self.header[:8] != b"MODSN3\n\0" or unpack_from("<II", data, 12) != (W, H):
            raise ValueError("not a 256x192 Mods video")
        count, = unpack_from("<I", data, 8)
        self.index, keys = unpack_from("<II", data, 0x28)
        self.keys = [unpack_from("<II", data, self.index + 8*i) for i in range(keys)]
        self.tail = data[self.index + 8*keys:]
        self.packets, pos, self.places = [], self.keys[0][1], []
        self.lead = data[0x30:pos]
        for _ in range(count):
            word, = unpack_from("<I", data, pos)
            size = word >> 14
            self.places.append(pos)
            self.packets.append((data[pos+4:pos+4+size], word & 0x3FFF))
            pos += 4 + size
        if pos != self.index or any(self.places[n] != at for n, at in self.keys):
            raise ValueError("unexpected packet layout")

    def save(self):
        out, places = bytearray(self.header + self.lead), []
        for data, sounds in self.packets:
            places.append(len(out))
            out += pack("<I", len(data) << 14 | sounds) + data
        index = len(out)
        for n, _ in self.keys:
            out += pack("<II", n, places[n])
        out[0x20:0x24] = pack("<I", max(len(data) for data, _ in self.packets) + 4)
        out[0x28:0x2C] = pack("<I", index)
        return bytes(out + self.tail)

    def split(self):
        """[(picture bytes, sound bytes, quantizer, stands alone)]"""
        out, q = [], 0
        for data, _ in self.packets:
            end, q, alone = parse(data, q)
            cut = whole(end)
            out.append((data[:cut], data[cut:], int(q), bool(alone)))
        return out


# --- writing

@njit(cache=True)
def inverse4(a, b, c, d):
    p, q, r, s = a + c, a - c, b + (d >> 1), (b >> 1) - d
    return p + r, q + s, q - s, p - r


@njit(cache=True)
def inverse8(r):
    t0, t1, t2, t3 = inverse4(r[0], r[2], r[4], r[6])
    e = r[7] + r[1] - r[3] - (r[3] >> 1)
    f = r[7] - r[1] + r[5] + (r[5] >> 1)
    g = r[5] - r[3] - r[7] - (r[7] >> 1)
    h = r[5] + r[3] + r[1] + (r[1] >> 1)
    x3, x2, x1, x0 = g + (h >> 2), e + (f >> 2), (e >> 2) - f, h - (g >> 2)
    r[0], r[1], r[2], r[3] = t0 + x0, t1 + x1, t2 + x2, t3 + x3
    r[4], r[5], r[6], r[7] = t3 - x3, t2 - x2, t1 - x1, t0 - x0


def _forward():
    basis = np.zeros((8, 8))
    for k in range(8):
        r = np.zeros(8, np.int64)
        r[k] = 1 << 20
        inverse8(r)
        basis[:, k] = r / (1 << 20)
    return np.linalg.inv(basis)


FORWARD = _forward()


@njit(cache=True)
def put(out, at, value, n):
    for i in range(n):
        out[at[0] + i] = value >> (n - 1 - i) & 1
    at[0] += n


@njit(cache=True)
def put_ue(out, at, v):
    v += 1
    n = 0
    while v >> n:
        n += 1
    put(out, at, v, 2*n - 1)


@njit(cache=True)
def put_se(out, at, v):
    put_ue(out, at, 2*v - 1 if v > 0 else -2*v)


@njit(cache=True)
def quantize(residual, q8, dead, FORWARD, ZIGZAG, levels):
    """8x8 residual -> levels in scan order; returns how many are not zero."""
    half, c = np.zeros((8, 8)), np.zeros((8, 8))
    for a in range(8):  # FORWARD @ residual @ FORWARD.T, which numba cannot do without scipy
        for b in range(8):
            for k in range(8):
                half[a, b] += FORWARD[a, k] * residual[k, b]
    for a in range(8):
        for b in range(8):
            for k in range(8):
                c[a, b] += half[a, k] * FORWARD[b, k]
    n = 0
    for i in range(64):
        z = ZIGZAG[i]
        v = 64 * c[z % 8, z // 8] / q8[i]  # the decoder turns the block over
        a = int(abs(v) + dead)
        levels[i] = min(a, 2000) * (1 if v > 0 else -1)
        n += a > 0
    return n


@njit(cache=True)
def add(plane, x, y, levels, q8, ZIGZAG):
    m = np.zeros((8, 8), np.int64)
    for i in range(64):
        if levels[i]:
            m[ZIGZAG[i] // 8, ZIGZAG[i] % 8] = levels[i] * q8[i]
    m[0, 0] += 32
    for r in range(8):
        inverse8(m[r])
    m = m.T.copy()
    for r in range(8):
        inverse8(m[r])
        for c in range(8):
            plane[y+r, x+c] = min(255, max(0, plane[y+r, x+c] + (m[r, c] >> 6)))


@njit(cache=True)
def put_levels(out, at, levels, RL_CODE, GROW):
    last = 63
    while not levels[last]:
        last -= 1
    run = 0
    for i in range(last + 1):
        v = levels[i]
        if not v:
            run += 1
            continue
        end, a, minus = int(i == last), abs(v), int(v < 0)
        code_, n = RL_CODE[end << 11 | run << 5 | a if a < 32 else 0]  # entry 0 is empty
        small = a - GROW[end, run]
        if n:
            put(out, at, code_, n)
            put(out, at, minus, 1)
        elif 0 < small < 32 and RL_CODE[end << 11 | run << 5 | small][1]:
            put(out, at, 3, 7)  # the escape code
            put(out, at, 0, 1)
            code_, n = RL_CODE[end << 11 | run << 5 | small]
            put(out, at, code_, n)
            put(out, at, minus, 1)
        else:
            put(out, at, 3, 7)
            put(out, at, 3, 2)
            put(out, at, end, 1)
            put(out, at, run, 6)
            put(out, at, v & 0xFFF, 12)
        run = 0


@njit(cache=True)
def predict(plane, x, y, mode, block):
    """vertical 0, horizontal 1, flat 3; as the decoder does at the edges of the picture"""
    if mode == 0:
        for r in range(8):
            for c in range(8):
                block[r, c] = plane[max(y-1, 0), x+c]
    elif mode == 1:
        for r in range(8):
            for c in range(8):
                block[r, c] = plane[y+r, max(x-1, 0)]
    else:
        left = top = 0
        for i in range(8):
            left += plane[y+i, x-1] if x else 0
            top += plane[y-1, x+i] if y else 0
        if x and y:
            block[:] = ((left + top)*2 // 16 + 1) // 2
        elif x or y:
            block[:] = ((left + top)*2 // 8 + 1) // 2
        else:
            block[:] = 128


@njit(cache=True)
def best_mode(source, plane, x, y, block, trial, guess):
    best, mode = 1 << 40, 3
    for m in (3, 0, 1):
        if m == 0 and y == 0 or m == 1 and x == 0:
            continue
        predict(plane, x, y, m, trial)
        cost = 0 if m == guess else 24
        for r in range(8):
            for c in range(8):
                cost += abs(source[y+r, x+c] - trial[r, c])
        if cost < best:
            best, mode = cost, m
            block[:] = trial
    return mode, best


@njit(cache=True)
def write_intra(out, at, src, rec, x, y, q8, dead, tables):
    """A macroblock with a mode for each 8x8 block. The caller wrote what announces it."""
    FORWARD, ZIGZAG, RL_CODE, GROW, INDEX = tables
    before = np.full(24, 9, np.int64)
    levels = np.zeros((6, 64), np.int64)
    modes, guesses = np.zeros(4, np.int64), np.zeros(4, np.int64)
    block, trial = np.zeros((8, 8), np.int64), np.zeros((8, 8), np.int64)
    flags = 0
    for i in range(4):
        bx, by = x + i % 2 * 8, y + i // 2 * 8
        k = (by & 12) | (bx // 4 % 4)
        g = min(before[k], 9 if k % 4 == 0 else before[k + 3])
        guesses[i] = 3 if g == 9 else g
        modes[i], _ = best_mode(src[0], rec[0], bx, by, block, trial, guesses[i])
        before[k+4] = before[k+5] = before[k+8] = before[k+9] = modes[i]
        if quantize(src[0][by:by+8, bx:bx+8] - block, q8, dead, FORWARD, ZIGZAG, levels[i]):
            flags |= 1 << i
        rec[0][by:by+8, bx:bx+8] = block
        if flags >> i & 1:
            add(rec[0], bx, by, levels[i], q8, ZIGZAG)
    cx, cy = x // 2, y // 2
    best, chroma = 1 << 40, 3
    for m in (3, 0, 1):
        if m == 0 and y == 0 or m == 1 and x == 0:
            continue
        cost = 0
        for p in (1, 2):
            predict(rec[p], cx, cy, m, trial)
            cost += np.abs(src[p][cy:cy+8, cx:cx+8] - trial).sum()
        if cost < best:
            best, chroma = cost, m
    for i, p in ((4, 2), (5, 1)):  # the third plane comes first
        predict(rec[p], cx, cy, chroma, block)
        if quantize(src[p][cy:cy+8, cx:cx+8] - block, q8, dead, FORWARD, ZIGZAG, levels[i]):
            flags |= 1 << i
        rec[p][cy:cy+8, cx:cx+8] = block
        if flags >> i & 1:
            add(rec[p], cx, cy, levels[i], q8, ZIGZAG)
    put_ue(out, at, INDEX[flags])
    for i in range(6):
        if i == 4:
            put(out, at, chroma, 3)
        if flags >> i & 1:
            put_ue(out, at, 0)
        if i < 4:
            if modes[i] == guesses[i]:
                put(out, at, 1, 1)
            else:
                put(out, at, modes[i] - (modes[i] > guesses[i]), 4)
        if flags >> i & 1:
            put_levels(out, at, levels[i], RL_CODE, GROW)


@njit(cache=True)
def fetch(plane, x, y, vx, vy, n, out):
    """n x n pixels at half-pixel vector (vx, vy), rounded like the decoder; False outside the picture"""
    h, w = plane.shape
    sx, sy = x + (vx >> 1), y + (vy >> 1)
    if sx < 0 or sy < 0 or sx + n + (vx & 1) > w or sy + n + (vy & 1) > h:
        return False
    if not (vx | vy) & 1:
        out[:n, :n] = plane[sy:sy+n, sx:sx+n]
        return True
    for r in range(n):
        for c in range(n):
            a = plane[sy+r, sx+c] >> 1
            if not vy & 1:
                out[r, c] = a + (plane[sy+r, sx+c+1] >> 1)
            elif not vx & 1:
                out[r, c] = a + (plane[sy+r+1, sx+c] >> 1)
            else:
                out[r, c] = (a + (plane[sy+r, sx+c+1] >> 1) >> 1) + ((plane[sy+r+1, sx+c] >> 1) + (plane[sy+r+1, sx+c+1] >> 1) >> 1)
    return True


@njit(cache=True)
def search(src, old, x, y, px, py, trial):
    """Best vector of a 16x16 block: near no motion and near the predicted one, then downhill, then half pixels."""
    def cost(vx, vy):
        if not fetch(old, x, y, vx, vy, 16, trial):
            return 1 << 40
        return np.abs(src[y:y+16, x:x+16] - trial).sum() + 6*(abs(vx - px) + abs(vy - py)) + (0 if vx == px and vy == py else 16)
    best, bx, by = cost(px, py), px, py
    c = cost(0, 0)
    if c < best:
        best, bx, by = c, 0, 0
    for step in (16, 8, 4, 2, 1):
        moved = True
        rounds = 0
        while moved and rounds < 6:
            moved = False
            rounds += 1
            for dx, dy in ((step, 0), (-step, 0), (0, step), (0, -step), (step, step), (-step, -step), (step, -step), (-step, step)):
                c = cost(bx + dx, by + dy)
                if c < best:
                    best, bx, by, moved = c, bx + dx, by + dy, True
    return bx, by, best


@njit(cache=True)
def middle(a, b, c):
    return max(min(a, b), min(max(a, b), c))


@njit(cache=True)
def picture(out, src, rec, old, alone, q, delta, q8, tables, CBP_P_INDEX, MODE_CODE):
    """Write one picture into `out` (one byte per bit) and rebuild it in rec like the decoder; returns the length."""
    FORWARD, ZIGZAG, RL_CODE, GROW, _ = tables
    at = np.zeros(1, np.int64)
    if alone:
        put(out, at, 0b100, 3)
        put(out, at, q, 6)
        for y in range(0, H, 16):
            for x in range(0, W, 16):
                put(out, at, 1, 1)
                write_intra(out, at, src, rec, x, y, q8, 0.4, tables)
        return at[0]
    put(out, at, 0, 1)
    put_se(out, at, delta)
    vectors = np.zeros((W // 16 + 3, 2), np.int64)
    trial, half = np.zeros((16, 16), np.int64), np.zeros((8, 8), np.int64)
    block, t8 = np.zeros((8, 8), np.int64), np.zeros((8, 8), np.int64)
    levels = np.zeros((6, 64), np.int64)
    for y in range(0, H, 16):
        for x in range(0, W, 16):
            k = x // 16
            px = middle(vectors[k+1, 0], vectors[k+2, 0], vectors[k+3, 0])
            py = middle(vectors[k+1, 1], vectors[k+2, 1], vectors[k+3, 1])
            vectors[k+2] = 0
            vx, vy, cost = search(src[0], old[0], x, y, px, py, trial)
            if cost > 1200:  # would a picture of its own be cheaper? flat and simple prediction from the source is a fair guess
                own = 0
                for i in range(4):
                    own += best_mode(src[0], src[0], x + i % 2 * 8, y + i // 2 * 8, block, t8, 3)[1]
                if own + 300 < cost:
                    code_, n = MODE_CODE[7]
                    put(out, at, code_, n)
                    write_intra(out, at, src, rec, x, y, q8, 0.33, tables)
                    continue
            vectors[k+2, 0], vectors[k+2, 1] = vx, vy
            mode = 0 if vx == px and vy == py else 1
            code_, n = MODE_CODE[mode]
            put(out, at, code_, n)
            if mode:
                put_se(out, at, vx - px)
                put_se(out, at, vy - py)
            fetch(old[0], x, y, vx, vy, 16, trial)
            rec[0][y:y+16, x:x+16] = trial
            for p in (1, 2):
                fetch(old[p], x // 2, y // 2, vx >> 1, vy >> 1, 8, half)
                rec[p][y//2:y//2+8, x//2:x//2+8] = half
            flags = 0
            for i in range(6):
                p = 0 if i < 4 else 2 if i == 4 else 1
                bx, by = (x + i % 2 * 8, y + i // 2 * 8) if i < 4 else (x // 2, y // 2)
                if quantize(src[p][by:by+8, bx:bx+8] - rec[p][by:by+8, bx:bx+8], q8, 0.3, FORWARD, ZIGZAG, levels[i]):
                    flags |= 1 << i
                    add(rec[p], bx, by, levels[i], q8, ZIGZAG)
            put_ue(out, at, CBP_P_INDEX[flags])
            for i in range(6):
                if flags >> i & 1:
                    put_ue(out, at, 0)
                    put_levels(out, at, levels[i], RL_CODE, GROW)
    return at[0]


def encode(frames, alone, limits, q=30, highest=52):
    """Pictures for frames [(luma, second plane, third plane)]: the finest quantizer from q up whose picture fits its limit
    in bytes. Returns [(bytes, quantizer)] and the pictures as the console will show them."""
    tables = (FORWARD, ZIGZAG, RL_CODE, GROW, CBP_I_INDEX)
    out, shown, old, last = [], [], None, 0
    for n, (frame, limit) in enumerate(zip(frames, limits)):
        src = tuple(np.ascontiguousarray(p, np.int64) for p in frame)
        level = q
        while True:
            rec = tuple(np.zeros_like(p) for p in src)
            bits = np.zeros(W*H*24, np.uint8)
            q8 = Q8[level % 6] << level // 6 - 2
            size = picture(bits, src, rec, old if old else rec, n in alone, level, level - last, q8, tables, CBP_P_INDEX, MODE_CODE)
            size = whole(size)
            if size <= limit:
                break
            level += max(1, int(4*np.log2(size / limit)))
            if level > highest:
                raise ValueError(f"picture {n} needs {size} bytes at the coarsest quantizer, room for {limit}")
        words = np.packbits(bits[:size*8]).view(">u2").astype("<u2")
        out.append((words.tobytes(), level))
        shown.append(tuple(p.astype(np.uint8) for p in rec))
        old, last = rec, level
    return out, shown


def main(argv):
    video = Mods(Path(argv[0]).read_bytes())
    if video.save() != Path(argv[0]).read_bytes():
        print("NOT rebuilt byte for byte")
    print(len(video.packets), "pictures, largest packet", max(len(d) for d, _ in video.packets), "header", video.header[0x18:].hex(" "))
    used, q = np.zeros(32, np.int64), 0
    for n, (data, sounds) in enumerate(video.packets):
        end, q, alone = parse(data, q, used)
        cut = whole(end)
        if "-v" in argv or alone:
            print(n, "alone" if alone else "     ", "q", q, "picture", cut, "sound", len(data) - cut, "in", sounds, "blocks")
    print("tools used:", used.tolist())


if __name__ == "__main__":
    main(sys.argv[1:])
