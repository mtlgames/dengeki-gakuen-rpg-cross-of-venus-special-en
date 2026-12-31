"""Export build/strings.tsv, build/text.tsv, and msgview string lists for Phase 8 QA and coverage.

    python -X utf8 tools/qa_export.py

Outputs:
  build/strings.tsv      id<TAB>hex_id for every display string (deterministic: prefix_code<<16 | num)
  build/text.tsv         id<TAB>group<TAB>jp<TAB>en for qa_gate.py --export and boxes.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from english import rows
import entext
import marker

PREFIX_HEX = {"A": 0x01, "B": 0x02, "I": 0x03, "M": 0x04, "T": 0x05}


def hex_id(sid: str) -> str:
    return f"{(PREFIX_HEX[sid[0]] << 16) | int(sid[1:]):06X}"


def export_all() -> tuple[int, int]:
    build_dir = ROOT / "build"
    build_dir.mkdir(exist_ok=True)
    strings_lines = ["# id\thex_id"]
    text_lines = ["id\tgroup\tjp\ten"]
    n_strings = 0
    for row in rows():
        if row["kind"] == "data":
            continue
        box = entext.group(row)
        if not box:
            continue
        sid = row["id"]
        strings_lines.append(f"{sid}\t{hex_id(sid)}")
        n_strings += 1
        if box == "banner":
            continue
        jp = marker.visible(row["jp"]).replace("\n", r"\n").replace("\t", " ")
        en_raw = row["en"] or row["jp"]
        en_wrapped = "\n".join(entext.wrap(box, en_raw)) if row["en"] else en_raw
        en = marker.visible(en_wrapped).replace("\n", r"\n").replace("\t", " ")
        text_lines.append(f"{sid}\t{box}\t{jp}\t{en}")
    (build_dir / "strings.tsv").write_text("\n".join(strings_lines) + "\n", encoding="utf-8")
    (build_dir / "text.tsv").write_text("\n".join(text_lines) + "\n", encoding="utf-8")
    return n_strings, len(text_lines) - 1


def write_msgview_list(out_path: Path, groups: set[str] | None = None) -> int:
    """Write id<TAB>hex_id<TAB>hex_bytes for msgview.lua (all player-reachable NSC_Message strings)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# id\thex_id\thex_bytes"]
    for row in rows():
        if row["kind"] == "data":
            continue
        box = entext.group(row)
        if not box or box in ("debug", "cursor", "banner"):
            continue
        if groups is not None and box not in groups:
            continue
        if not row["en"]:
            continue
        encoded = entext.encode(row, row["en"], box)
        lines.append(f"{row['id']}\t{hex_id(row['id'])}\t{encoded.hex()}")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(lines) - 1


def write_cover_lookup(out_path: Path) -> int:
    """Write hex_bytes<TAB>hex_id for live textlog.lua (matching rendered bytes back to string IDs)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    for row in rows():
        if row["kind"] == "data":
            continue
        box = entext.group(row)
        if not box or box in ("debug", "cursor", "banner"):
            continue
        if not row["en"]:
            continue
        encoded = entext.encode(row, row["en"], box)
        lines.append(f"{encoded.hex()}\t{hex_id(row['id'])}")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(lines)


if __name__ == "__main__":
    ns, nt = export_all()
    print(f"build/strings.tsv: {ns} rows; build/text.tsv: {nt} rows")
