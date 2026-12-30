"""Unit tests for tools/debug/save.py (Special TPGJ save CRC and bit-stream packing)."""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "debug"))
import save  # noqa: E402


def _make_blank_dsv() -> bytearray:
    buf = bytearray(32768 + 122)
    raw = bytearray(save.SLOT_SIZE)
    words = [0] * 400
    info = {
        "slot": 1,
        "magic": save.MAGIC,
        "valid": 1,
        "rtc": 0,
        "name_codes": [1, 2, 3, 4, 5],
        "level": 1,
        "chapter": 0,
        "map_id": 0,
        "area_id": 0,
        "clear_game_hdr": 0,
        "save_chapter": 0,
        "play_time": 10,
    }
    slot = save.repack_slot(raw, words, info)
    pri, bak = save.SLOT_OFFSETS[1]
    buf[pri : pri + save.SLOT_SIZE] = slot
    buf[bak : bak + save.SLOT_SIZE] = slot
    return buf


def test_save_crc_and_edit_roundtrip(tmp_path):
    src = tmp_path / "base.dsv"
    dst = tmp_path / "edited.dsv"
    src.write_bytes(_make_blank_dsv())

    rc = save.main([
        "edit", str(src), "--out", str(dst), "--slot", "1",
        "--money", "999999", "--coins", "9999", "--level", "50",
        "--items", "99", "--max-stats", "--unlock-all", "--cards-all",
        "--party-all", "--difficulty", "3", "--play-time", "359999",
    ])
    assert rc == 0

    buf = dst.read_bytes()
    pri, bak = save.SLOT_OFFSETS[1]
    assert buf[pri : pri + save.SLOT_SIZE] == buf[bak : bak + save.SLOT_SIZE]
    raw, words, info = save.unpack_slot(buf, 1)
    assert info["magic"] == b"1PSD"
    assert save.verify_slot_crc(raw) == (True, True)
    assert info["level"] == 50
    assert info["play_time"] == 359999
    assert save.read_bits(words, save.BIT_MONEY, 32) == 999999
    assert save.read_bits(words, save.BIT_GOLD, 16) == 9999
    assert save.read_bits(words, save.BIT_GAME_LEVEL, 2) == 3
    assert save.read_bits(words, save.BIT_CHARA_STATUS, 14) == 9999
    assert save.read_bits(words, save.BIT_CHARA_STATUS + 96, 7) == 50
    assert sum(save.read_bits(words, save.BIT_ITEMS + i * 7, 7) for i in range(save.NUM_ITEMS)) == 34 * 99
    assert words[save.W_GET_SCENE] == 0xFFFFFFFF
