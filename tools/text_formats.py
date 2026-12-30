"""Byte-oriented readers and writers for the three packed text formats.

Keep string indices stable. The extractor decides which entries are translatable.
"""
from dataclasses import dataclass
from struct import pack, unpack_from


@dataclass
class ScriptClass:
    name: bytes
    strings: list[bytes]
    code: bytes


def read_ifb(data):
    count, = unpack_from(">H", data)
    pos = 2
    classes = []
    for _ in range(count):
        length, = unpack_from(">H", data, pos)
        pos += 2
        name = data[pos:pos + length]
        pos += length
        size, flags, n = unpack_from(">IIH", data, pos)
        end = pos + 4 + size
        pos += 10
        if flags or end > len(data):
            raise ValueError(f"invalid IFB class header for {name!r}")
        strings = []
        for _ in range(n):
            length, = unpack_from(">H", data, pos)
            pos += 2
            strings.append(data[pos:pos + length])
            pos += length
        if pos > end:
            raise ValueError(f"IFB pool exceeds class {name!r}")
        classes.append(ScriptClass(name, strings, data[pos:end]))
        pos = end
    if pos != len(data):
        raise ValueError("trailing IFB data")
    return classes


def write_ifb(classes):
    out = bytearray(pack(">H", len(classes)))
    for cls in classes:
        out.extend(pack(">H", len(cls.name)))
        out.extend(cls.name)
        body = bytearray(pack(">IH", 0, len(cls.strings)))
        for value in cls.strings:
            if len(value) > 65535:
                raise ValueError(f"IFB constant in {cls.name!r} exceeds 65535 bytes")
            body.extend(pack(">H", len(value)))
            body.extend(value)
        out.extend(pack(">I", len(body) + len(cls.code)))
        out.extend(body)
        out.extend(cls.code)
    return bytes(out)


def read_moji(data):
    magic, count = unpack_from("<4sI", data)
    pos = 8 + 4 * count
    if magic != b"MOJI" or pos > len(data):
        raise ValueError("bad MOJI header")
    strings = []
    for offset in unpack_from(f"<{count}I", data, 8):
        if offset != pos:
            raise ValueError(f"unexpected MOJI offset {offset}, expected {pos}")
        end = data.index(0, pos)
        strings.append(data[pos:end])
        pos = end + 1
    if pos != len(data):
        raise ValueError("trailing MOJI data")
    return strings


def write_moji(strings):
    directory = bytearray(pack("<4sI", b"MOJI", len(strings)))
    start = 8 + 4 * len(strings)
    pool = bytearray()
    for value in strings:
        if b"\0" in value:
            raise ValueError("embedded NUL in MOJI string")
        directory.extend(pack("<I", start + len(pool)))
        pool.extend(value)
        pool.append(0)
    return bytes(directory + pool)


def read_battle(data):
    """Only Item.str and name.str use this text layout with clean NUL padding."""
    count, = unpack_from("<H", data)
    if len(data) != 2 + 34 * count:
        raise ValueError("bad battle table size")
    rows = []
    for pos in range(2, len(data), 34):
        key, field = unpack_from("<H32s", data, pos)
        value, nul, padding = field.partition(b"\0")
        if not nul or any(padding):
            raise ValueError(f"bad padding in battle string {key}")
        rows.append((key, value))
    return rows


def write_battle(rows):
    out = bytearray(pack("<H", len(rows)))
    for key, value in rows:
        if len(value) > 31 or b"\0" in value:
            raise ValueError(f"battle string {key} must fit 31 bytes and contain no NUL")
        out.extend(pack("<H32s", key, value))
    return bytes(out)
