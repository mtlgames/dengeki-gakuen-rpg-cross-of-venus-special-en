"""Special-specific insertion and window checks. No emulator required."""
from collections import Counter
from pathlib import Path
from struct import unpack_from
import sys

from ndspy import codeCompression
import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import english
import marker


def test_marker_coverage():
    seen = Counter()
    limits = marker.windows()
    for row in english.rows():
        group = marker.group(row)
        if row["kind"] == "data":
            assert group is None, row["id"]
            continue
        seen[group] += 1
        if group is None or group == "banner":
            continue
        text = marker.visible(marker.marker(row, group, *limits[group]))
        marker.measure(group, text, limits)
        width = limits[group][0]
        assert max(map(len, text.split("\n"))) == width, row["id"]
    assert seen.pop(None) == 854
    assert seen.pop("banner") == 6
    assert set(seen) == set(limits)
    assert sum(seen.values()) == 13095
    assert seen["scene-title"] == 149 and seen["boss-rush"] == 18


def test_joined_fields_and_arrow():
    limits = marker.windows()
    for group, text in [
        ("card-join", "x"*9 + "\nlabel"),
        ("purchase", ">>\nBuy?"),
        ("dialogue", "x\ny\n" + "z"*35),
        ("dialogue", marker.visible("%NAME%" + "a"*27)),
        ("shop-name", "One\nTwo"),
        ("bet-suffix", "x"*16),
    ]:
        with pytest.raises(ValueError):
            marker.measure(group, text, limits)


@pytest.mark.skipif(not english.SOURCE.is_file(), reason="requires the Japanese ROM")
def test_special_autoload():
    with english.SOURCE.open("rb") as cart:
        header = cart.read(0x40)
        cart.seek(unpack_from("<I", header, 0x20)[0])
        original = codeCompression.decompress(cart.read(unpack_from("<I", header, 0x2C)[0]))
    arm = bytearray(original)
    edits = [(row, row["id"].encode()) for row in english.rows()
             if row["id"].startswith("A") and row["kind"] == "text"]
    english.resident(arm, edits)
    start, end, data, bss, bss_end, blz = unpack_from("<6I", arm, 0xB88)
    assert (data, bss, bss_end, blz) == (0x20D6400, 0x20D6400, 0x21251A0, 0)
    assert end == 0x2000000 + len(arm) == start + 36
    assert arm[-36:-12] == original[-24:]
    dest, size, zero = unpack_from("<3I", arm, len(arm)-12)
    assert (dest, size % 32, zero) == (0x2127160, 0, 0)
    assert unpack_from("<I", arm, 0x57F0)[0] == dest + size
    assert unpack_from("<I", arm, 0x455AC)[0] == 0xE3A05805
    for row, text in edits:
        address, = unpack_from("<I", arm, int(row["ref"], 0) - 0x2000000)
        assert dest <= address < dest + size
        assert arm.startswith(text + b"\0", len(original) - 24 + address - dest)
