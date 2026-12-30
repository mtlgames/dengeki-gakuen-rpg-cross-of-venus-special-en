"""Script bytecode (.ifb): decode a class into instructions, edit them, and write them back with every jump re-aimed.

    python -X utf8 tools/ifb_asm.py PACK CLASS [METHOD]     listing (Main_Menu Menu_Name)
    python -X utf8 tools/ifb_asm.py --check                 every class of the cart decodes and re-assembles unchanged

Class body after the string pool (big-endian): u16 parents, u16 each; u16 fields, u16 each; u16 methods, each
u16 name, u16 arguments, u32 size, code. The stack machine's opcodes come from the interpreter in ITCM (0x01ffb9d4).
Numbers inside code are little-endian; a jump pushes a distance from its own first byte (0d/0e/0f), then 5d/5e/5f.
"""
from dataclasses import dataclass, field
from pathlib import Path
from struct import pack, pack_into, unpack_from
import sys

# opcode -> operand formats: b signed byte, h signed short, i signed long, s string index, j/J/K jump distance (1/2/4 bytes)
OPERANDS = {0x09: "b", 0x0A: "h", 0x0B: "i", 0x0C: "s", 0x0D: "j", 0x0E: "J", 0x0F: "K", 0x12: "s", 0x1F: "B", 0x2A: "B",
            0x35: "B", 0x40: "B", 0x4B: "B", 0x56: "B", 0x59: "s", 0x5A: "s", 0x6E: "ss", 0x71: "B", 0x72: "h", 0x74: "B",
            0x75: "h", 0x77: "ss"}
NAMES = {0x0C: "string", 0x12: "getfield", 0x13: "getitem", 0x59: "setprop", 0x5A: "op5a", 0x5B: "setitem", 0x5D: "jump",
         0x5E: "jump if", 0x5F: "jump unless", 0x60: "+", 0x61: "-", 0x62: "*", 0x63: "/", 0x64: "%", 0x65: "&", 0x66: "|", 0x68: "<<", 0x69: ">>",
         0x6E: "call", 0x10: "this", 0x70: "slot",0x71: "reserve", 0x73: "pop", 0x74: "drop", 0x77: "new", 0x78: "array", 0x79: "==", 0x7A: "!=",
         0x7B: "<", 0x7C: ">", 0x7D: "<=", 0x7E: ">=", 0x7F: "and", 0x80: "or", 0x81: "return"}
SIZE = {"b": 1, "B": 1, "j": 1, "h": 2, "s": 2, "J": 2, "i": 4, "K": 4}
FORMAT = {"b": "<b", "B": "<B", "j": "<b", "h": "<h", "s": "<H", "J": "<h", "i": "<i", "K": "<i"}


@dataclass(eq=False)
class Op:
    code: int
    args: list = field(default_factory=list)
    target: object = None  # the Op a jump leads to, or None for the end of the method

    @property
    def size(self):
        return 1 + sum(SIZE[f] for f in OPERANDS.get(self.code, ""))


@dataclass
class Method:
    name: int
    argc: int
    ops: list


END = Op(0)


def decode(code):
    ops, at, p = [], {}, 0
    while p < len(code):
        op, q = Op(code[p]), p + 1
        if not known(op.code):
            raise ValueError(f"unknown opcode {op.code:#x} at {p:#x}")
        for f in OPERANDS.get(op.code, ""):
            op.args.append(unpack_from(FORMAT[f], code, q)[0])
            q += SIZE[f]
        at[p] = op
        ops.append((p, op))
        p = q
    for p, op in ops:
        if op.code in (0x0D, 0x0E, 0x0F):
            aim = p + op.args[0]
            op.target = END if aim == len(code) else at.get(aim)
            if op.target is None:
                raise ValueError(f"jump at {p:#x} into {aim:#x}")
    return [op for _, op in ops]


def known(code):
    return code <= 0x81


def encode(ops):
    """Bytes of the ops. A jump that no longer reaches gets the longer form."""
    while True:
        at, p = {}, 0
        for op in ops:
            at[id(op)] = p
            p += op.size
        at[id(END)] = p
        longer = False
        for op in ops:
            if op.code in (0x0D, 0x0E, 0x0F):
                op.args = [at[id(op.target)] - at[id(op)]]
                if op.code == 0x0D and not -128 <= op.args[0] < 128:
                    op.code, longer = 0x0E, True
        if not longer:
            break
    out = bytearray()
    for op in ops:
        out.append(op.code)
        for f, value in zip(OPERANDS.get(op.code, ""), op.args, strict=True):
            out += pack(FORMAT[f], value)
    return bytes(out)


def read(code):
    """A class's code block -> (parents, fields, methods)."""
    p, lists = 0, []
    for _ in range(2):
        n = unpack_from(">H", code, p)[0]
        lists.append(list(unpack_from(f">{n}H", code, p + 2)))
        p += 2 + 2*n
    methods = []
    n = unpack_from(">H", code, p)[0]
    p += 2
    for _ in range(n):
        name, argc, size = unpack_from(">HHI", code, p)
        methods.append(Method(name, argc, decode(code[p+8:p+8+size])))
        p += 8 + size
    if p != len(code):
        raise ValueError(f"class code ends at {p:#x} of {len(code):#x}")
    return lists[0], lists[1], methods


def write(parents, fields, methods):
    out = b"".join(pack(f">{len(x)+1}H", len(x), *x) for x in (parents, fields)) + pack(">H", len(methods))
    for m in methods:
        code = encode(m.ops)
        out += pack(">HHI", m.name, m.argc, len(code)) + code
    return out


def push(n):
    if 0 <= n <= 8:
        return Op(n)
    return Op(0x09, [n]) if -128 <= n < 128 else Op(0x0A, [n]) if -32768 <= n < 32768 else Op(0x0B, [n])


def simple(name):
    return Op(next(c for c, n in NAMES.items() if n == name))


class Patch:
    """Edits to one method. Places are the byte offsets the unedited listing shows; later edits don't move them."""

    def __init__(self, method):
        self.ops = method.ops
        self.at, p = {}, 0
        for op in self.ops:
            self.at[p] = op
            p += op.size

    def number(self, p, old, new):
        op = self.at[p]
        if push(old).code != op.code or push(old).args != op.args:
            raise ValueError(f"no push {old} at {p:#x}")
        fresh = push(new)
        op.code, op.args = fresh.code, fresh.args

    def argc(self, p, old, new):
        if self.at[p].code != 0x6E or self.at[p].args[1] != old:
            raise ValueError(f"no call with {old} arguments at {p:#x}")
        self.at[p].args[1] = new

    def span(self, start, end):
        a, b = self.ops.index(self.at[start]), self.ops.index(self.at[end])
        return self.ops[a:b]

    def insert(self, p, ops):
        """Before the op at p. Jumps to p still skip what is inserted."""
        i = self.ops.index(self.at[p])
        self.ops[i:i] = ops

    def cut(self, start, end):
        gone = {id(op) for op in self.span(start, end)}
        if any(id(op.target) in gone for op in self.ops if op.target and id(op) not in gone):
            raise ValueError(f"a jump lands in {start:#x}..{end:#x}")
        self.ops[:] = [op for op in self.ops if id(op) not in gone]

    def repeat(self, start, end, index, more):
        """Copy the ops start..end once for each number in more, replacing the push at index."""
        group = self.span(start, end)
        spot = group.index(self.at[index])
        out = []
        for n in more:
            copy = [Op(op.code, list(op.args)) for op in group]
            copy[spot] = push(n)
            out += copy
        self.insert(end, out)


def listing(cls, wanted=None):
    text = lambda i: cls.strings[i].decode("cp932", "replace") if i < len(cls.strings) else f"#{i}"
    parents, fields, methods = read(cls.code)
    print("parents", [text(i) for i in parents], "fields", [text(i) for i in fields])
    for m in methods:
        if wanted and text(m.name) != wanted:
            continue
        print(f"\nmethod {text(m.name)}/{m.argc}")
        aims = {id(op.target) for op in m.ops if op.target}
        at, p = {id(END): "end"}, 0
        for op in m.ops:
            at[id(op)] = f"{p:04x}"
            p += op.size
        for op in m.ops:
            c = op.code
            if c <= 8:
                body = f"push {c}"
            elif c in (9, 10, 11):
                body = f"push {op.args[0]}"
            elif c in (13, 14, 15):
                body = f"to {at[id(op.target)]}"
            elif 0x16 <= c <= 0x1F:
                body = f"load arg{op.args[0] if c == 0x1F else c - 0x16}"
            elif 0x21 <= c <= 0x2A:
                body = f"load v{op.args[0] if c == 0x2A else c - 0x21}"
            elif 0x42 <= c <= 0x4B:
                body = f"store v{op.args[0] if c == 0x4B else c - 0x42}"
            else:
                args = [repr(text(a)) if f == "s" and i == 0 else str(a)
                        for i, (f, a) in enumerate(zip(OPERANDS.get(c, ""), op.args))]
                body = " ".join([NAMES.get(c, f"op{c:02x}"), *args])
            print(f"{'>' if id(op) in aims else ' '}{at[id(op)]} {c:02x}  {body}")


def main(argv):
    from ndspy.rom import NintendoDSRom
    from build import SOURCE
    from pack import unpack_archive
    import text_formats as formats
    rom = NintendoDSRom(SOURCE.read_bytes())
    if argv[:1] == ["--check"]:
        good, bad = 0, []
        for i, data in enumerate(rom.files):
            path = rom.filenames.filenameOf(i)
            for name, block in unpack_archive(bytes(data)) if path.endswith(".pack") else ():
                for cls in formats.read_ifb(block) if name.endswith(".ifb") else ():
                    try:
                        if write(*read(cls.code)) != cls.code:
                            raise ValueError("differs")
                        good += 1
                    except ValueError as error:
                        bad.append(f"{path}::{cls.name.decode()}: {error}")
        print(*bad[:20], sep="\n")
        print(good, "classes re-assemble unchanged,", len(bad), "not")
        return 1 if bad else 0
    for name, block in unpack_archive(bytes(rom.getFileByName(f"data/{argv[0]}.pack"))):
        for cls in formats.read_ifb(block) if name.endswith(".ifb") else ():
            if cls.name.decode() == argv[1]:
                listing(cls, argv[2] if len(argv) > 2 else None)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
