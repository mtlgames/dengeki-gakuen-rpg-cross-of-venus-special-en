"""Insert encoded display strings by stable script ID, starting from the retail cart."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from struct import pack, pack_into, unpack_from

from ndspy import _common, codeCompression, rom as nds

from build import ROOT, SOURCE, check_rom, compare, ndsrom
from pack import pack_archive, read_archive, unpack_archive
import keyboard
import narrow
import text_formats as fmt


def rows():
    for name in ("arm9", "banner", "battle", "ifb", "moji"):
        with (ROOT / "script" / (name + ".tsv")).open(encoding="utf8") as f:
            header = next(f).rstrip("\n").split("\t")
            for line in f:
                yield dict(zip(header, line.rstrip("\n").split("\t"), strict=True))


def font(rom, narrow_names):
    # CP932's yen sign at 5C is not an English backslash. DEL is unused
    # in the script and gives literal '<' an escape past the tag scanner.
    data = bytearray(rom.getFileByName("data/newfont.bin"))
    backslash = (0x213 + 92) * 18
    bits = sum(3 << (x * 12 + 1 + x*2) for x in range(5))
    data[backslash:backslash+18] = bits.to_bytes(18, "little")
    src, dest = (0x213 + 60) * 18, (0x213 + 127) * 18
    data[dest:dest+18] = data[src:src+18]
    if narrow_names:
        narrow.patch(data)
    rom.setFileByName("data/newfont.bin", data)


def resident(arm, edits):
    # All lazy constructors pass their own copy of the size. Set it once
    # in the common StringPool constructor (mov r5, r1 -> mov r5, #0x50000).
    if unpack_from("<I", arm, 0x455AC)[0] != 0xE1A05001:
        raise ValueError("unexpected script string pool constructor")
    pack_into("<I", arm, 0x455AC, 0xE3A05805)
    # Leave static BSS and overlay 0 intact. Reserve RAM after both.
    base, address = 0x02000000, 0x02127160
    start, end = unpack_from("<II", arm, 0xB88)
    if (start, end) != (0x020DD860, base + len(arm)) or end - start != 24:
        raise ValueError("unexpected autoload directory")
    if unpack_from("<I", arm, 0x57F0)[0] != address:
        raise ValueError("unexpected arena low")
    payload = bytearray()
    for row, value in edits:
        ref = int(row["ref"], 0) - base
        if unpack_from("<I", arm, ref)[0] != base + int(row["offset"], 0):
            raise ValueError(row["id"])
        pack_into("<I", arm, ref, address + len(payload))
        payload.extend(value + b"\0")
        payload.extend(bytes(-len(payload) % 4))
    payload.extend(bytes(-len(payload) % 32))
    arm[start-base:] = payload + arm[start-base:] + pack("<III", address, len(payload), 0)
    pack_into("<II", arm, 0xB88, start + len(payload), base + len(arm))
    pack_into("<I", arm, 0x57F0, address + len(payload))
    pack_into("<I", arm, 0xB9C, 0)  # store plain ARM9, skip crt0 decompression


def banner(data, edits):
    out = bytearray(data)
    for row, raw in edits:
        pos = int(row["offset"], 0)
        if len(raw) > 254 or len(raw) % 2 or "\0" in raw.decode("utf-16le"):
            raise ValueError(row["id"])
        out[pos:pos + 256] = raw.ljust(256, b"\0")
    pack_into("<H", out, 2, _common.crc16(out[32:0x840]))
    return out


def member(data, edits, full, patched):
    kind = edits[0][0]["id"][0] if edits else "I"
    if kind == "I":
        items = fmt.read_ifb(data)
        for row, value in edits:
            owner, name = row["owner"].split(":", 1)
            cls = items[int(owner)]
            if cls.name.decode() != name:
                raise ValueError(row["id"])
            cls.strings[int(row["slot"])] = value
        for cls in items if full else ():
            if keyboard.patch_class(cls):
                patched.append(cls.name.decode("cp932"))
        return fmt.write_ifb(items)
    if kind == "M":
        items = fmt.read_moji(data)
        for row, value in edits:
            items[int(row["slot"])] = value
        return fmt.write_moji(items)
    items = fmt.read_battle(data)
    for row, value in edits:
        i = int(row["slot"])
        if items[i][0] != int(row["ref"]):
            raise ValueError(row["id"])
        items[i] = items[i][0], value
    return fmt.write_battle(items)


def archive(job):
    i, data, changes, recipes, full = job
    entries, alignment = read_archive(data)
    if recipes:
        from redraw import redraw
        for j, (name, block) in enumerate(entries):
            if name in recipes:
                entries[j] = name, redraw(name, block, recipes.pop(name))
        if recipes:
            raise ValueError(f"missing pictures {list(recipes)}")
    patched = []
    for j, (name, block) in enumerate(entries):
        if name in changes:
            entries[j] = name, member(block, changes.pop(name), full, patched)
        elif full and name == "mojitrans.bin":
            entries[j] = name, fmt.write_moji([keyboard.table()])
    if changes:
        raise ValueError(f"missing members {list(changes)}")
    out = pack_archive(entries, alignment)
    compare(f"pack {i}", entries, unpack_archive(out))
    return i, out, patched


def insert(values, full=False):
    """The cart with these strings. full: also the English keyboard, narrow letters, pictures and videos."""
    check_rom.check()
    original = SOURCE.read_bytes()
    rom = nds.NintendoDSRom(original)
    values = dict(values)
    groups = defaultdict(list)
    for row in rows():
        if row["id"] not in values:
            continue
        raw = values.pop(row["id"])
        if row["kind"] == "data" or not raw or (row["id"][0] != "T" and b"\0" in raw):
            raise ValueError(row["id"])
        groups[row["pack"], row["member"]].append((row, raw))
    if values:
        raise ValueError(f"unknown ids {list(values)[:3]}")
    font(rom, full)
    arm = bytearray(codeCompression.decompress(rom.arm9))
    if full:
        keyboard.patch_arm(arm)
        for key in keyboard.MEMBERS:
            groups.setdefault(key, [])
    jobs = defaultdict(dict)
    for (stem, name), changes in groups.items():
        if stem:
            jobs[rom.filenames.idOf("data/" + stem + ".pack")][name] = changes
        elif name == "arm9.bin":
            resident(arm, changes)
            rom.arm9 = arm
        elif changes[0][0]["id"].startswith("T"):
            rom.iconBanner = banner(rom.iconBanner, changes)
        else:
            raise ValueError(name)
    art = defaultdict(dict)
    if full:
        from redraw import recipes, redraw
        import warp
        videos = {v: rom.filenames.idOf(f"data/warp{v}.mods") for v in warp.table()}
        for v, data in warp.english({v: bytes(rom.files[i]) for v, i in videos.items()}).items():
            rom.files[videos[v]] = data
        import opening
        i = rom.filenames.idOf("data/opening.mods")
        rom.files[i] = opening.build(bytes(rom.files[i]))
        for (stem, name), ops in recipes().items():
            if stem == "data":
                i = rom.filenames.idOf("data/" + name)
                rom.files[i] = redraw(name, bytes(rom.files[i]), ops)
            else:
                art[rom.filenames.idOf(f"data/{stem}.pack")][name] = ops
    tasks = sorted(((i, bytes(rom.files[i]), jobs.get(i, {}), art.get(i, {}), full) for i in {*jobs, *art}),
                   key=lambda x: -len(x[1]))
    patched = []
    with ProcessPoolExecutor(4) as pool:
        for i, data, names in pool.map(archive, tasks):
            rom.files[i] = data
            patched += names
    if full and sorted(patched) != sorted(keyboard.SCRIPTS):
        raise ValueError(f"script classes patched {sorted(patched)}, not {sorted(keyboard.SCRIPTS)}")
    return ndsrom.save(rom, original)
