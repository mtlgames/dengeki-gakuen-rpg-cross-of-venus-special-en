"""English text rules shared by the batches, the build and the reviews.

script/*.tsv keeps the English as the translator wrote it: plain text, no line breaks except a hard `\\n`, colour
codes and %NAME% copied from the Japanese. The build wraps it to the window (docs/boxes.tsv), restores the leading
<SE0> and turns breaks into the game's own code, so an edit never has to undo old line breaks.
"""
import re
import unicodedata
from functools import lru_cache

import marker
import narrow
from marker import windows

CODE = re.compile(r"<(?:BR|br|C[0-9A-F]|SE[01]|R[123])>|%NAME%|%s|\{(?:lf|tab)\}")
SYMBOLS = "♪☆★×→←○△■◎●□◇◆"  # full-width glyphs the message font draws in 12 px
NOVEL = "novel"
NAME_CELLS = 10  # five full-width letters; the English keyboard takes eight half-width ones
LIMITS = windows()
LIMITS["banner"] = (42, 3)
HARD = "\\n"
# Boxes whose text runs into a neighbour on its first line; the second number holds for the rest.
FIRST = {"purchase": 1, "card-join": 8}
# Boxes that keep the Japanese line count when it is lower than the window's: buttons sit below the text.
NOTICE = {"notice", "casino", "award", "purchase", "skill-description", "item-description"}


def group(row):
    """The row's text box, or None. I12224 is the name the encyclopedia looks for to put the player's there."""
    return "default" if row["id"] == "I12224" else marker.group(row)


@lru_cache(None)
def plain(text):
    """The Japanese as a reader sees it: ruby as base(ruby), ' / ' at line ends, no layout codes."""
    text = re.sub(r"<R2>(.*?)<R3>", r"(\1)", text).replace("<R1>", "").replace("<R3>", "")
    text = re.sub(r"<SE[01]>", "", text)
    if "{lf}" in text:
        lines = text.split("{lf}")
        out = lines[0]
        for last, line in zip(lines, lines[1:]):
            size = len(re.sub(r"\([ぁ-ゖァ-ヺー]+\)", "", last))
            out += (" / " if line[:1] in "　「『" or size < 14 else "") + line
        text = out
    text = re.sub("<BR>", " / ", text, flags=re.I).replace("{tab}", " ").replace("　", " ")
    return re.sub(" {2,}", " ", text).strip()


def ascii_form(text):
    """Japanese punctuation, digits and Latin letters as the English font has them."""
    text = text.replace("…", "...").replace("―", "-").replace("～", "~").replace("、", ",").replace("。", ".")
    text = text.replace("「", '"').replace("」", '"').replace("『", "'").replace("』", "'").replace("・", ".").replace("･", ".")
    text = text.replace("“", '"').replace("”", '"').replace("’", "'").replace("－", "-").replace("‐", "-")
    return "".join(c if c in SYMBOLS else unicodedata.normalize("NFKC", c) for c in text)


def punctuation(jp):
    """English for a line with no Japanese letters ('……！？'): one run of dots stays short."""
    text = ascii_form(plain(jp)).replace(" / ", " ")
    text = re.sub(r"\.{4,}", lambda m: "." * min(12, max(6, len(m[0]) // 2)), text)
    return re.sub(r"([!?]) (?=[!?])", r"\1", text).strip()


def cells(text):
    """Width in 6 px cells."""
    n = text.count("%NAME%")
    text = CODE.sub("", text)
    return n * NAME_CELLS + sum(2 if c in SYMBOLS else 1 for c in text)


def cap(box, line):
    width, _ = LIMITS[box]
    if box == "dialogue" and line == 2:
        return 34
    return FIRST.get(box, width) if line == 0 else width


def max_lines(box, jp=""):
    height = LIMITS[box][1]
    if box in NOTICE and jp:
        height = min(height, max(2 if height > 1 else 1, len(re.findall("<BR>", jp, re.I)) + 1))
    if box == "skill-description" and jp == "技の説明":
        height = 1
    return height


def narrow_limit(box):
    return narrow.SPEAKER_CAP if box == "speaker" else cap(box, 0)


def narrowed(box, text):
    """A name too wide for its list in the normal letters, but not in the narrow ones of tools/narrow.py."""
    return (box in narrow.NAMES and HARD not in text and cells(text) > narrow_limit(box)
            and narrow.fitted(text, 6*narrow_limit(box)) is not None)


def wrap(box, text):
    """Lines as drawn. A word longer than the line stays whole, so the width check reports it."""
    if narrowed(box, text):
        return [text]
    lines = []
    for part in text.split(HARD):
        cur, first = "", len(lines)
        for word in re.findall(r"\S+|^ +", part) or [""]:
            trial = cur + (" " if cur.strip() else "") + word if cur else word
            if cur and cells(trial) > cap(box, len(lines)):
                lines.append(cur)
                cur = word
            else:
                cur = trial
        lines.append(cur)
        # any single-word last line pulls its neighbour down when it fits
        if " " not in cur and len(lines) > first + 1 and lines[-2].count(" ") > 1:
            head, _, word = lines[-2].rpartition(" ")
            if head.strip() and cells(word + " " + cur) <= cap(box, len(lines) - 1):
                lines[-2:] = [head, word + " " + cur]
    if text.endswith(" "):  # "Slot " before a number the game draws
        lines[-1] += " "
    return lines


def layout_problems(box, text, jp=""):
    if narrowed(box, text):
        return []
    lines, out = wrap(box, text), []
    most = max_lines(box, jp)
    if len(lines) > most:
        room = sum(cap(box, i) for i in range(most))
        out.append(f"{len(lines)} lines, box holds {most} (~{room} letters, text has {cells(text)})")
    for i, line in enumerate(lines[:most]):
        if cells(line) > cap(box, i):
            out.append(f"line {i + 1} is {cells(line)} wide, limit {cap(box, i)}: {line!r}")
    return out


def encode(row, text, box=None):
    """Bytes the game stores for this row."""
    box = box or group(row)
    lines = wrap(box, text)
    if row["id"][0] == "T":
        return "\n".join(lines).encode("utf-16le")
    if box == NOVEL:
        return "\n".join(lines).encode("ascii")
    out = re.match(r"(?:<SE[01]>)?", row["jp"])[0].encode()
    if narrowed(box, text):
        return out + narrow.encode(text, 6*narrow_limit(box))
    body = "<BR>".join(lines)
    at = 0
    for m in CODE.finditer(body):
        out += body[at:m.start()].replace("<", "\x7f").encode("cp932") + m[0].encode()
        at = m.end()
    return out + body[at:].replace("<", "\x7f").encode("cp932")
