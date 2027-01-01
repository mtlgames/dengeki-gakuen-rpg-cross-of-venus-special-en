"""English wrapping rules and the picture codec, on made-up data: no cart needed."""
from pathlib import Path
import struct
import sys

import numpy as np
import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import entext
import gfx


def test_wrap_keeps_words_and_limits():
    text = "It would seem the collapse of the worlds has already begun in earnest."
    lines = entext.wrap("dialogue", text)
    lines = lines if isinstance(lines, list) else lines.split("\n")
    assert " ".join(line.strip() for line in lines) == text
    assert all(len(line) <= entext.cap("dialogue", i) for i, line in enumerate(lines))


def test_plain_shows_ruby_and_line_breaks():
    assert " / " in entext.plain("一<BR>二")
    assert "<SE0>" not in entext.plain("<SE0>一")


def iba(frames, fmt=3, colours=16):
    """A picture built through the writer from plain index arrays."""
    pic = gfx.Iba.__new__(gfx.Iba)
    pic.fmt, pic.bpp, pic.colours = fmt, gfx.BPP[fmt], colours
    pic.first = 0 if fmt in (gfx.A3I5, gfx.A5I3) else 1
    pic.labels, pic.nlabels = b"", 0
    pic.pals = [b"".join(struct.pack("<H", i*1057 & 0x7fff) for i in range(colours))]
    pic.frames = frames
    pic.heads = [struct.pack("<HHBBBB", 0, 0, 0, 1, f.shape[1]//8, f.shape[0]//8) + bytes(16) for f in frames]
    return pic


@pytest.mark.parametrize("fmt,colours,top", [(3, 16, 16), (4, 256, 256), (2, 4, 4)])
def test_iba_roundtrip(fmt, colours, top):
    rng = np.random.default_rng(1)
    noise = rng.integers(0, top, (96, 152), np.uint8)
    noise[:32, 64:] = 0
    mirrored = noise[:, ::-1].copy()
    back = gfx.Iba(iba([noise, mirrored], fmt, colours).save())
    for i, want in enumerate((noise, mirrored)):
        assert np.array_equal(back.frames[i], want)


def test_mirrored_tiles_are_stored_once():
    tile = np.arange(64, dtype=np.uint8).reshape(8, 8) % 15 + 1
    pic = iba([np.hstack([tile, tile[:, ::-1]]), np.hstack([tile[::-1], tile])])
    pic.save()
    assert pic.new_size == 32  # one 4bpp tile


def test_status_bar_labels_stay_put_between_screens():
    """L/R swaps these pictures in the field: a label in another place on one of them visibly jumps."""
    boxes = {}
    for path in (Path(__file__).resolve().parents[1] / "gfx").glob("*.tsv"):
        for line in path.read_text("utf-8").splitlines():
            row = line.split("\t")
            if row[0].startswith("Main_System/mn09_0") and len(row) == 7 and row[5] in ("Money", "yen", "Coins", "Play Time"):
                boxes.setdefault(row[0], {})[row[5]] = row[6]
    assert len(boxes) == 3
    first = boxes["Main_System/mn09_01base.iba"]
    assert len(first) == 4
    assert all(labels == first for labels in boxes.values()), boxes


def test_set_rgba_keeps_untouched_pixels():
    frame = np.arange(64, dtype=np.uint8).reshape(8, 8) % 16
    pic = iba([frame.copy()])
    image = pic.rgba(0)
    image[0, 1] = (0, 0, 0, 0)
    pic.set_rgba(0, image)
    assert pic.frames[0][0, 1] == 0
    assert np.array_equal(pic.frames[0][1:], frame[1:])
    with pytest.raises(ValueError):
        pic.set_rgba(0, image[:4])
