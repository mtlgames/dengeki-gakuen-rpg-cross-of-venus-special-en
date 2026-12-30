"""Extract TPGJ text, or check the committed tables and script against the original dump."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
import re
from struct import unpack_from

import ndspy.codeCompression
import ndspy.rom

from build import EXPECTED, ROOT, SOURCE, compare
import check_rom
from pack import read_archive
from tbl import Table
import text_formats as formats

SCRIPT = ROOT / "script"
TABLES = ROOT / "tbl"
COUNTS = {"ifb": 46565, "moji": 11791, "battle": 470, "arm9": 18, "banner": 6}
SPEAKERS = range(122, 223)
PREFIX = {"ifb": "I", "moji": "M", "battle": "B", "arm9": "A", "banner": "T"}
TARGET = "en"
HEADER = f"id\tpack\tmember\towner\tslot\toffset\tbytes\tref\tbox\tjp\t{TARGET}\tkind"
CARD_CLASSES = {"CardMenu", "Gakuen_Kobai_Card", "Gakuen_Yuugi", "Zukan_Card", "GameData"}
CARD_KEYS = {"闘", "恋", "知", "空", "無", "コア", "ユニット", "アビリティ", "テーマ"}


@dataclass(frozen=True)
class Slot:
    slot: int
    offset: int
    raw: bytes
    owner: str = ""
    ref: str = ""

    def fields(self, ident, archive, member, jp, kind, box):
        return [ident, archive, member, self.owner, str(self.slot), hex(self.offset),
                str(len(self.raw)), self.ref, box, jp, "", kind]


def ifb_slots(data):
    classes = formats.read_ifb(data)
    pos = 2
    for index, cls in enumerate(classes):
        owner = f"{index}:{cls.name.decode('ascii')}"
        pos += 12 + len(cls.name)
        for i, raw in enumerate(cls.strings):
            yield Slot(i, pos + 2, raw, owner)
            pos += 2 + len(raw)
        pos += len(cls.code)
    compare("IFB", data, formats.write_ifb(classes))


def moji_slots(data):
    strings = formats.read_moji(data)
    for i, raw in enumerate(strings):
        ref = 8 + 4 * i
        offset, = unpack_from("<I", data, ref)
        yield Slot(i, offset, raw, ref=hex(ref))
    compare("MOJI", data, formats.write_moji(strings))


def battle_slots(data):
    rows = formats.read_battle(data)
    for i, (key, raw) in enumerate(rows):
        yield Slot(i, 4 + 34 * i, raw, ref=str(key))
    compare("battle", data, formats.write_battle(rows))


# All offsets relative to arm9.bin, including the start and exclusive end
# of each contiguous pool. The intervening data includes RTTI and filenames.
ARM_POOLS = [(0xD3164, 0xD31D0), (0xD325C, 0xD32F8)]


def arm_slots(data, base):
    targets = {}
    for label, start, count in (("name", 0xD31E8, 11), ("result", 0x7221C, 7)):
        for i in range(count):
            ref = start + 4 * i
            offset = unpack_from("<I", data, ref)[0] - base
            if offset in targets or not any(a <= offset < b for a, b in ARM_POOLS):
                raise ValueError(f"unexpected ARM9 string pointer at {ref:#x}")
            targets[offset] = ref
            end = data.index(0, offset)
            yield Slot(i, offset, data[offset:end], label, hex(base + ref))
    # Walk NUL-padded strings independently of the pointer directories.
    for start, end in ARM_POOLS:
        pos = start
        while pos < end:
            if pos not in targets:
                raise ValueError(f"unreferenced ARM9 text at {pos:#x}")
            pos = data.index(0, pos, end) + 1
            while pos < end and not data[pos]:
                pos += 1
    # Search at every byte alignment, including pointers into string interiors.
    for ref in range(len(data) - 3):
        target = unpack_from("<I", data, ref)[0] - base
        if ARM_POOLS[0][0] <= target < ARM_POOLS[-1][1] and any(a <= target < b for a, b in ARM_POOLS):
            if targets.get(target) != ref:
                raise ValueError(f"extra ARM9 reference {ref:#x} -> {target:#x}")


def banner_slots(data):
    for i, lang in enumerate(("ja", "en", "fr", "de", "it", "es")):
        offset = 0x240 + i * 256
        field = data[offset:offset + 256]
        end = next(j for j in range(0, 256, 2) if field[j:j + 2] == b"\0\0")
        if len(field) != 256 or any(field[end:]):
            raise ValueError(f"bad DS banner padding for {lang}")
        yield Slot(i, offset, field[:end], lang)


def ifb_box(archive, owner, i, jp):
    """Pool indices are local to one class, even for repeated class names."""
    if not jp.strip() or jp.startswith("data/"):
        return ""
    # System.Base.EFFECT_TAGtoNum and callers pass Japanese effect names as keys.
    if archive == "System" and owner == "Base" and 328 <= i <= 373:
        return ""
    if (archive, owner) in {("Main_Talk", "Talk"), ("Main_Walk", "Walk"), ("CardMenu", "CardMenu")} and jp in {
        "フェード待ち", "フェードアウト全体", "フェードイン全体", "ホワイトイン全体", "白フェード"
    }:
        return ""
    if owner in CARD_CLASSES and jp in CARD_KEYS:
        return ""  # string comparisons against MOJI metadata
    if archive == "Main_Talk" and owner == "Talk" and 298 <= i <= 564:
        return "credits"
    if archive == "Main_Talk" and owner == "Talk" and (i in (584, 586) or 588 <= i <= 605):
        return "boss-rush"
    if jp.isascii():
        if jp.startswith("<C7>") and archive == "Main_Debug":
            return "debug"
        if jp == "<C1>NO DATA":
            return "zukan"
        return ""  # identifiers, resources, log fragments, layout tags, %NAME%
    if archive == "Main_Debug":
        return "debug"
    if archive == "System" and owner == "Base" and i in SPEAKERS:
        return "speaker"
    if archive.startswith(("Chapter_", "Rpg_")):
        return "dialogue"
    return owner


def moji_box(member, i, jp):
    """Use field positions, not the presence of kana. Even '3' is an illustrator."""
    if member.startswith(("VCH_", "SCH_")) or member in ("EventList.bin", "mojitrans.bin"):
        return ""
    if member in ("SceneList.bin", "Scene_num.bin"):
        return ""
    if member.startswith("Scene_"):
        return "scene-title"
    if member.startswith(("bunsyou", "test.")):
        return "novel"
    if member.startswith("BK_"):
        return ("book-title", "author", "illustrator", "synopsis", "")[i]
    if member.startswith("CH_"):
        return ("character", "series", "profile", "", "", "")[i]
    if member.startswith("CD_") or member == "card.bin":
        field = i % 16
        if field == 10 and jp != "テーマ":
            return "theme"
        return {0: "card-name", 1: "card-description"}.get(field, "")
    if member.startswith("BookList") or member in ("CharacterList.bin", "CardList.bin"):
        return "" if i % 2 else member.split(".")[0]
    if member == "item.bin":
        return ("item-name", "item-description", "", "")[i % 4]
    if member == "hissatu.bin":
        return ("skill-name", "skill-description")[i % 2]
    raise ValueError(f"unclassified MOJI file {member}")


def classify(group, archive, member, slot, jp):
    if group == "ifb":
        box = ifb_box(archive, slot.owner.split(":", 1)[1], slot.slot, jp)
    elif group == "moji":
        box = moji_box(member, slot.slot, jp)
    elif group == "battle":
        box = "battle-" + member.split(".")[0]
    elif group == "arm9":
        box = "" if jp in ("%NAME%", "%s<br>") else "battle-" + slot.owner
    else:
        box = "banner"
    if not box:
        return "data", ""
    return ("ascii" if jp.isascii() else "text"), box


def collect(rom):
    groups = defaultdict(list)
    counts = Counter()
    blocks = []

    def register(group, archive, member, data, slots):
        ranges = []
        for slot in slots:
            start, end = slot.offset, slot.offset + len(slot.raw)
            if ranges and start < ranges[-1][1]:
                raise ValueError(f"overlapping slots in {archive}/{member}")
            compare(f"{archive}/{member} at {start:#x}", slot.raw, data[start:end])
            ranges.append((start, end))
            groups[group].append((archive, member, slot))
        return ranges

    overlays = {ov.fileID: ov.data for ov in rom.loadArm9Overlays().values()}
    for i, data in enumerate(rom.files):
        if i in overlays:
            blocks.append((f"overlay_{i}.bin", overlays[i], []))
            continue
        path = rom.filenames.filenameOf(i)
        if not path.endswith(".pack"):
            blocks.append((path, data, []))
            continue
        archive = Path(path).stem
        counts["archives"] += 1
        entries, alignment = read_archive(data)
        counts[f"align{alignment}"] += 1
        for member, block in entries:
            counts["entries"] += 1
            ranges = []
            if member.endswith(".ifb"):
                counts["ifb"] += 1
                ranges = register("ifb", archive, member, block, ifb_slots(block))
            elif block.startswith(b"MOJI"):
                counts["moji"] += 1
                ranges = register("moji", archive, member, block, moji_slots(block))
            elif archive == "btl_uni_ini" and member in ("Item.str", "name.str"):
                counts["battle"] += 1
                ranges = register("battle", archive, member, block, battle_slots(block))
            blocks.append((f"{archive}/{member}", block, ranges))
    if counts != EXPECTED:
        raise ValueError(f"unexpected archive inventory {counts}")
    # ARM9 references are in display order, unlike the strings in memory.
    arm9 = ndspy.codeCompression.decompress(rom.arm9)
    arm = sorted(arm_slots(arm9, rom.arm9RamAddress), key=lambda s: s.offset)
    ranges = register("arm9", "", "arm9.bin", arm9, arm)
    blocks.extend([("arm9.bin", arm9, ranges), ("arm7.bin", rom.arm7, [])])
    register("banner", "", "banner", rom.iconBanner, banner_slots(rom.iconBanner))
    totals = {k: len(v) for k, v in groups.items()}
    if totals != COUNTS or len(blocks) != 19763:
        raise ValueError(f"unexpected text inventory {totals}, {len(blocks)} blocks")
    return groups, blocks


KANA = re.compile(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x7e\x80-\x96]){3,}")


def nontext_hit(member, data, match):
    suffix = Path(member).suffix
    if suffix in {".iba", ".adx", ".ahx", ".mods"} or member == "data/font8_1.bin":
        return suffix
    pos = match.start()
    if suffix == ".ebp" and pos >= 24 and data[8:12] == b"DD\0\0":
        return "TEX4x4"
    if (suffix == ".ebp" and member.startswith("Rpg_Map_Map") and pos >= 1036
            and unpack_from("<III", data) == (64, 64, 8) and len(data) == 1036 + 64 * 64):
        return "8bpp texture"
    # The low half of an aligned model word happens to spell 桜.
    if (member.endswith("_downM.mtd0") and data.startswith(b"MODL") and pos % 4 == 0
            and data[pos:pos + 4] == b"\x8d\xf7\0\0"):
        return "model"
    # 奏 is also the low half of card.bin's pointer to MOJI slot 2244.
    if member == "System/card.bin" and pos == 0x2318 and data[pos:pos + 4] == b"\x91\x74\0\0":
        return "card pointer"
    return None


def audit(groups, blocks):
    """Search unmasked bytes, then require each hit to fall inside one slot or known media."""
    from bisect import bisect_right

    names = {bytes(s.raw) for pack, _, s in groups["ifb"]
             if pack == "System" and s.owner.endswith(":Base") and s.slot in SPEAKERS and s.raw}
    names.update(bytes(s.raw).strip() for _, member, s in groups["moji"]
                 if member.startswith("CH_") and s.slot == 0 and not s.raw.isascii())
    names.update(bytes(s.raw) for _, _, s in groups["arm9"] if s.owner == "name" and not s.raw.isascii())
    # For one-kanji names a bare pair hits arbitrary code; look for the terminator too.
    pattern = re.compile(b"|".join(re.escape(s) + (rb"(?=\x00)" if len(s) == 2 else b"")
                                 for s in sorted(names, key=len, reverse=True)))
    media = Counter()
    for member, data, ranges in blocks:
        starts = [start for start, _ in ranges]
        for rx in (KANA, pattern):
            for match in rx.finditer(data):
                j = bisect_right(starts, match.start()) - 1
                if j >= 0 and match.end() <= ranges[j][1]:
                    continue
                reason = nontext_hit(member, data, match)
                if reason:
                    media[reason] += 1
                    continue
                raise ValueError(f"uncovered run {member}+{match.start():#x}: {match[0].hex()}")
    print(f"{len(blocks):,} blocks, {len(names)} names + kana sweep. Non-text hits: {dict(media)}")


def make_table(strings, encoding):
    # Include printable ASCII for the next phase even if the original never used it.
    chars = set(map(chr, range(32, 127)))
    for raw in strings:
        chars.update(raw.decode(encoding))
    tokens = {" ": r"\s", "\t": "{tab}", "\n": "{lf}"}
    # bunsyou5 uses the IBM extension FC4B for 黑. Python encodes it as EEEC,
    # a different CP932 spelling that never occurs in the game.
    aliases = {"黑": b"\xfc\x4b"} if encoding == "cp932" else {}
    codes = sorted((aliases.get(char, char.encode(encoding)), char) for char in chars)
    return "".join(f"{code.hex().upper()}={tokens.get(char, char)}\n" for code, char in codes)


def render(group, slots, table):
    rows = []
    for i, (archive, member, slot) in enumerate(slots, 1):
        ident = f"{PREFIX[group]}{i:05d}"
        jp, used = table.decode(slot.raw, length=len(slot.raw))
        if used != len(slot.raw) or any(c in jp for c in "\r\n\t"):
            raise ValueError(f"{ident}: bad decode length or unescaped TSV delimiter")
        compare(ident, slot.raw, table.encode(jp))
        kind, box = classify(group, archive, member, slot, jp)
        rows.append(slot.fields(ident, archive, member, jp, kind, box))
    return rows


def check_rows(path, rows):
    lines = path.read_text(encoding="utf-8").splitlines()
    if len(lines) != len(rows) + 1 or lines[0] != HEADER:
        raise ValueError(f"{path}: bad header or row count, expected {len(rows)} slots")
    for n, (line, expected) in enumerate(zip(lines[1:], rows), 2):
        fields = line.split("\t")
        if len(fields) != len(expected):
            raise ValueError(f"{path}:{n}: invalid TSV column count")
        if fields[-2] and expected[-1] == "data":
            raise ValueError(f"{path}:{n}: translation on a data row")
        fields[-2] = ""  # English is the only editable column.
        if fields != expected:
            raise ValueError(f"{path}:{n}: source mismatch for {expected[0]}")


def extract(write=False):
    check_rom.check()
    groups, blocks = collect(ndspy.rom.NintendoDSRom(SOURCE.read_bytes()))
    audit(groups, blocks)
    files = {}
    codecs = {}
    for key, encoding in (("jp", "cp932"), ("banner", "utf-16-le")):
        path = TABLES / f"{key}.tbl"
        strings = (s.raw for group, slots in groups.items() if (group == "banner") == (key == "banner")
                   for _, _, s in slots)
        files[path] = make_table(strings, encoding)
        if write:
            codecs[key] = Table(files[path].splitlines())
        else:
            if path.read_text(encoding="utf-8") != files[path]:
                raise ValueError(f"{path}: table mismatch")
            codecs[key] = Table.load(path)
    for group, slots in groups.items():
        path = SCRIPT / f"{group}.tsv"
        rows = render(group, slots, codecs["banner" if group == "banner" else "jp"])
        if write:
            files[path] = HEADER + "\n" + "".join("\t".join(row) + "\n" for row in rows)
        else:
            check_rows(path, rows)
        print(f"{group}: {len(rows):,} slots, {sum(len(s.raw) for _, _, s in slots):,} bytes, "
              f"{dict(Counter(row[-1] for row in rows))}")
    if write:
        for path, content in files.items():
            if path.exists() and path.read_text(encoding="utf-8") != content:
                raise ValueError(f"{path} has edits. Refusing to overwrite.")
        for path, content in files.items():
            if path.exists():
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x", encoding="utf-8", newline="\n") as out:
                out.write(content)
    print(f"{sum(COUNTS.values()):,} byte-exact roundtrips, script {'written' if write else 'verified'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="verify original bytes, coverage, tables and script")
    mode.add_argument("--write", action="store_true", help="generate missing script files and tables")
    extract(parser.parse_args().write)
