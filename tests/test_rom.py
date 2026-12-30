"""The dump in rom/ is the one every address and offset in this repo was measured on."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import check_rom

ROM = ROOT / "rom" / "dengeki_sp.nds"


@pytest.mark.skipif(not ROM.is_file(), reason="needs the dump in rom/")
def test_dump_matches_rom_sha1():
    check_rom.check()


@pytest.mark.skipif(not ROM.is_file(), reason="needs the dump in rom/")
def test_header_is_the_special_edition():
    with open(ROM, "rb") as f:
        head = f.read(16)
    assert head[:12] == b"DENGEKIRPGSP"
    assert head[12:16] == b"TPGJ"


def test_wrong_dump_is_refused(tmp_path):
    listing = tmp_path / "rom.sha1"
    listing.write_text("0" * 40 + "  tests/test_rom.py\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        check_rom.check(listing)
