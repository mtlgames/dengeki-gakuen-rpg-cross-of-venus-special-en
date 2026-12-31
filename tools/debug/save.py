"""Save editor for Dengeki Gakuen RPG: Cross of Venus Special (NDS / TPGJ).

Edits DeSmuME .dsv (or raw 32 KB EEPROM) saves starting from a game-written base,
updates header metadata and recomputes both NitroSDK SVC_GetCRC16 checksums and
both mirrored primary/backup copies per slot.

Usage:
  python -X utf8 tools/debug/save.py inspect work/saves/base_school.dsv
  python -X utf8 tools/debug/save.py edit work/saves/base_school.dsv --out work/saves/edited_rich.dsv \
      --slot 1 --money 999999 --coins 9999 --level 50 --items 99 --max-stats --unlock-all --play-time 359999
"""
from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

MAGIC = b"1PSD"  # 0x44535031 ('DSP1' LE) — Special save magic (Base used '7NED')
CRC_INIT = 0xA5C3
HEADER_SIZE = 0x30
SLOT_SIZE = 0x1000
PAYLOAD_SIZE = SLOT_SIZE - HEADER_SIZE  # 4048 bytes (contains 400 u32 words = 1600 B bit-stream)

# Slot offsets in raw 32 KB backup memory (each slot has primary + backup mirror):
#   Slot 0 (system): 0x0000 (0x400), backup 0x0400 (0x400)
#   Slot 1:          0x0800 (0x1000), backup 0x1800 (0x1000)
#   Slot 2:          0x2800 (0x1000), backup 0x3800 (0x1000)
#   Slot 3:          0x4800 (0x1000), backup 0x5800 (0x1000)
SLOT_OFFSETS = {
    1: (0x0800, 0x1800),
    2: (0x2800, 0x3800),
    3: (0x4800, 0x5800),
}

# Exact bit offsets in Special's 400-u32 payload stream (verified against Main_Menu.pack::Menu_SaveLoad.saveData):
# Words 0..103 (bits 0..3327) are raw u32 bitmaps:
W_FLAGS          = 0    # 70 u32 (m_GD_flags)
W_KITYOU         = 70   #  3 u32 (m_aryKityouFlag)
W_CARD_ZUKAN     = 73   #  7 u32 (m_aryCardZukanFlag)
W_CHAR_ZUKAN     = 80   #  2 u32 (m_aryCharZukanFlag)
W_EVENT_ZUKAN    = 82   #  3 u32 (m_aryEventZukanFlag)
W_BOOK_ZUKAN     = 85   #  1 u32 (m_aryBookZukanFlag)
W_KOBAI_NEW_ITEM = 86   #  1 u32 (m_GD_KobaiNewItemFlag)
W_KOBAI_NEW_CARD = 87   #  7 u32 (m_GD_KobaiNewCardFlag)
W_GET_SCENE      = 94   #  5 u32 (m_GD_GetSceneFlag — Scene Replay unlocks)
W_NEW_SCENE      = 99   #  5 u32 (m_GD_NewSceneFlag)

NUM_ITEMS         = 34
BIT_ITEMS         = 104 * 32          # 34 x 7 bits (238 bits) -> 3566
BIT_POS           = BIT_ITEMS + NUM_ITEMS * 7  # (posX 32, posZ 32, posV 9, realX 32, realY 32) x 2 = 274 bits -> 3840
BIT_CLEAR_CHAPTER = BIT_POS + 274     # 5 bits
BIT_CLEAR_GAME    = BIT_CLEAR_CHAPTER + 5   # 1 bit
BIT_PLAYTIME_CNT  = BIT_CLEAR_GAME + 1      # 6 bits
BIT_SPECIAL_BOOK  = BIT_PLAYTIME_CNT + 6    # 2 bits
BIT_RORENSU       = BIT_SPECIAL_BOOK + 2    # 16 bits
BIT_HORO          = BIT_RORENSU + 16        # 16 bits
BIT_FIRO          = BIT_HORO + 16           # 16 bits
BIT_MONEY         = BIT_FIRO + 16           # 32 bits
BIT_GOLD          = BIT_MONEY + 32          # 16 bits
BIT_TAIRETU       = BIT_GOLD + 16           # 3 x 7 bits (21 bits)
BIT_HELPER        = BIT_TAIRETU + 21        # 3 x 7 bits (21 bits)
BIT_PARTY_MEMBER  = BIT_HELPER + 21         # 12 bits (bitmask of recruited heroines)
BIT_POWER_POINT   = BIT_PARTY_MEMBER + 12   # 8 bits
BIT_WIN_CHAR_ID   = BIT_POWER_POINT + 8     # 7 bits
BIT_BTL_TUTORIAL  = BIT_WIN_CHAR_ID + 7     # 32 bits
BIT_SOUGUU_SIGN   = BIT_BTL_TUTORIAL + 32   # 1 bit
BIT_SOUGUU_VAL    = BIT_SOUGUU_SIGN + 1     # 16 bits
BIT_CHARA_STATUS  = BIT_SOUGUU_VAL + 16     # 11 chars x 214 bits each (2354 bits)
CHARA_STRIDE      = 14*4 + 10*4 + 7 + 32*2 + 10*4 + 3 + 4  # = 214 bits
BIT_CARDS         = BIT_CHARA_STATUS + 11 * CHARA_STRIDE   # 150 cards x 39 bits (5850 bits)
CARD_STRIDE       = 9 + 6 + 3 + 3 + 9 + 9                  # = 39 bits
BIT_CARD_DECKS    = BIT_CARDS + 150 * CARD_STRIDE          # 3 x 4 x 8 bits (96 bits)
BIT_BGM_VOL       = BIT_CARD_DECKS + 96     # 3 bits
BIT_VOICE_VOL     = BIT_BGM_VOL + 3         # 3 bits
BIT_SE_VOL        = BIT_VOICE_VOL + 3       # 3 bits
BIT_GAME_LEVEL    = BIT_SE_VOL + 3          # 2 bits (0..3: Easy/Normal/Hard/Dengeki)
BIT_MSG_SPEED     = BIT_GAME_LEVEL + 2      # 2 bits


def svc_crc16(init: int, data: bytes | bytearray) -> int:
    crc = init & 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            if crc & 1:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
    return crc & 0xFFFF


def read_bits(words: list[int], bit_off: int, nbits: int) -> int:
    val = 0
    for i in range(nbits):
        b = bit_off + i
        if (words[b >> 5] >> (b & 31)) & 1:
            val |= 1 << i
    return val


def write_bits(words: list[int], bit_off: int, nbits: int, val: int) -> None:
    for i in range(nbits):
        b = bit_off + i
        wi, bi = b >> 5, b & 31
        if (val >> i) & 1:
            words[wi] |= 1 << bi
        else:
            words[wi] &= ~(1 << bi) & 0xFFFFFFFF


def unpack_slot(buf: bytes | bytearray, slot_num: int) -> tuple[bytearray, list[int], dict]:
    off, _ = SLOT_OFFSETS[slot_num]
    raw = bytearray(buf[off : off + SLOT_SIZE])
    magic = bytes(raw[0:4])
    payload_crc, header_crc = struct.unpack_from("<HH", raw, 4)
    valid = raw[0x16]
    rtc, = struct.unpack_from("<Q", raw, 0x18)
    f1, f2, f3, f4 = struct.unpack_from("<IIII", raw, 0x20)
    words = list(struct.unpack_from("<400I", raw, HEADER_SIZE))
    if f2 >> 8:
        name_codes = [
            f1 & 0xFF, (f1 >> 8) & 0xFF, (f1 >> 16) & 0xFF, (f1 >> 24) & 0xFF,
            f2 & 0xFF,
            ((f2 >> 8) & 0xFF) - 1, ((f2 >> 16) & 0xFF) - 1, ((f2 >> 24) & 0xFF) - 1,
        ]
    else:
        name_codes = [f1 & 0xFF, (f1 >> 8) & 0xFF, (f1 >> 16) & 0xFF, (f1 >> 24) & 0xFF, f2 & 0xFF]
    info = {
        "slot": slot_num,
        "magic": magic,
        "valid": valid,
        "payload_crc": payload_crc,
        "header_crc": header_crc,
        "rtc": rtc,
        "name_codes": name_codes,
        "level": f3 & 0x7F,
        "chapter": (f3 >> 7) & 0x1F,
        "map_id": (f3 >> 12) & 0x1F,
        "area_id": (f3 >> 17) & 0xFF,
        "clear_game_hdr": (f3 >> 25) & 0x3,
        "save_chapter": (f3 >> 27) & 0x1F,
        "play_time": f4,
        "f1": f1,
        "f2": f2,
        "f3": f3,
        "f4": f4,
    }
    return raw, words, info


def repack_slot(raw: bytearray, words: list[int], info: dict) -> bytearray:
    out = bytearray(raw)
    struct.pack_into("<400I", out, HEADER_SIZE, *words)
    nc = info["name_codes"]
    f1 = (nc[0] & 0xFF) | ((nc[1] & 0xFF) << 8) | ((nc[2] & 0xFF) << 16) | ((nc[3] & 0xFF) << 24)
    f2 = nc[4] & 0xFF
    if len(nc) >= 8:
        f2 |= (((nc[5] + 1) & 0xFF) << 8) | (((nc[6] + 1) & 0xFF) << 16) | (((nc[7] + 1) & 0xFF) << 24)
    f3 = (
        (info["level"] & 0x7F)
        | ((info["chapter"] & 0x1F) << 7)
        | ((info["map_id"] & 0x1F) << 12)
        | ((info["area_id"] & 0xFF) << 17)
        | ((info["clear_game_hdr"] & 0x3) << 25)
        | ((info["save_chapter"] & 0x1F) << 27)
    )
    f4 = info["play_time"] & 0xFFFFFFFF
    out[0:4] = MAGIC
    out[0x16] = 1
    struct.pack_into("<QIIII", out, 0x18, info["rtc"], f1, f2, f3, f4)
    payload_crc = svc_crc16(CRC_INIT, out[HEADER_SIZE:])
    struct.pack_into("<H", out, 4, payload_crc)
    out[6:22] = b"\x00" * 16
    header_crc = svc_crc16(CRC_INIT, out[:HEADER_SIZE])
    struct.pack_into("<H", out, 6, header_crc)
    return out


def verify_slot_crc(raw: bytes | bytearray) -> tuple[bool, bool]:
    p_want, h_want = struct.unpack_from("<HH", raw, 4)
    p_got = svc_crc16(CRC_INIT, raw[HEADER_SIZE:])
    hdr = bytearray(raw[:HEADER_SIZE])
    hdr[6:22] = b"\x00" * 16
    h_got = svc_crc16(CRC_INIT, hdr)
    return p_got == p_want, h_got == h_want


def cmd_inspect(path: Path) -> int:
    buf = path.read_bytes()
    print(f"File: {path} ({len(buf)} bytes)")
    for s in (1, 2, 3):
        raw, words, info = unpack_slot(buf, s)
        if info["valid"] != 1:
            print(f"  Slot {s}: EMPTY (magic={info['magic']!r} valid={info['valid']})")
            continue
        p_ok, h_ok = verify_slot_crc(raw)
        money = read_bits(words, BIT_MONEY, 32)
        gold = read_bits(words, BIT_GOLD, 16)
        items = [read_bits(words, BIT_ITEMS + i * 7, 7) for i in range(NUM_ITEMS)]
        clr_ch = read_bits(words, BIT_CLEAR_CHAPTER, 5)
        pp = read_bits(words, BIT_POWER_POINT, 8)
        mc_hp = read_bits(words, BIT_CHARA_STATUS, 14)
        mc_lv = read_bits(words, BIT_CHARA_STATUS + 96, 7)
        diff = read_bits(words, BIT_GAME_LEVEL, 2)
        print(
            f"  Slot {s}: VALID magic={info['magic']!r} crc=(payload:{'OK' if p_ok else 'BAD'}, hdr:{'OK' if h_ok else 'BAD'}) "
            f"ch={info['chapter']} save_ch={info['save_chapter']} map={info['map_id']} area={info['area_id']} "
            f"lv={info['level']}(mc={mc_lv}) hp={mc_hp} money={money} coins={gold} pp={pp} "
            f"clear_ch={clr_ch} diff={diff} time={info['play_time']}s name_codes={info['name_codes']} "
            f"items_sum={sum(items)}"
        )
    return 0


def cmd_edit(args: argparse.Namespace) -> int:
    src = Path(args.src)
    dst = Path(args.out) if args.out else src
    buf = bytearray(src.read_bytes())
    raw, words, info = unpack_slot(buf, args.slot)
    if info["valid"] != 1:
        sys.exit(f"Slot {args.slot} in {src} is empty; start from a game-written save slot.")

    if args.money is not None:
        write_bits(words, BIT_MONEY, 32, args.money)
    if args.coins is not None:
        write_bits(words, BIT_GOLD, 16, min(args.coins, 65535))
    if args.items is not None:
        qty = max(0, min(99, args.items))
        for i in range(NUM_ITEMS):
            write_bits(words, BIT_ITEMS + i * 7, 7, qty)
    if args.level is not None:
        lv = max(1, min(99, args.level))
        info["level"] = lv
        for c in range(11):
            write_bits(words, BIT_CHARA_STATUS + c * CHARA_STRIDE + 96, 7, lv)
    if args.max_stats:
        for c in range(11):
            base = BIT_CHARA_STATUS + c * CHARA_STRIDE
            write_bits(words, base + 0, 14, 9999)    # HP
            write_bits(words, base + 14, 14, 9999)   # EP
            write_bits(words, base + 28, 14, 9999)   # maxHP
            write_bits(words, base + 42, 14, 9999)   # maxEP
            write_bits(words, base + 56, 10, 999)    # AP
            write_bits(words, base + 66, 10, 999)    # DP
            write_bits(words, base + 76, 10, 999)    # TAIRYOKU
            write_bits(words, base + 86, 10, 999)    # SEISINRYOKU
            write_bits(words, base + 207, 3, 4)      # m_Hissatu (4 skills unlocked)
    if args.power_points is not None:
        write_bits(words, BIT_POWER_POINT, 8, max(0, min(255, args.power_points)))
    if args.chapter is not None:
        info["chapter"] = args.chapter
    if args.save_chapter is not None:
        info["save_chapter"] = args.save_chapter
    if args.map_id is not None:
        info["map_id"] = args.map_id
    if args.area_id is not None:
        info["area_id"] = args.area_id
    if args.play_time is not None:
        info["play_time"] = args.play_time
    if args.clear_game is not None:
        info["clear_game_hdr"] = 1 if args.clear_game else 0
        write_bits(words, BIT_CLEAR_GAME, 1, 1 if args.clear_game else 0)
    if args.difficulty is not None:
        write_bits(words, BIT_GAME_LEVEL, 2, args.difficulty)
    if args.party_all:
        write_bits(words, BIT_PARTY_MEMBER, 12, 0xFFF)
    if args.name is not None:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        import keyboard
        if len(args.name) > keyboard.NAME:
            sys.exit(f"Name {args.name!r} exceeds {keyboard.NAME} characters")
        padded = args.name.ljust(keyboard.NAME)
        info["name_codes"] = [keyboard.BLANK if c == " " else keyboard.LETTERS.index(c) for c in padded]
    elif args.name_codes:
        codes = [int(x, 0) for x in args.name_codes.split(",")]
        if len(codes) > 5:
            codes = (codes + [22] * 8)[:8]
        else:
            codes = (codes + [0] * 5)[:5]
        info["name_codes"] = codes
    if args.unlock_all:
        for i in range(W_KITYOU, W_BOOK_ZUKAN + 1):
            words[i] = 0xFFFFFFFF
        for i in range(W_GET_SCENE, W_GET_SCENE + 5):
            words[i] = 0xFFFFFFFF
        write_bits(words, BIT_CLEAR_CHAPTER, 5, 16)
        write_bits(words, BIT_SPECIAL_BOOK, 2, 3)
        for bit in (496, 2045, 2046, 2047, 2102, 2103, 2104, 2105, 2106,
                    2117, 2118, 2119, 2120, 2121, 2122, 2123, 2124, 2186):
            words[bit >> 5] |= 1 << (bit & 31)
    if args.card_ids or args.cards_all:
        cids = [int(x, 0) for x in args.card_ids.split(",")] if args.card_ids else []
        if args.cards_all:
            seen = set(cids)
            for cid in range(1, 101):
                if cid not in seen and len(cids) < 150:
                    cids.append(cid)
                    seen.add(cid)
        for i, cid in enumerate(cids[:150]):
            base = BIT_CARDS + i * CARD_STRIDE
            write_bits(words, base + 0, 9, cid)     # cardID
            write_bits(words, base + 9, 6, 10)      # levelUpPoint
            write_bits(words, base + 15, 3, 1)      # zokusei1
            write_bits(words, base + 18, 3, 2)      # zokusei2

    new_slot = repack_slot(raw, words, info)
    off_pri, off_bak = SLOT_OFFSETS[args.slot]
    buf[off_pri : off_pri + SLOT_SIZE] = new_slot
    buf[off_bak : off_bak + SLOT_SIZE] = new_slot
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(buf)
    print(f"Wrote {dst} (slot {args.slot}, primary+backup mirrored, CRCs updated)")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_ins = sub.add_parser("inspect", help="Inspect slots and verify CRCs")
    p_ins.add_argument("src", type=Path)

    p_ed = sub.add_parser("edit", help="Edit a save slot and fix CRCs")
    p_ed.add_argument("src", type=Path)
    p_ed.add_argument("--out", type=Path)
    p_ed.add_argument("--slot", type=int, default=1, choices=(1, 2, 3))
    p_ed.add_argument("--money", type=int)
    p_ed.add_argument("--coins", type=int)
    p_ed.add_argument("--items", type=int, help="Set all 34 consumable items to N (0..99)")
    p_ed.add_argument("--level", type=int, help="Set protagonist & party level (1..99)")
    p_ed.add_argument("--max-stats", action="store_true")
    p_ed.add_argument("--power-points", type=int)
    p_ed.add_argument("--chapter", type=int)
    p_ed.add_argument("--save-chapter", type=int)
    p_ed.add_argument("--map-id", type=int)
    p_ed.add_argument("--area-id", type=int)
    p_ed.add_argument("--play-time", type=int, help="Play time in seconds")
    p_ed.add_argument("--clear-game", type=int, choices=(0, 1))
    p_ed.add_argument("--difficulty", type=int, choices=(0, 1, 2, 3))
    p_ed.add_argument("--party-all", action="store_true")
    p_ed.add_argument("--name", help="English player name (1..8 ASCII letters, encoded for the English build)")
    p_ed.add_argument("--name-codes", help="Up to 8 comma-separated mojitrans indices")
    p_ed.add_argument("--unlock-all", action="store_true")
    p_ed.add_argument("--card-ids", help="Comma-separated card IDs to place at the start of the card inventory")
    p_ed.add_argument("--cards-all", action="store_true")

    args = ap.parse_args(argv)
    if args.cmd == "inspect":
        return cmd_inspect(args.src)
    return cmd_edit(args)


if __name__ == "__main__":
    sys.exit(main())
