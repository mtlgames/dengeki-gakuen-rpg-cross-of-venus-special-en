"""The English keyboard: its letters, 8-letter player names and 13-letter passwords (docs/re/keyboard.md).

    python -X utf8 tools/keyboard.py      checks the tables and that every patch still fits the original code

A typed letter is a code, page*105 + row*15 + column. The scripts keep the codes, `mojitrans.bin` turns them into text,
`moji.ebp` holds a 12x12 glyph for each (21 per row). Code 22 is the space the game puts in empty places.
gfx/keyboard.tsv letters the pictures from the same PAGES.
"""
from struct import unpack_from
import sys

from ifb_asm import Op, Patch, push, read, simple, write

PAGES = (("ABCDEFG HIJKLMN",
          "OPQRSTU VWXYZ  ",
          "abcdefg hijklmn",
          "opqrstu vwxyz  ",
          "1234567890     ",
          ".,'-!?&:;()/+=*",
          "#@~\"_$^[]{}|`  "),
         ("QWERTYUIOP .,'-",
          "ASDFGHJKL  !?&:",
          "ZXCVBNM    ;()/",
          "qwertyuiop +=*#",
          "asdfghjkl  @~\"_",
          "zxcvbnm    $^[]",
          "1234567890 {}|`"))
LETTERS = "".join("".join(page) for page in PAGES)
BLANK = 22
NAME, PASSWORD = 8, 13
PITCH = 10  # pixels from one typed letter to the next
DEFAULT = "Dengeki"


def table():
    """mojitrans.bin's text: two bytes a letter, read at twice the code."""
    if len(LETTERS) != 210 or LETTERS[BLANK] != " " or any(c in LETTERS for c in "<>%\\"):
        raise ValueError("keyboard layout")
    return b"".join(c.encode("ascii") + b" " for c in LETTERS)


def var(n):
    return Op(0x21 + n) if n < 9 else Op(0x2A, [n])


def same(op):
    return Op(op.code, list(op.args))


def ops(*parts):
    """Numbers are pushed; strings are instruction names; Ops go in as they are."""
    return [push(x) if isinstance(x, int) else simple(x) if isinstance(x, str) else x for x in parts]


def name_entry(m):
    p = Patch(m)
    last = NAME - 1
    p.number(0x93, 5, NAME)
    p.repeat(0xAA, 0xAF, 0xAD, range(5, NAME))
    left = 128 - NAME*PITCH//2
    for at in (0x21E, 0x278, 0x145C):
        p.number(at, 98, left)
    for at in (0x27C, 0x1460):
        p.number(at, 12, PITCH)
    for at in (0x262, 0x270, 0x667, 0x97A, 0xCA2, 0xE34):
        p.number(at, 5, NAME)
    for at in (0x479, 0x5C5, 0xA8C, 0xBC9, 0xDC6, 0xF6A):
        p.number(at, 4, last)
    for start, call in ((0x8FE, 0x903), (0xC26, 0xC2B)):
        p.repeat(start, start + 3, start + 1, range(5, NAME))
        p.argc(call, 5, NAME)


def password_entry(m):
    p = Patch(m)
    last = PASSWORD - 1
    p.number(0xB3, 8, PASSWORD)
    p.repeat(0xD9, 0xDE, 0xDC, range(8, PASSWORD))
    left = 128 - PASSWORD*PITCH//2
    p.number(0x253, 82, left)
    for at in (0x2AD, 0x1407):
        p.number(at, 98, left + 16)  # the script takes 16 off
    for at in (0x2B1, 0x140B):
        p.number(at, 12, PITCH)
    for at in (0x297, 0x2A5, 0x68D, 0xE19):
        p.number(at, 8, PASSWORD)
    for at in (0x49F, 0x5EB, 0xBD4, 0xDAB):
        p.number(at, 7, last)
    for at in (0x801, 0xA95, 0xF4F):  # the original left the name entry's 4 here
        p.number(at, 4, last)
    for start, call in ((0x920, 0x925), (0xC3A, 0xC3F)):
        p.repeat(start, start + 3, start + 1, range(8, PASSWORD))
        p.argc(call, 8, PASSWORD)
    # Open on the first page (katakana was the second).
    p.number(0x1F7, 1, 0)
    p.number(0x27D, 1, 0)


def plate(first, call):
    """The name drawn into a picture: three more codes for writeSyujinkou."""
    def patch(m):
        p = Patch(m)
        p.repeat(first, first + 6, first + 4, range(5, NAME))
        p.argc(call, 6, NAME + 1)
    return patch


# Saves keep the first four codes in one word and gave the fifth a word of its own. Codes 6-8 go into that word's three
# spare bytes, plus one, so that a save from the Japanese game (zeros there) is known and gets the default name.

def save_game(m):
    p = Patch(m)
    codes = p.span(0x5E, 0x62)  # load gameData, getfield m_GD_PlayerNameCode
    out = []
    for k in range(5, NAME):
        out += [same(op) for op in codes] + ops(k, "getitem", 1, "+", 8*(k - 4), "<<", "|")
    p.insert(0x64, out)


def spare(word, k):
    return ops(var(word), 8*(k - 4), ">>", 255, "&", 1, "-")


def load_game(m):
    p = Patch(m)
    codes = p.span(0x239, 0x23D)
    array = lambda: [same(op) for op in codes]
    out = []
    for k in range(5, NAME):
        out += spare(5, k) + array() + ops(k, "setitem")
    out += ops(var(5), 8, ">>", 0, "==", Op(0x0D, [0], p.at[0x23F]), "jump unless")
    for k in range(NAME):
        out += ops(LETTERS.index(DEFAULT.ljust(NAME)[k])) + array() + ops(k, "setitem")
    p.insert(0x23F, out)
    p.cut(0x24B, 0x253)
    p.insert(0x253, [op for k in range(NAME) for op in array() + ops(k, "getitem")])
    p.argc(0x255, 5, NAME)


def slot(m):
    p = Patch(m)
    reader = p.at[0xFE]
    new = [var(n) for n in (5, 6, 7, 8, 9)] + [op for k in range(5, NAME) for op in spare(2, k)]
    p.cut(0xF8, 0xFE)
    p.insert(0xFE, ops(var(2), 8, ">>", 0, "==", Op(0x0D, [0], new[0]), "jump unless",
                       *(LETTERS.index(c) for c in DEFAULT.ljust(NAME)), Op(0x0D, [0], reader), "jump") + new)
    p.argc(0x100, 5, NAME)


def game_data(m):
    p = Patch(m)
    p.number(0xC7, 5, NAME)


SCRIPTS = {
    "Menu_Name": {"main": name_entry},
    "Rpg_Password": {"main": password_entry},
    "Menu_SaveLoad": {"disp_slot": slot, "loadData": load_game, "saveData": save_game},
    "Menu_Status": {"main": plate(0xC2, 0xD5)},
    "Menu_Waza": {"main": plate(0xB3, 0xC7)},
    "PersonParamSub": {"PersonParamSub": plate(0x119, 0x12D)},
    "GameData": {"GameData": game_data},
}
# The pack members that hold those classes. The build rewrites each one, with or without text rows in it.
MEMBERS = tuple((stem, "script.ifb") for stem in ("Main_Menu", "Main_System", "Main_Walk", "System"))


def patch_class(cls):
    """Patch one script class in place. True if it was one of ours."""
    todo = dict(SCRIPTS.get(cls.name.decode("cp932"), {}))
    if not todo:
        return False
    parents, fields, methods = read(cls.code)
    for m in methods:
        patch = todo.pop(cls.strings[m.name].decode("cp932"), None)
        if patch:
            patch(m)
    if todo:
        raise ValueError(f"{cls.name}: no methods {list(todo)}")
    cls.code = write(parents, fields, methods)
    return True


# transMoji and transMoji8: r4 arguments (8 bytes each, value second), fp zero, the table's holder and the text buffer
# in the registers named below. After either, the original takes the text from the buffer; an empty one becomes NG,
# which the scripts refuse. The code after the loop wants r4 = 1, r6 = the string pool, r7 = 0.
LOOP = """
    cmp {holder}, #0
    ldrne r9, [{holder}]
    moveq r9, r11
    mvn r6, #0
    mov r3, #0
    mov r7, #0x20
next:
    add r1, r4, r3, lsl #3
    ldr r1, [r1, #4]
    add r1, r9, r1, lsl #1
    ldrb r1, [r1, #0xc]
    {letters}
    strb r1, [{buffer}, r3]
    cmp r1, #0x20
    movhi r6, r3
    add r3, r3, #1
    cmp r3, #{count}
    blt next
    adds r6, r6, #1
    mov r7, #0
    strb r7, [{buffer}, r6]
    moveq r1, #0x4e
    strbeq r1, [{buffer}]
    moveq r1, #0x47
    strbeq r1, [{buffer}, #1]
    strbeq r7, [{buffer}, #2]
    mov r4, #1
"""
# Passwords match in any case: the first letter of each word goes to a capital, the others to small letters.
CAPITALS = """
    orr r12, r1, #0x20
    sub lr, r12, #0x61
    cmp lr, #26
    bhs store
    cmp r7, #0x20
    movne r1, r12
    biceq r1, r12, #0x20
store:
    mov r7, r1
"""
# writeSyujinkou's per-letter loop (0x02085B3C..0x02085BE4, 42 instructions): 7 pixels wide per letter so eight
# letters span 56 pixels centred inside the 64x16 plate (columns 4..59, clearing the 3-pixel panel frame).
# On entry: r0 = index (0..r4-1), r1 = ptr to moji handle ptr, r3 = code (0..209), r4 = length,
# r5 = start_px = (64 - 7*r4) >> 1, r8 = /21 magic (0x30c30c31), [sp, #0x12c] = plate_base + 0x40.
PLATE_LOOP = """
    smull r2, fp, r8, r3
    mov fp, fp, asr #2
    mov sb, #21
    mul r7, fp, sb
    sub sb, r3, r7
    add sb, sb, sb, lsl #1
    mov r7, #12
    mul r3, fp, r7
    ldr r1, [r1]
    cmp r1, #0
    ldrne r6, [r1]
    moveq r6, #0
    add r6, r6, #0x4c
    add r6, r6, sb, lsl #1
    mov r1, #7
    mla r7, r0, r1, r5
    ldr r10, [sp, #0x12c]
    mov r2, #0
row:
    add r8, r3, r2
    add r8, r6, r8, lsl #7
    add r9, r10, r2, lsl #5
    mov r1, #0
px:
    ldrb fp, [r8, r1, lsr #1]
    tst r1, #1
    movne fp, fp, lsr #4
    ands fp, fp, #0xf
    moveq fp, #1
    add ip, r7, r1
    ldrb lr, [r9, ip, lsr #1]
    tst ip, #1
    biceq lr, lr, #0x0f
    orreq lr, lr, fp
    bicne lr, lr, #0xf0
    orrne lr, lr, fp, lsl #4
    strb lr, [r9, ip, lsr #1]
    add r1, r1, #1
    cmp r1, #7
    blt px
    add r2, r2, #1
    cmp r2, #12
    blt row
    mov r0, r0
"""
PLATE = (0x02085B3C, 0x02085BE4, 0xE0CB2398, PLATE_LOOP)
# (address, original word, new instruction). The first three raise the argument counts the natives are registered with;
# the rest is writeSyujinkou: 8 letters of 7 pixels instead of 5 of 12, counted by the byte.
WORDS = [
    (0x0207E1A8, 0xE3A03005, "mov r3, #8"),
    (0x0207E2AC, 0xE1A03001, "mov r3, #13"),
    (0x020795B0, 0xE3A03006, "mov r3, #9"),
    (0x02085AD4, 0xE590002C, "ldr r0, [r0, #0x44]"),
    (0x02085ADC, 0xE0800FA0, "mov r0, r0"),
    (0x02085AE0, 0xE1A040C0, "mov r4, r0"),
    (0x02085AE4, 0xE3540005, "cmp r4, #8"),
    (0x02085AE8, 0xC3A04005, "movgt r4, #8"),
    (0x02085AEC, 0xE3A0000C, "mov r0, #7"),
    (0x02085AF8, 0xE1A000C1, "asr r5, r1, #1"),
    (0x02085AFC, 0xE0810F20, "add r1, r2, #0x40"),
    (0x02085B00, 0xE1A00140, "str r1, [sp, #0x12c]"),
    (0x02085B04, 0xE2801040, "mov r0, r0"),
    (0x02085B14, 0xE0825001, "mov r0, r0"),
    (0x02085B28, 0xE28D2F4B, "mov r0, r0"),
    (0x02085B2C, 0xE7823100, "mov r0, r0"),
    (0x02085B30, 0xE28D2F4B, "mov r0, r0"),
    (0x02085B34, 0xE7923100, "mov r0, r0"),
]
BASE = 0x02000000
POOL = 0x02081B20  # a literal both loops load into r6: the string pool's address
# (first instruction after the table's holder is loaded, end of the room, its two first words, loop)
LOOPS = [(0x0208132C, 0x020813CC, (0xE3A07000, 0xE3500000), dict(holder="r0", buffer="r2", letters="", count=NAME)),
         (0x02081508, 0x020815A8, (0xE3A07000, 0xE3510000),
          dict(holder="r1", buffer="r0", letters=CAPITALS, count=PASSWORD))]


def patch_arm(arm):
    """On the unpacked ARM9."""
    import keystone
    ks = keystone.Ks(keystone.KS_ARCH_ARM, keystone.KS_MODE_ARM)
    asm = lambda text, at: bytes(ks.asm(text, at)[0])
    for at, old, new in WORDS:
        if unpack_from("<I", arm, at - BASE)[0] != old:
            raise ValueError(f"{at:#x} is {unpack_from('<I', arm, at - BASE)[0]:#x}")
        arm[at-BASE:at-BASE+4] = asm(new, at)
    start, end, old, loop = PLATE
    code = asm(loop, start)
    if unpack_from("<I", arm, start - BASE)[0] != old or len(code) != end - start:
        raise ValueError(f"name plate loop moved from {start:#x}, or size {len(code)} != {end - start}")
    arm[start-BASE:end-BASE] = code
    if unpack_from("<I", arm, POOL - BASE)[0] != 0x020DFBC4:
        raise ValueError("string pool literal moved")
    for start, end, old, parts in LOOPS:
        if unpack_from("<II", arm, start - BASE) != old or unpack_from("<I", arm, end - BASE)[0] != 0xE595107C:
            raise ValueError(f"transMoji moved from {start:#x}")
        code = asm(LOOP.format(**parts), start)
        at = start + len(code)
        code += asm(f"ldr r6, [pc, #{POOL - at - 8}]", at) + asm(f"b #{end:#x}", at + 4)
        if start + len(code) > end:
            raise ValueError("text loop too long")
        arm[start-BASE:start-BASE+len(code)] = code


def main():
    from ndspy import codeCompression
    from ndspy.rom import NintendoDSRom
    from build import SOURCE
    from pack import unpack_archive
    import text_formats as fmt
    table()
    rom = NintendoDSRom(SOURCE.read_bytes())
    patch_arm(bytearray(codeCompression.decompress(rom.arm9)))
    seen = []
    for stem in ("Main_Menu", "Main_Walk", "Main_System", "System"):
        for name, block in unpack_archive(rom.getFileByName(f"data/{stem}.pack")):
            for cls in fmt.read_ifb(block) if name.endswith(".ifb") else ():
                if patch_class(cls):
                    read(cls.code)
                    seen.append(cls.name.decode())
    if sorted(seen) != sorted(SCRIPTS):
        raise ValueError(f"patched {seen}")
    print(f"keyboard: {len(set(LETTERS))-1} letters, {len(seen)} scripts and {len(WORDS)+len(LOOPS)} code places fit")


if __name__ == "__main__":
    sys.exit(main())
