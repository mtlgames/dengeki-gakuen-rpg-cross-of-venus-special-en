"""Phase 8 QA tour for Dengeki Gakuen RPG: Cross of Venus Special (NDS).

Runs every scene, menu, flow screen, stress save, 3D map sign/poster, password door,
errand, Boss Rush, Dump minigame, battle result, chapter intro, and video from cold boots
(via pool.py), producing readable contact sheets at --div 1 (and --zoom 2 text-box / HUD
crops) for vqa.py and qa_gate.py.

Usage:
  python -X utf8 tools/qa_tour.py --rom build/dengeki_sp_en.nds --out work/qa/tour --jobs 6
  python -X utf8 tools/qa_tour.py --rom rom/dengeki_sp.nds --out work/qa/tour_jp --jobs 6
  python -X utf8 tools/qa_tour.py --rom build/dengeki_sp_en.nds --out work/qa/tour --scenes ch01 shop_card
  python -X utf8 tools/qa_tour.py --rom build/dengeki_sp_en.nds --out work/qa/tour --cover work/qa/cover --jobs 6
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from skill import SCRIPTS
sys.path.append(SCRIPTS)
import pool as pool_mod
import keyboard

PY = [sys.executable, "-X", "utf8"]
EMU = str(Path(SCRIPTS) / "emu.py")
SHEET = str(Path(SCRIPTS) / "sheet.py")
WARP = "tools/debug/warp.lua"
TEXTLOG = "tools/debug/textlog.lua"

ATTACK = "380 -;30 right;" + "5 a;8 -;" * 140
STOCK = "280 -;4 down;80 -;4 down;80 -;4 a;"
# Special's title menu needs `start` to skip logo/title prompt, then Continue -> Slot 1 -> Yes -> A
SAV_LOAD = "900 -;6 start;120 -;6 a;120 -;6 down;30 -;6 a;140 -;6 a;60 -;6 left;30 -;6 a;180 -;6 a;220 -"


def type_route(text: str) -> str:
    """D-pad + A sequence to type `text` on keyboard page 0 (starts at row 0, col 0 = 'A')."""
    r, c = 0, 0
    steps = []
    for ch in text:
        pos = keyboard.LETTERS.index(ch)
        if pos >= 105:
            raise ValueError(f"{ch!r} is not on page 0")
        tr, tc = divmod(pos, 15)
        while r < tr:
            steps.append("4 down;8 -")
            r += 1
        while r > tr:
            steps.append("4 up;8 -")
            r -= 1
        while c < tc:
            steps.append("4 right;8 -")
            c += 1
        while c > tc:
            steps.append("4 left;8 -")
            c -= 1
        steps.append("4 a;10 -")
    return ";".join(steps)


def build_jobs(is_en: bool) -> list[dict]:
    """Return all tour job specs. Every job produces identical sheet names for EN and JP."""
    jobs: list[dict] = []

    def add(name: str, *, scene: str | None = None, frames: int = 900,
            extra: str = "", route: str = "", shots: list[int] | None = None,
            sav: str | None = None, vars_: list[str] | None = None,
            debugger: bool = False, cols: int = 3,
            sheet_crop: str | None = None, sheet_zoom: int = 1,
            dialogue_crop: bool | str = False, crops: list[tuple[int, str]] | None = None,
            special: str | None = None):
        jobs.append({
            "name": name, "scene": scene, "frames": frames, "extra": extra,
            "route": route, "shots": shots or [], "sav": sav,
            "vars": vars_ or [], "debugger": debugger, "cols": cols,
            "sheet_crop": sheet_crop, "sheet_zoom": sheet_zoom,
            "dialogue_crop": dialogue_crop, "crops": crops or [],
            "special": special,
        })

    # === 1. Title, Name Entry, 4-Difficulty Config, Save/Load, Flow ===
    add("title", scene="title", frames=500,
        extra="90 -;6 a;60 -;6 down;30 -;6 down;30 -",
        shots=[160, 320, 420], cols=3)

    # Name entry: ABC page, QWERTY page, type 8 letters + confirm
    add("name_entry", scene="name_entry", frames=1550,
        extra="40 -;6 select;60 -;6 select;60 -;" + type_route("Dengeki8") + ";30 -;6 start;60 -",
        shots=[400, 480, 1400, 1500], cols=2)

    # Name roundtrip: type 8-letter name -> confirm Yes -> opening dialogue with %NAME%
    add("name_roundtrip", scene="name_entry", frames=2800,
        extra="40 -;" + type_route("TestName") + ";30 -;6 start;60 -;6 left;30 -;6 a;600 -;" + "6 a;90 -;" * 8,
        shots=[1300, 1400, 2000, 2200, 2400, 2600], cols=3, dialogue_crop=True)

    # 4-difficulty env config: navigate to Difficulty (row 4) and light Easy, Normal, Hard, Dengeki!
    add("env_config", scene="env_config", frames=1050,
        extra="100 -;6 down;30 -;6 down;30 -;6 down;30 -;6 down;30 -;6 left;60 -;6 right;60 -;6 right;60 -;6 right;60 -",
        shots=[440, 620, 700, 770, 840, 960], cols=3)

    add("key_config", scene="key_config", frames=700,
        shots=[620], cols=1, sheet_crop="0,0,256,192", sheet_zoom=2)

    add("load_screen", route="900 -;6 start;120 -;6 a;120 -;6 down;30 -;6 a;160 -;6 a;100 -;6 b;80 -;6 x;100 -",
        frames=1750, sav="work/saves/stress_max.dsv",
        shots=[1300, 1430, 1680], cols=1, sheet_crop="0,0,256,192", sheet_zoom=2)

    add("save_screen", scene="save_screen", frames=1350,
        extra="80 -;6 a;100 -",
        shots=[1060, 1260], cols=2)

    add("gameover_flow", scene="gameover", frames=320,
        shots=[240, 300], cols=2)

    add("to_be_continue", scene="to_be_continue", frames=320,
        shots=[240, 300], cols=2)

    add("levelup", scene="levelup", frames=950,
        extra="200 -;6 a;60 -;6 down;30 -;6 a;60 -;6 down;40 -;6 down;40 -;6 down;40 -;6 a;90 -",
        shots=[260, 480, 740, 880], cols=1, sheet_crop="0,0,256,192", sheet_zoom=2)

    add("ending", scene="ending", frames=3200,
        shots=[650, 1000, 1400, 1800, 2200, 2700], cols=3)

    # === 2. Stress Saves (max & min) ===
    # Load -> Field (HUD money/coins/playtime!) -> Pause Menu -> Item -> Key Items -> Formation -> Waza -> Status -> Save
    stress_route = (
        SAV_LOAD + ";"
        "60 -;"               # ~1870: field with bottom HUD
        "6 x;90 -;"           # ~1965: pause menu
        "6 a;90 -;"           # ~2060: item menu (consumables)
        "6 right;90 -;"       # ~2155: key items
        "6 b;90 -;"           # ~2250: back to pause menu
        "6 down;30 -;6 a;90 -;"             # ~2375: formation
        "6 b;90 -;"                         # ~2470: back
        "6 down;30 -;6 a;90 -;6 a;90 -;"    # ~2690: waza (hero 0 = WWWWWWWW plate!)
        "6 b;60 -;6 b;90 -;"                # ~2850: back
        "6 down;30 -;6 a;90 -;6 a;90 -;"    # ~3070: status (hero 0 = WWWWWWWW plate + Lv99 + 9999 stats!)
        "6 r;90 -;6 r;90 -;"                # ~3260: party member status
        "6 b;60 -;6 b;90 -;"                # ~3420: back
        "6 right;30 -;6 down;30 -;6 a;100 -"  # ~3590: save screen
    )
    add("stress_max_menus", route=stress_route, frames=4000,
        sav="work/saves/stress_max.dsv",
        shots=[1300, 1900, 2000, 2100, 2200, 2440, 2750, 3260, 3680], cols=3,
        crops=[
            (1300, "0,0,256,192"),    # Load slot: WWWWWWWW, LV 99, Ch 5 widest title, 99:59:59
            (1900, "0,332,256,52"),   # Bottom HUD: 999999 yen, 9999 coins, 99:59:59
            (2750, "0,0,256,192"),    # Waza screen: WWWWWWWW plate + skills
            (3260, "0,0,256,192"),    # Status screen: WWWWWWWW plate + 9999/999 stats
        ])

    add("stress_min_menus", route=stress_route, frames=4000,
        sav="work/saves/stress_min.dsv",
        shots=[1300, 1900, 2000, 2100, 2750, 3260], cols=3,
        crops=[
            (1300, "0,0,256,192"),    # Load slot: A, LV 1, 00:01:05
            (1900, "0,332,256,52"),   # Bottom HUD: 0 yen, 0 coins, 00:01:05
            (3260, "0,0,256,192"),    # Status screen: A plate + LV 1
        ])

    # Stress max cards (cold boot -> Load -> Pause -> Card Menu -> Core/Unit/Ability lists -> Filter -> Deck)
    stress_cards_route = (
        SAV_LOAD + ";"
        "60 -;6 x;90 -;"               # pause menu
        "6 right;30 -;6 a;120 -;"      # card menu (top-right = Dengeki Cards!)
        "6 a;100 -;"                   # Card List (Core cards: widest narrow names!)
        "6 down;40 -;6 down;40 -;"     # scroll Core cards
        "6 r;80 -;"                    # Unit cards (widest narrow names!)
        "6 r;80 -;"                    # Ability cards (widest narrow names!)
        "6 y;80 -;"                    # Filter popup!
        "6 b;60 -;6 b;80 -;"           # back to Card Menu
        "6 right;30 -;6 a;100 -;"      # Generate
        "6 b;80 -;6 right;30 -;6 a;100 -;"  # Growth
        "6 b;80 -;6 right;30 -;6 a;100 -"   # Deck
    )
    add("stress_max_cards", route=stress_cards_route, frames=3500,
        sav="work/saves/stress_max.dsv",
        shots=[2240, 2340, 2500, 2600, 2680, 2940, 3140, 3360], cols=4,
        crops=[
            (2240, "0,0,256,192"),    # Core cards narrow list
            (2240, "0,192,256,192"),  # Core card description
            (2600, "0,0,256,192"),    # Ability cards narrow list
            (2680, "0,0,256,192"),    # Filter popup
        ])

    # === 3. Pause Submenus, Cards, Shops, Library, Tutorials, Casino, Minigames (1..4), Boss Rush, Zukan ===
    add("menu_option", scene="menu_option", frames=500,
        extra="100 -;6 down;30 -;6 down;30 -",
        shots=[300, 440], cols=2)

    add("menu_status_all", scene="menu_status", frames=1900,
        vars_=["PARTY=1", "PLAYER={24,24,24,24,24,24,24,24}" if is_en else "PLAYER={0,1,2,3,4}"],
        extra="130 -;" + "4 r;100 -;" * 11,
        shots=[1020, 1420, 1760], cols=1, sheet_crop="0,0,256,228", sheet_zoom=2)

    add("card_menu_flows", scene="card_menu", frames=1550,
        vars_=["CARDS=1", "GROW=1"],
        extra="260 -;4 right;50 -;4 right;80 -;4 a;100 -;4 a;100 -;4 a;120 -;4 left;80 -;4 a",
        shots=[1060, 1260, 1450], cols=1, sheet_zoom=2)

    add("card_menu_stock", scene="card_menu", frames=1450,
        vars_=["CARDS=1"],
        extra=STOCK + "100 -;4 y;90 -;4 b;60 -;4 down;60 -;4 down;80 -",
        shots=[1050, 1400], cols=1, sheet_zoom=2)

    add("shop_item", scene="shop_item", frames=1250,
        extra="90 -;6 a;100 -;6 a;80 -;6 a;90 -;6 b;60 -;6 b;60 -;6 down;30 -;6 a;100 -",
        shots=[580, 680, 770, 1140], cols=1, sheet_crop="0,0,256,192", sheet_zoom=2)

    add("shop_card", scene="shop_card", frames=1550,
        extra="160 -;6 a;100 -;6 a;80 -;6 a;80 -;6 b;60 -;6 b;60 -;6 down;30 -;6 a;90 -;6 b;60 -;6 down;30 -;6 a;90 -",
        shots=[520, 720, 1140, 1420], cols=1, sheet_crop="0,0,256,192", sheet_zoom=2)

    add("library", scene="library", frames=950,
        vars_=["FAST=1"],
        extra="160 -;6 a;140 -",
        shots=[680, 880], cols=1, sheet_crop="0,0,256,192", sheet_zoom=2)

    add("bookshelf", scene="bookshelf", frames=1100,
        extra="90 -;6 right;40 -;6 right;40 -;6 right;40 -;6 right;40 -",
        shots=[760, 880, 1020], cols=1, sheet_crop="0,0,256,192", sheet_zoom=2)

    add("tutorials", scene="tutorials_dir", frames=1200,
        extra="260 -;" + "6 down;24 -;" * 14 + "80 -;6 a;80 -;6 a;80 -",
        shots=[240, 740, 960], cols=1, sheet_crop="0,192,256,192", sheet_zoom=2)

    add("casino", scene="casino", frames=1500,
        vars_=["FAST=1"],
        extra="140 -;6 a;120 -;6 b;80 -;6 down;30 -;6 a;120 -;6 b;80 -;6 down;30 -;6 a;120 -;6 a;100 -",
        shots=[680, 1040, 1420], cols=1, sheet_crop="0,0,256,192", sheet_zoom=2)

    add("minigame_1", scene="minigame_1", frames=900,
        extra="100 -;6 a;90 -", shots=[600, 820], cols=2)
    add("minigame_2", scene="minigame_2", frames=900,
        extra="100 -;6 a;90 -", shots=[600, 820], cols=2)
    add("minigame_3", scene="minigame_3", frames=900,
        extra="100 -;6 a;90 -", shots=[600, 820], cols=2)

    # Special's new minigame_4: Dump (rules, bet confirm, dealing cards, playing a round!)
    add("minigame_4", scene="minigame_4", frames=2400,
        extra="240 -;6 a;90 -;6 a;120 -;6 a;120 -;6 left;30 -;6 a;220 -;6 a;120 -;6 a;160 -;6 a;160 -;6 a;160 -;6 a;160 -",
        shots=[320, 620, 740, 1080, 1420, 1900], cols=2, dialogue_crop="0,108,256,84")

    # Special's Editorial Office Boss Rush (mn31_00 Boss Select list + confirm!)
    add("boss_rush", scene="boss_rush", frames=960,
        extra="60 -;6 down;30 -;6 down;30 -;6 a;120 -",
        shots=[400, 560, 720], cols=1, sheet_crop="0,0,256,192", sheet_zoom=2)

    # Encyclopedias: page through multiple covers, cards, and Scene Replay!
    add("zukan_book", scene="zukan_book", frames=1800,
        extra="80 -;6 down;50 -;6 down;50 -;6 b;60 -;6 r;60 -;6 a;80 -;6 down;50 -;6 a;80 -",
        shots=[1120, 1280, 1460, 1660], cols=2)

    add("zukan_char", scene="zukan_char", frames=1700,
        extra="100 -;6 r;100 -;6 r;100 -;6 a;100 -",
        shots=[1100, 1280, 1520], cols=1, sheet_zoom=2)

    add("zukan_card", scene="zukan_card", frames=1800,
        extra="80 -;6 down;50 -;6 r;80 -;6 b;60 -;6 r;60 -;6 a;80 -;6 b;60 -;6 r;60 -;6 a;80 -",
        shots=[1040, 1480, 1720], cols=1, sheet_zoom=2)

    add("zukan_event", scene="zukan_event", frames=1300,
        extra="60 -;6 right;80 -",
        shots=[1060, 1220], cols=2)

    # === 4. Battles, Results, Drops, 3D Maps, Signs/Posters, Password Door, Errands ===
    add("battle_normal", scene="battle_normal", frames=1250,
        vars_=["GOD=1"],
        extra="120 -;30 right;5 a;10 -;5 a;10 -;5 a;10 -;5 x;60 -;5 start;80 -",
        shots=[780, 960, 1120, 1220], cols=2,
        crops=[
            (780, "0,192,256,192"),
            (1120, "0,192,256,192"),
        ])

    add("battle_boss_victory", scene="battle_boss", frames=2800,
        vars_=["GOD=1", "DROP=501"], debugger=True,
        extra=ATTACK,
        shots=[2150, 2400, 2650], cols=1, sheet_crop="0,0,256,192", sheet_zoom=2)

    # 3D School classroom (chalkboard + drinks) & Youko travel selector
    add("map_school", scene="map_school", frames=900,
        extra="60 -;40 right;20 -;40 up;20 -;40 left;20 -",
        shots=[660, 740, 840], cols=1, sheet_crop="0,0,256,228", sheet_zoom=2)

    add("travel", scene="travel", frames=1050,
        vars_=["FAST=1"],
        extra="120 -;6 a;90 -;6 a;90 -;6 down;40 -;6 down;40 -",
        shots=[520, 720, 960], cols=1, sheet_crop="0,0,256,192", sheet_zoom=2)

    # 3D Sonohara Middle School gate (front + back faces) & GUTS stone
    add("map_ch01_gate", scene="map_ch01_gate", frames=1000,
        vars_=["NOENC=1"],
        extra="140 -;60 down;30 -;60 left;30 -;60 up;30 -;60 right;30 -",
        shots=[280, 460, 660, 860], cols=2)

    # Bottom screen: R swaps STATUS / MAP and Fighters / Helpers; the labels must not move (the school hub has no swap)
    add("hud_swap", scene="map_ch01_gate", frames=700,
        vars_=["NOENC=1"],
        extra="140 -;6 r;120 -;6 r;120 -",
        shots=[280, 480, 680], cols=1, sheet_crop="0,192,256,192", sheet_zoom=2)

    # 3D Chapter 5 wall plates (EX, C, A, LI, BO, L, G)
    add("map_ch05_plates", scene="map_ch05_plates", frames=900,
        vars_=["NOENC=1"],
        extra="160 -;40 up;30 -;80 right;30 -;120 left;30 -",
        shots=[280, 460, 660, 840], cols=2)

    # 3D Chapter 6 floor puzzle (P A L M T O P) + OUT OF ORDER
    add("map_ch06_floor", scene="map_ch06_floor", frames=900,
        vars_=["NOENC=1"],
        extra="160 -;60 left;30 -;60 up;30 -;60 right;30 -",
        shots=[280, 460, 660, 840], cols=2)

    # Chapter 7 Meiou Manor password door: "Enter the password?" (defaults to No) -> left + A -> type "meioutei" -> unlock!
    ch07_pw_extra = (
        "180 -;6 left;30 -;6 a;100 -;"            # "Enter the password?" -> Yes -> keyboard opens
        + type_route("meioutei") + ";"            # type "meioutei" (tests case-insensitivity!)
        "30 -;6 start;60 -;6 left;30 -;6 a;140 -;6 a;80 -"  # confirm -> "Lock disengaged!"
    )
    add("map_ch07_pw", scene="map_ch07_pw", frames=2100,
        extra=ch07_pw_extra,
        shots=[320, 1480, 1980], cols=1, sheet_crop="0,0,256,192", sheet_zoom=2)

    # 3D Chapter 9 festival banner + classroom posters & Chapter 14 Comiket posters
    add("map_ch09_fest", scene="map_ch09_fest", frames=750,
        vars_=["NOENC=1"],
        extra="160 -;50 up;30 -;50 right;30 -",
        shots=[280, 480, 680], cols=1, sheet_crop="0,0,256,192", sheet_zoom=2)

    add("map_ch09_posters", scene="map_ch09_posters", frames=750,
        vars_=["NOENC=1"],
        extra="160 -;50 up;30 -;50 left;30 -",
        shots=[280, 480, 680], cols=3)

    add("map_ch14_comiket", scene="map_ch14_comiket", frames=900,
        vars_=["NOENC=1"],
        extra="160 -;50 up;30 -;60 right;30 -;60 left;30 -",
        shots=[280, 460, 660, 840], cols=2)

    # Three Special errands / optional hub quests (Holo wheat, Firo hat, Misaka duel)
    add("errand_horo", scene="errand_horo", frames=1200,
        vars_=["FAST=1"],
        extra="180 -;" + "6 a;90 -;" * 10,
        shots=[370, 560, 760, 960], cols=2, dialogue_crop=True)

    add("errand_firo", scene="errand_firo", frames=1200,
        vars_=["FAST=1"],
        extra="180 -;" + "6 a;70 -;" * 8,
        shots=[320, 480, 700, 920], cols=2, dialogue_crop=True)

    add("errand_misaka", scene="errand_misaka", frames=1200,
        vars_=["FAST=1"],
        extra="180 -;" + "6 a;90 -;" * 10,
        shots=[370, 560, 760, 960], cols=2, dialogue_crop=True)

    # === 5. All 16 Main Chapters + 3 S-Chapters (with dialogue --zoom 2 crops!) ===
    chapters = [f"ch{i:02d}" for i in range(1, 17)] + ["ch_s1_spice", "ch_s2_baccano", "ch_s3_inukami"]
    for idx, ch in enumerate(chapters):
        v = ["FAST=1"]
        if ch == "ch01":
            v.append("PLAYER={24,24,24,24,24,24,24,24}" if is_en else "PLAYER={0,1,2,3,4}")
        dcrop = "0,64,256,128" if ch == "ch16" else "0,108,256,84"
        if ch == "ch16":
            add(ch, scene=ch, frames=2100,
                vars_=v,
                extra="200 -;" + "6 a;90 -;" * 14,
                shots=[820, 1100, 1380, 1620, 1840, 2020], cols=3,
                dialogue_crop=dcrop)
        elif idx >= 4:
            add(ch, scene=ch, frames=1700,
                vars_=v,
                extra="200 -;" + "6 a;90 -;" * 10,
                shots=[640, 820, 1000, 1180, 1360, 1540], cols=3,
                dialogue_crop=dcrop)
        else:
            add(ch, scene=ch, frames=1550,
                vars_=v,
                extra="200 -;" + "6 a;90 -;" * 10,
                shots=[480, 680, 880, 1080, 1280, 1480], cols=3,
                dialogue_crop=dcrop)

    # === 6. Movies (In-game playback + decoded frames of opening and all 18 warps) ===
    add("movie_opening_live", scene="debug_menu", frames=6900,
        extra="240 -;4 right;12 -;4 down;12 -;4 a;160 -;4 y;6450 -",
        shots=[1260, 2100, 3360, 4200, 5040, 6300], cols=3)

    add("movie_warp01_live", scene="debug_menu", frames=980,
        extra="240 -;4 right;12 -;4 down;12 -;4 a;160 -;4 down;12 -;4 down;12 -;4 y;550 -",
        shots=[520, 640, 760, 880], cols=2)

    add("movie_warp06_live", scene="debug_menu", frames=1100,
        extra="240 -;4 right;12 -;4 down;12 -;4 a;160 -;" + "4 down;12 -;" * 7 + "4 y;550 -",
        shots=[620, 720, 860, 980], cols=2)

    add("movie_warp17_live", scene="debug_menu", frames=1300,
        extra="240 -;4 right;12 -;4 down;12 -;4 a;160 -;" + "4 down;12 -;" * 17 + "4 y;550 -",
        shots=[800, 920, 1040, 1160], cols=2)

    # Decoded video sheets (all 18 warps in 3 sheets of 6 + opening plates at 2x zoom in 4 sheets of 4)
    add("videos_warps_1", special="warps:0:6")
    add("videos_warps_2", special="warps:6:12")
    add("videos_warps_3", special="warps:12:18")
    add("videos_opening_1", special="opening:0:4")
    add("videos_opening_2", special="opening:4:8")
    add("videos_opening_3", special="opening:8:12")
    add("videos_opening_4", special="opening:12:16")

    return jobs


_VIDEO_LOCK = threading.Lock()


def make_video_sheet(rom_path: Path, out_dir: Path, spec: str) -> int:
    """Decode warp/opening frames directly from `rom_path` into a readable contact sheet."""
    import numpy as np
    from PIL import Image
    from ndspy.rom import NintendoDSRom
    import warp

    out_dir.mkdir(parents=True, exist_ok=True)
    with _VIDEO_LOCK:
        rom = NintendoDSRom.fromFile(str(rom_path))
        folder = rom.filenames["data"]

        if spec.startswith("warps:"):
            _, a, b = spec.split(":")
            all_names = sorted(n[4:-5] for n in folder.files if n.startswith("warp") and n.endswith(".mods"))
            names = all_names[int(a):int(b)]
            frames = [14, 40, 64, 96, 118]
            rows = []
            for v in names:
                raw = warp.decode(bytes(rom.files[folder.idOf(f"warp{v}.mods")]))
                rows.append(np.hstack(warp.to_rgb(raw, frames)))
            img = Image.fromarray(np.vstack(rows))
            img.save(out_dir / "sheet.png")
            return 0

        if spec.startswith("opening"):
            raw = warp.decode(bytes(rom.files[folder.idOf("opening.mods")]))
            tsv = ROOT / "gfx/video/opening.tsv"
            mids = []
            for line in tsv.read_text("utf-8").splitlines():
                if not line or line.startswith("#"):
                    continue
                parts = line.split("\t")
                if parts[0] in ("reading", "badge"):
                    continue
                try:
                    s, e = int(parts[1]), int(parts[2])
                    mid = (s + e) // 2
                    if 0 <= mid < len(raw):
                        mids.append(mid)
                except (ValueError, IndexError):
                    continue
            if ":" in spec:
                _, a, b = spec.split(":")
                mids = mids[int(a):int(b)]
            if not mids:
                return 0
            imgs = warp.to_rgb(raw, mids)
            zoomed = [np.asarray(Image.fromarray(im).resize((im.shape[1] * 2, im.shape[0] * 2), Image.NEAREST)) for im in imgs]
            Image.fromarray(np.vstack(zoomed)).save(out_dir / "sheet.png")
            return 0

    raise ValueError(f"unknown video spec: {spec}")


def run_sheet(*args: str) -> None:
    subprocess.run(PY + [SHEET, *args], cwd=ROOT, check=True, stdin=subprocess.DEVNULL)


def run_job(job: dict, rom_path: Path, out_root: Path, cover_root: Path | None) -> int:
    name = job["name"]
    sheet_dir = out_root / name
    sheet_dir.mkdir(parents=True, exist_ok=True)
    if job["special"]:
        return make_video_sheet(rom_path, sheet_dir, job["special"])

    run_dir = out_root / "_runs" / name
    if run_dir.exists():
        shutil.rmtree(run_dir, ignore_errors=True)
    run_dir.mkdir(parents=True, exist_ok=True)

    cmd = PY + [EMU, str(rom_path), "--out", str(run_dir), "--frames", str(job["frames"])]
    use_dbg = bool(job["debugger"])
    if job["scene"]:
        cmd += ["--script", WARP, "--var", f"SCENE='{job['scene']}'"]
    if job["extra"]:
        cmd += ["--var", f"EXTRA='{job['extra']}'"]
    if job["route"]:
        cmd += ["--route-str", job["route"]]
    if job["sav"]:
        cmd += ["--sav", job["sav"]]
    for v in job["vars"]:
        cmd += ["--var", v]
    if cover_root is not None:
        use_dbg = True
        cmd += ["--script", TEXTLOG, "--var", "COVER_MAP='work/qa/cover_map.tsv'"]
    if use_dbg:
        cmd += ["--debugger"]
    if job["shots"]:
        cmd += ["--shots", ",".join(str(s) for s in job["shots"])]

    timeout = max(180, int(job["frames"] * (0.25 if use_dbg else 0.08)))
    log_path = run_dir / "cmd.log"
    rc = pool_mod.run_cmd(cmd, str(log_path), timeout=timeout)
    if rc != 0:
        return rc

    if cover_root is not None and (run_dir / "log.txt").exists():
        cdir = cover_root / name
        cdir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(run_dir / "log.txt", cdir / "log.txt")

    frames_png = sorted(run_dir.glob("f[0-9]*.png"))
    if not frames_png:
        final = run_dir / "final.png"
        if final.exists():
            frames_png = [final]
    if not frames_png:
        return 1

    frame_args = [str(p) for p in frames_png]
    sheet_cmd = [*frame_args, "--cols", str(job["cols"]), "--out", str(sheet_dir / "sheet.png")]
    if job["sheet_crop"]:
        sheet_cmd += ["--crop", job["sheet_crop"]]
    if job["sheet_zoom"] > 1:
        sheet_cmd += ["--zoom", str(job["sheet_zoom"])]
    else:
        sheet_cmd += ["--div", "1"]
    run_sheet(*sheet_cmd)

    if job["dialogue_crop"]:
        crop_rect = job["dialogue_crop"] if isinstance(job["dialogue_crop"], str) else "0,108,256,84"
        run_sheet(*frame_args, "--crop", crop_rect, "--zoom", "2", "--cols", "2",
                  "--out", str(sheet_dir / "dialogue.png"))

    if job["crops"]:
        crop_dir = run_dir / "_crops"
        crop_dir.mkdir(exist_ok=True)
        crop_files = []
        for idx, (fnum, box) in enumerate(job["crops"]):
            src = run_dir / f"f{fnum:06d}.png"
            if src.exists():
                dst = crop_dir / f"c{idx:02d}.png"
                run_sheet(str(src), "--crop", box, "--zoom", "2", "--out", str(dst))
                crop_files.append(str(dst))
        if crop_files:
            run_sheet(*crop_files, "--div", "1", "--cols", "2",
                      "--out", str(sheet_dir / "crops.png"))

    return 0


def rom_digest(path: Path) -> str:
    h = hashlib.sha1()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", type=Path, default=ROOT / "build/dengeki_sp_en.nds")
    ap.add_argument("--out", type=Path, default=ROOT / "work/qa/tour")
    ap.add_argument("--cover", type=Path, help="Also log live TEXT <hex_id> into this coverage dir (slower: --debugger)")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--scenes", nargs="*", help="Run only these scene names")
    ap.add_argument("--force", action="store_true", help="Ignore skip markers")
    ap.add_argument("--list", action="store_true", help="List all scene names and exit")
    args = ap.parse_args(argv)

    is_en = args.rom.name != "dengeki_sp.nds"
    all_jobs = build_jobs(is_en)
    if args.list:
        for j in all_jobs:
            print(j["name"])
        return 0

    by_name = {j["name"]: j for j in all_jobs}
    if args.scenes:
        unknown = [s for s in args.scenes if s not in by_name]
        if unknown:
            sys.exit(f"Unknown scene(s): {', '.join(unknown)}")
        names = list(args.scenes)
    else:
        names = [j["name"] for j in all_jobs]

    if args.cover is not None:
        import qa_export
        qa_export.export_all()
        qa_export.write_cover_lookup(ROOT / "work/qa/cover_map.tsv")
        args.cover.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "build/strings.tsv", args.cover / "strings.tsv")

    args.out.mkdir(parents=True, exist_ok=True)
    rhash = rom_digest(args.rom)
    tour_hash = rom_digest(Path(__file__))

    def job_key(name: str) -> str:
        cov_tag = "cov1" if args.cover is not None else "cov0"
        return f"{rhash}:{tour_hash}:{cov_tag}:{name}"

    def marker_path(name: str) -> str:
        return str(args.out / "_markers" / f"{name}.done")

    if args.force:
        mdir = args.out / "_markers"
        if mdir.exists():
            for n in names:
                p = mdir / f"{n}.done"
                if p.exists():
                    p.unlink()

    print(f"QA tour: {len(names)} scenes, rom={args.rom}, out={args.out}, jobs={args.jobs}", flush=True)
    results = pool_mod.run_pool(
        names,
        lambda n: run_job(by_name[n], args.rom, args.out, args.cover),
        workers=args.jobs,
        key=job_key,
        marker=marker_path,
    )
    failed = [n for n, rc in results.items() if rc not in ("ok", "skipped")]
    if failed:
        print(f"FAILED ({len(failed)}): {', '.join(failed)}")
        return 1
    print(f"QA tour OK ({len(names)} scenes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
