"""Full no-edit rebuild plus small independent fixtures for builds without a dump."""
from pathlib import Path
from struct import pack_into, unpack_from
import sys

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import build
import pack
import text_formats as formats


@pytest.mark.slow
@pytest.mark.skipif(not build.SOURCE.is_file(), reason="requires the Japanese ROM")
def test_identity():
    assert build.identity() == build.SOURCE.read_bytes()


@pytest.mark.parametrize("plain,stream", [
    (b"", "80 ff ff"),
    (b"ABCD", "8f 41 42 43 44 00 ff ff"),
    (b"A" * 18, "8a 41 ff ef 41 ff ff"),
    (b"AB" * 9, "8c 41 42 fe ef ff ff"),
    (b"AB1AB2AB", "8e 41 42 31 fd 0f 80 32 fd 0f ff ff"),
])
def test_lzss_vectors(plain, stream):
    stored = bytes.fromhex(stream).ljust(32, b"\xff")
    assert pack.compress(plain) == stored
    assert pack.decompress(stored, len(plain)) == plain


@pytest.mark.parametrize("alignment, literals", [(32, 26), (512, 452)])
def test_pack_alignment(alignment, literals):
    # No repeated byte pairs. Directory and stream (flags + literals + EOF)
    # both end exactly on a boundary, requiring a full block of padding.
    data = b"".join(bytes((0, i)) for i in range(1, literals // 2 + 1))
    entries = [("x" * (alignment - 28), data)]
    archive = pack.pack_archive(entries, alignment)
    assert unpack_from(">III", archive) == (0, 1, alignment * 2)
    assert len(archive) == alignment * 4
    assert pack.unpack_archive(archive) == entries


@pytest.mark.parametrize("alignment", [32, 512])
def test_pack_resize(alignment):
    entries = [("first", b"abc"), ("last", b"")]
    unpacked, detected = pack.read_archive(pack.pack_archive(entries, alignment))
    assert detected == alignment
    unpacked[0] = ("first", bytes(range(256)) * 10)
    assert pack.read_archive(pack.pack_archive(unpacked, detected)) == (unpacked, alignment)


def test_member_padding_resolves_ambiguous_directory():
    # Directory ends at 480 and pads to 512 under either rule.
    entries = [("x" * 452, b"abc")]
    assert pack.read_archive(pack.pack_archive(entries, 32)) == (entries, 32)
    assert pack.read_archive(pack.pack_archive(entries, 512)) == (entries, 512)


def test_reject_inconsistent_padding():
    entries = [("file", b"abc")]
    directory = bytearray(pack.pack_archive(entries, 512)[:512])
    member = pack.compress(b"abc", 32)
    pack_into("<I", directory, 24, len(member))
    with pytest.raises(ValueError, match="layout"):
        pack.read_archive(bytes(directory) + member)


def test_invalid_reference():
    with pytest.raises(ValueError, match="precedes"):
        pack.decompress(bytes.fromhex("80 ff 0f ff ff"), 2)


def test_ifb_resize():
    classes = [formats.ScriptClass(b"A", [b"x", b""], b"\x00\x01"),
               formats.ScriptClass(b"B", [b"y"], b"\xff")]
    original = formats.write_ifb(classes)
    edited = formats.read_ifb(original)
    edited[0].strings[0] = b"longer"
    rebuilt = formats.write_ifb(edited)
    assert unpack_from(">I", rebuilt, 5) == (18,)
    assert rebuilt[27:] == original[22:]
    assert formats.read_ifb(rebuilt) == edited


def test_moji_resize():
    strings = formats.read_moji(formats.write_moji([b"x", b"", b"y"]))
    strings[0] = b"longer"
    rebuilt = formats.write_moji(strings)
    assert unpack_from("<3I", rebuilt, 8) == (20, 27, 28)
    assert formats.read_moji(rebuilt) == strings
    with pytest.raises(ValueError):
        formats.write_moji([b"x\0y"])


def test_battle_field_limits():
    rows = [(17, b"x" * 31), (9, b"")]
    encoded = formats.write_battle(rows)
    assert len(encoded) == 70 and encoded[35] == 0
    assert formats.read_battle(encoded) == rows
    with pytest.raises(ValueError):
        formats.write_battle([(17, b"x" * 32)])
