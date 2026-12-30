"""Dengeki's .pack directory and type 2 LZSS streams (docs/re/rom_map.md)."""
from struct import pack, unpack_from


def _pad(data, alignment):
    # The writer always advances to the NEXT boundary, even if already aligned.
    data.extend(b"\xff" * (alignment - len(data) % alignment))


def _alignments(data, end):
    """All strict boundaries consistent with the padding after end."""
    return {a for a in (32, 512) if data[end:] == b"\xff" * (a - end % a)}


def decompress(src, size, alignment=32):
    """Decode one stored member, including the EOF token and alignment check."""
    data, possible = _decode(src, size)
    if alignment not in possible:
        raise ValueError("bad LZSS padding")
    return data


def _decode(src, size):
    if not src or src[0] >> 4 != 8:
        raise ValueError("bad LZSS tag")
    flags, mask, pos = src[0], 8, 1
    out = bytearray()
    while True:
        if not mask:
            flags, mask = src[pos], 128
            pos += 1
        if flags & mask:
            out.append(src[pos])
            pos += 1
        else:
            token = src[pos] | src[pos + 1] << 8
            pos += 2
            if token == 0xffff:
                break
            length = 2 + (token >> 12)
            distance = 4096 - (token & 4095)
            if distance > len(out):
                raise ValueError("LZSS reference precedes output")
            # Overlapping copies repeat the bytes already decoded.
            start = len(out) - distance
            chunk = out[start:start + length]
            if distance < length:
                chunk = (chunk * ((length + distance - 1) // distance))[:length]
            out.extend(chunk)
        if len(out) > size:
            raise ValueError("LZSS output exceeds declared size")
        mask >>= 1
    possible = _alignments(src, pos)
    if len(out) != size or not possible:
        raise ValueError(f"bad LZSS size or padding ({len(out)}/{size}, {len(src)-pos} pad)")
    return bytes(out), possible


def compress(data, alignment=32):
    """Greedy longest match, with the nearest source winning ties."""
    out = bytearray(b"\x80")
    flag, mask, pos = 0, 8, 0
    while True:
        if not mask:
            flag, mask = len(out), 128
            out.append(0)
        if pos == len(data):
            out.extend(b"\xff\xff")
            _pad(out, alignment)
            return bytes(out)
        limit = min(17, len(data) - pos)
        left = max(0, pos - 4096)
        length = 1
        # rfind's end is exclusive. Allow matches starting at pos-1 to overlap.
        end = pos
        while length < limit:
            candidate = data.rfind(data[pos:pos + length + 1], left, end + length)
            if candidate < 0:
                break
            end = candidate
            length += 1
            while length < limit and data[end + length] == data[pos + length]:
                length += 1
        if length == 1:
            out[flag] |= mask
            out.append(data[pos])
        else:
            distance = pos - end
            if distance == 1 and length == 17:  # 0xffff is EOF
                length = 16
            token = ((length - 2) << 12) | (4096 - distance)
            out.append(token & 255)
            out.append(token >> 8)
        mask >>= 1
        pos += length


def unpack_archive(data):
    """Read ordered (filename, decompressed bytes) pairs for extraction."""
    return read_archive(data)[0]


def read_archive(data):
    """Return entries and the alignment to pass to pack_archive after edits."""
    magic, count, start = unpack_from(">III", data)
    if magic or start > len(data):
        raise ValueError("invalid pack header")
    entries = []
    possible = {32, 512}
    cursor, offset = 12, start
    for _ in range(count):
        length, = unpack_from("<H", data, cursor)
        cursor += 2
        name = data[cursor:cursor + length].decode("ascii")
        cursor += length
        flags, kind, stored, size = unpack_from("<HIII", data, cursor)
        cursor += 14
        if flags or kind != 2:
            raise ValueError(f"{name}: unsupported pack flags or compression")
        try:
            payload, alignments = _decode(data[offset:offset + stored], size)
        except (IndexError, ValueError) as exc:
            raise ValueError(f"{name}: {exc}") from exc
        entries.append((name, payload))
        possible &= alignments
        offset += stored
    possible &= _alignments(data[:start], cursor)
    if offset != len(data) or not possible:
        raise ValueError("invalid pack layout")
    # If every boundary coincides the two encodings are identical.
    return entries, max(possible)


def pack_archive(entries, alignment):
    if alignment not in (32, 512):
        raise ValueError("unsupported pack alignment")
    directory = bytearray(12)
    payload = bytearray()
    for name, data in entries:
        encoded = name.encode("ascii")
        stored = compress(data, alignment)
        directory.extend(pack("<H", len(encoded)))
        directory.extend(encoded)
        directory.extend(pack("<HIII", 0, 2, len(stored), len(data)))
        payload.extend(stored)
    _pad(directory, alignment)
    directory[:12] = pack(">III", 0, len(entries), len(directory))
    return bytes(directory + payload)
