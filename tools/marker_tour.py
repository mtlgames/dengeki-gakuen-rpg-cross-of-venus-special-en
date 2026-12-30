"""Cold boots for the marker gate. Output is disposable, including the states."""
from concurrent.futures import ThreadPoolExecutor
import subprocess
import sys

from build import ROOT

ROM = ROOT / "build/marker.nds"
WORK = ROOT / "work/qa/marker"
WARP = "tools/debug/warp.lua"
PY = [sys.executable, "-X", "utf8", "tools/skill.py"]
ATTACK = "380 -;30 right;" + "5 a;8 -;"*225
STOCK = "280 -;4 down;80 -;4 down;80 -;4 a;"
ASCII = "  " + "".join(map(chr, range(33, 127)))


def run(*cmd):
    subprocess.run([*PY, *cmd], cwd=ROOT, check=True)


def routes():
    yield "boot", None, 2400, "", "1610", ["--route", "tools/routes/boot.txt", "--smoke"]
    yield "book", "zukan_book", 980, "", "680,740", []
    yield "charlist", "zukan_char", 1250, "120 -;4 b;90 -;4 up;40 -;4 a", "620", []
    yield "buy", "shop_item", 850, "90 -;4 a;100 -;4 a;80 -;4 a", "580,680", []
    yield "cards", "shop_card", 800, "90 -;4 a;100 -;4 a;80 -;4 a", "580", []
    yield "key", "menu_item", 1120, "120 -;4 right;120 -;4 down", "", []
    yield "travel", "travel", 800, "", "", []
    yield "dump", "minigame_4", 700, "300 -;4 right;40 -;" + "4 a;80 -;"*4, "420,620", []
    yield "lvl", "levelup", 840, "250 -;" + "4 a;80 -;"*5, "", []
    yield "load", None, 1810, "", "", ["--sav", "work/saves/base_school.dsv",
        "--route-str", "900 -;6 start;120 -;6 a;120 -;6 down;30 -;6 a;140 -;6 a;370 -"]
    yield "friend", "menu_status", 1800, "130 -;" + "4 r;100 -;"*11, "1650", ["--var", "PARTY=1"]
    yield "stock", "card_menu", 1570, STOCK+"100 -;4 y", "", ["--var", "CARDS=1"]
    growth = ("260 -;4 right;50 -;4 right;80 -;4 a;100 -;4 a;100 -;4 a;"
              "120 -;4 left;80 -;4 a")
    yield "growth", "card_menu", 1880, growth, "1310,1370", ["--var", "CARDS=1", "--var", "GROW=1"]
    yield "ability", "card_menu", 1570, STOCK+"100 -;4 down;60 -;4 down;80 -", "", ["--var", "CARDS=1"]
    yield "special", "battle_boss", 1250, "380 -;30 right;" + "5 y;10 -;"*55, ",".join(map(str, range(800, 1240, 10))), []
    yield "combat", "battle_boss", 3410, ATTACK, ",".join(map(str, range(1850, 3390, 8))), [
        "--var", "DROP=501", "--debugger"]
    probes = WORK / "probes.tsv"
    # Literal '<' is escaped with DEL, so the parser sees no extra tags.
    glyphs = ASCII.translate({60: 127})
    strings = {
        "ascii": "<BR>".join(glyphs[i:i+32] for i in range(0, 96, 32)),
        "bounds": ("W"*37+"<BR>")*2+"W"*34,
        "name": "<SE0>%NAME%  Player name!<BR>Half a cell?<BR>OK!",
    }
    probes.write_text("".join(f"{k}\t{v.encode().hex()}\n" for k,v in strings.items()), "ascii")
    yield "probes", "ch01", 1800, "", "", ["--script", "tools/debug/msgview.lua", "--debugger",
            "--var", f"STRINGS_TSV='{probes.as_posix()}'", "--var", "HOLD_FRAMES=22"]


def route(args):
    name, scene, frames, extra, shots, flags = args
    out = WORK / name
    if scene:
        flags.extend(["--script", WARP, "--var", f"SCENE='{scene}'"])
    if extra:
        flags.extend(["--var", f"EXTRA='{extra}'"])
    if shots:
        flags.extend(["--shots", shots])
    run("emu.py", ROM, "--out", out, "--frames", str(frames), *flags)


def tour():
    WORK.mkdir(parents=True, exist_ok=True)
    run("scene_states.py", "regen", "tools/debug/scenes.tsv", "--rom", ROM,
        "--warp", WARP, "--out", WORK / "states", "--jobs", "4")
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(route, routes()))
