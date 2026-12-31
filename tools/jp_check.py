"""Release checks for leftover Japanese and debug-tool absence on build/dengeki_sp_en.nds.

    python -X utf8 tools/jp_check.py                # leftover Japanese check (arm9, banner, all unpacked packs)
    python -X utf8 tools/jp_check.py --debug-off    # verify no debug hooks/patches or stray bytes in the built cart
"""
from __future__ import annotations

import argparse
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from build import OUTPUT, SOURCE
import english
import entext
import narrow
import pack
from skill import SCRIPTS
import text_formats as fmt

PY = [sys.executable, "-X", "utf8"]
JP = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")
ARM9_BASE = 0x02000000
RESIDENT_RAM = 0x02127160
RESIDENT_FILE_OFF = 0xDD860  # 0x020DD860 - 0x02000000 (see tools/english.py:resident)


def strip_narrow(raw: bytes, ncodes: set[bytes]) -> str:
    """Decode CP932 while stripping private 2-byte kanji codes repurposed by tools/narrow.py."""
    i, out = 0, bytearray()
    n = len(raw)
    while i < n:
        if i + 1 < n and raw[i : i + 2] in ncodes:
            i += 2
        elif i + 1 < n and (0x81 <= raw[i] <= 0x9F or 0xE0 <= raw[i] <= 0xFC):
            out.extend(raw[i : i + 2])
            i += 2
        else:
            out.append(raw[i])
            i += 1
    return out.decode("cp932", "replace")


def check_arm9(rom: ndspy.rom.NintendoDSRom) -> list[str]:
    """Run jp_left.py --sjis --slots on arm9.bin and check no pointer still hits vacated JP strings."""
    arm = bytes(rom.arm9)
    errors: list[str] = []
    slots: list[str] = []
    vacated: set[int] = set()
    for row in english.rows():
        if row["member"] != "arm9.bin":
            continue
        ref_off = int(row["ref"], 0) - ARM9_BASE
        ptr = struct.unpack_from("<I", arm, ref_off)[0]
        if row["kind"] != "data":
            vacated.add(ARM9_BASE + int(row["offset"], 0))
            if ptr >= RESIDENT_RAM:
                file_off = RESIDENT_FILE_OFF + (ptr - RESIDENT_RAM)
                slots.append(f"{ref_off:X} {file_off:X}")
            else:
                slots.append(f"{ref_off:X} {ptr - ARM9_BASE:X}")
    # Verify no aligned word in arm9 points to any vacated Japanese string address
    for off, (word,) in enumerate(struct.iter_unpack("<I", arm[: len(arm) & ~3])):
        if word in vacated:
            errors.append(f"arm9 {off * 4:#x} still points to vacated Japanese string {word:#x}")
    with tempfile.TemporaryDirectory() as tmp:
        arm_path = Path(tmp) / "arm9.bin"
        slots_path = Path(tmp) / "slots.txt"
        arm_path.write_bytes(arm)
        slots_path.write_text("\n".join(slots) + "\n", encoding="utf-8")
        res = subprocess.run(
            PY + [str(Path(SCRIPTS) / "jp_left.py"), str(arm_path), "--sjis", "--slots", str(slots_path)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
        )
        if res.returncode != 0:
            errors.append(f"jp_left.py on arm9.bin failed (exit {res.returncode}):\n{res.stdout}{res.stderr}")
    return errors


def check_banner(rom: ndspy.rom.NintendoDSRom) -> list[str]:
    """All 6 DS home-menu banner language slots must be free of Japanese."""
    errors: list[str] = []
    data = bytes(rom.iconBanner)
    for idx in range(6):
        off = 0x240 + idx * 0x100
        text = data[off : off + 0x100].decode("utf-16le", "replace").split("\0")[0]
        if JP.search(text):
            errors.append(f"banner slot {idx} ({off:#x}) still has Japanese: {text!r}")
    return errors


def check_packs(rom: ndspy.rom.NintendoDSRom) -> list[str]:
    """Scan every unpacked non-debug .pack text container for unexpected player-visible Japanese."""
    ncodes = set(narrow.codes().values())
    by_key: dict[tuple[str, str, object], dict[str, str]] = {}
    for row in english.rows():
        if row["pack"]:
            slot = int(row["slot"])
            key = (int(row["owner"].split(":")[0]), slot) if row["id"][0] == "I" else slot
            by_key[(row["pack"], row["member"], key)] = row

    errors: list[str] = []
    checked = 0
    for idx, data in enumerate(rom.files):
        path = rom.filenames.filenameOf(idx)
        if not path or not path.endswith(".pack") or path == "data/Main_Debug.pack":  # T13: dev menu unreachable
            continue
        stem = path.removeprefix("data/").removesuffix(".pack")
        for name, mem in pack.unpack_archive(bytes(data)):
            if name == "mojitrans.bin":
                continue
            if name.endswith(".ifb"):
                for ci, cls in enumerate(fmt.read_ifb(mem)):
                    for si, raw in enumerate(cls.strings):
                        checked += 1
                        dec = strip_narrow(raw, ncodes)
                        if not JP.search(dec):
                            continue
                        row = by_key.get((stem, name, (ci, si)))
                        if not row or (row["kind"] != "data" and entext.group(row) not in (None, "debug", "cursor")):
                            sid = row["id"] if row else "UNEXTRACTED"
                            errors.append(f"{path}::{name} {ci}:{si} ({sid}): {dec!r}")
            elif name.endswith(".bin") and mem.startswith(b"MOJI"):
                for si, raw in enumerate(fmt.read_moji(mem)):
                    checked += 1
                    dec = strip_narrow(raw, ncodes)
                    if not JP.search(dec):
                        continue
                    row = by_key.get((stem, name, si))
                    if not row or (row["kind"] != "data" and entext.group(row) not in (None, "debug", "cursor")):
                        sid = row["id"] if row else "UNEXTRACTED"
                        errors.append(f"{path}::{name}[{si}] ({sid}): {dec!r}")
            elif path == "data/btl_uni_ini.pack" and name in ("Item.str", "name.str"):
                for si, (_, raw) in enumerate(fmt.read_battle(mem)):
                    checked += 1
                    dec = strip_narrow(raw, ncodes)
                    if not JP.search(dec):
                        continue
                    row = by_key.get((stem, name, si))
                    if not row or (row["kind"] != "data" and entext.group(row) not in (None, "debug", "cursor")):
                        sid = row["id"] if row else "UNEXTRACTED"
                        errors.append(f"{path}::{name}[{si}] ({sid}): {dec!r}")
    if not errors:
        print(f"jp_check: 0 unexpected Japanese strings across {checked} unpacked pack slots + arm9 + banner")
    return errors


def check_debug_off(rom_path: Path) -> int:
    """Confirm no debug tool, stray ARM9 patch, or Main_Debug.pack modification is in the built cart."""
    import insert_check

    bad, changed = insert_check.stray(SOURCE, rom_path)
    if bad:
        print("debug_off FAILED:", *bad[:20], sep="\n  ")
        return 1
    orig = ndspy.rom.NintendoDSRom.fromFile(str(SOURCE))
    built = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))
    if orig.getFileByName("data/Main_Debug.pack") != built.getFileByName("data/Main_Debug.pack"):
        print("debug_off FAILED: data/Main_Debug.pack differs from original")
        return 1
    print(f"debug_off ok: only translation patches present ({sum(changed.values())} changed entries)")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", type=Path, default=OUTPUT)
    ap.add_argument("--debug-off", action="store_true")
    args = ap.parse_args(argv)
    if args.debug_off:
        return check_debug_off(args.rom)
    rom = ndspy.rom.NintendoDSRom.fromFile(str(args.rom))
    errors = check_arm9(rom) + check_banner(rom) + check_packs(rom)
    if errors:
        print(f"jp_check FAILED ({len(errors)}):", *errors[:30], sep="\n  ")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
