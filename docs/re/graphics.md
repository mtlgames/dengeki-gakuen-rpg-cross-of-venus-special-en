# Graphics Formats, Graphics-Text Survey, and FMVs

All findings below are **verified** by full-ROM parsing of all 11,441 `.iba`, 108 `.bpg`, and 7 UI `.ebp` files with 0
errors, pixel-level diffing of all 1,034 UI pack graphics against the base game (`CX9J`), visual inspection of rendered
contact sheets for every changed and new UI asset, and an `ocr_jp.py` backstop scan across all 198 changed/new UI PNGs.

## 1. Custom Graphics Formats (**verified**)

### A. UI `.ebp` (Raw Linear Bitmap + 16-Color RGBA Palette — 7 files, 7/7 OK)
Same format as Base (`u32 width`, `u32 height`, `u32 bpp` where `4` = 4bpp low-nibble-first and `0x35` = 8bpp, 16×RGBA
palette at `0x0C..0x4B`, linear pixels at `0x4C..EOF`):
- `data/moji.ebp`, `Main_Menu.pack::{moji,moji2}.ebp`, `Main_Gakuen.pack::{page_l,page_r}.ebp`, `System.pack::{syujinkou,font}.ebp`.

### B. 3D map textures (1,261 files in `Rpg_Map_Map000..017.pack`, new in Special)
Special replaced Base's 2D `.iba` maps with 3D `.mtd0` geometry and `.ebp` environment textures. The phase 4 scan verified three layouts by checking every file size.

**1,056 TEX4x4 files**
- `0x00`: `u32 LE width`, `0x04`: `u32 LE height`, `0x08`: `u32 LE 0x00004444` (TEX4x4 tag), `0x0C`: `u32 LE pal_size`,
  `0x10`: `u32 LE pal_idx_size` (`w*h/8`), `0x14`: `u32 LE texel_size` (`w*h/4`), followed by `pal + texels + pal_idx`
  (`24 + pal_size + pal_idx_size + texel_size == file_size`). The data order differs from the header's: with the index
  before the texels the pictures are noise. `tools/gfx.py` (`Tex4x4`) reads and writes them.

**205 indexed textures** use three little-endian u32 fields for width, height and bits per pixel. The 108 8bpp files have a 1,024-byte palette and one byte per pixel. The 97 4bpp files have a 64-byte palette and two pixels per byte.

### C. `.bpg` (`BPG1` — NDS 8×8 Meta-Tiled 8bpp Sprites/BGs — 108 files, 108/108 OK)
Identical format to Base (`data/btl_help.pack`: 106 files; `data/Main_Debug.pack`: 2 files).

### D. `.iba` (`ISLIB` Bitmap Animation — 11,441 files, 11,441/11,441 OK)
Identical format to Base (`NSC_IBAPlayer.cpp` at `0x020d609c`, xrefs `0x020b0d64`, `0x020b109c`). Format counts in Special:
`fmt=2` (INDEX4 2bpp): 2,011; `fmt=3` (INDEX16 4bpp): 8,430; `fmt=4` (INDEX256 8bpp): 991; `fmt=6` (A5I3): 9.

---

## 2. Graphics-Text Survey (Phase 1 — **verified**)

Scope ruling (**Decision D5**): Translate all graphics text (titles, menus, banners, cards, tutorials, nameplates); keep
the original Japanese logo only if no official English version exists.

Pixel-level comparison across all 16 UI packs (`1,034` files): **788** pixel-identical to Base, **39** pixel-changed,
**207** brand-new (of which 48 are `teki_d_*/teki_u_*` radar dots and ~100 are minigame character card/sprite frames).
Items marked **[SP-NEW]** or **[SP-CHG]** differ from Base (`CX9J`).

### A. System, Logos, Chapters, Map Banners & Boss Select
| Pack / File | Asset(s) | Japanese Text / Role | Notes / Duplicates |
|---|---|---|---|
| `System.pack` + `Rpg_Map_MapName.pack` | `mapname01_00`..`mapname16_00`, `mapname17_00a/b/c` (19 `.iba` in `System.pack`; **`mapname09_00`, `mapname10_00` duplicated in `Rpg_Map_MapName.pack` [SP-NEW]**) | Chapter title cards (`1章 第三種接近遭遇` .. `16章 世界を動かす力の源`, `S章 狼と香辛料 / バッカーノ！ / いぬかみっ！`) | **Update both copies** of `mapname09_00.iba` & `mapname10_00.iba`! |
| `System.pack` + `Rpg_Map_MapName.pack` | `mapname00_01`..`mapname16_01` (17 `.iba` in `Rpg_Map_MapName`, `mapname00_01` duplicated identically in `System.pack`) | Area-name banners (`電撃学園`, `園原中学校`, `コロシアム`, `学園都市 第七学区`, etc.) | **Duplicate:** `mapname00_01.iba` in both packs |
| `System.pack` | `mn31_00.iba` (176×144) **[SP-NEW]** | Boss Rush / Free Battle select frame (`戦う相手を選択して下さい`) | New in Special |
| `System.pack` | `mn_yes.iba`, `mn_no.iba` (2 `.iba`) | `はい` / `いいえ` confirm buttons | 64×16 |
| `System.pack` + `Main_Menu.pack` | `ev_btn.iba` (2 `.iba`, 608 B vs 604 B) | `X 非表示` (hide UI during event CG) | **Update both** |
| `System.pack` + `Main_Gakuen.pack` | `mn17_03_00.iba`, `mn17_03_01.iba` | Shop quantity window (`購入数`, `合計金額`, `円`) & `売却数` | **Identical duplicate** in both packs |
| `System.pack` + `CardMenu.pack` + `Main_Menu.pack` + `btl_uni_ini.pack` + `btl_help.pack` | `zoksei00..03.iba`, `mn15_00..03.iba`, `teki_zoku00..03.iba`, `icn16.bpg` | 4 attribute kanji icons: `無`, `闘`, `恋`, `知` | **5 copies** across 5 packs; update all 5 |
| `System.pack` + `Main_Menu.pack` | `no_gamen.iba`, `stafroll_logo.iba`, `title.iba`, `title_bg.iba`, `title_logo.iba` (256×96) **[SP-CHG]** | Updated **SPECIAL** title logo (`電撃学園RPG Cross of Venus SPECIAL` + `(c)2009-2011 電撃学園RPGプロジェクト/ASCII MEDIA WORKS Inc.`) | All 5 updated for Special (D5: translate copyright/subtitle or keep logo art) |
| `Main_Menu.pack` | `taikenban.iba` (`体験版`), `yokoku.iba` (`鋭意製作中`) | Unused demo/preview banners | Same as Base |

### B. Title Menu, Pause Menu, Save/Load, Config, Controls & Name Entry
| Pack / File | Asset(s) | Japanese Text / Role | Notes / Duplicates |
|---|---|---|---|
| `Main_Menu.pack` + `Main_Menu_Sub.pack` | `mn04_base.iba`, `mn04_01.iba`, `mn04_01on.iba` | Title menu (`新規開始`, `ロード`, `環境設定`) + highlight buttons | **Duplicated** in both packs |
| `Main_Menu.pack` | `mn05_00l.iba`, `mn05_00s.iba` | Load (`ロード`, `削除`, `名前`, `プレイ`) & Save (`セーブ`) screens | Same as Base |
| `Main_Menu_Sub.pack` | `mn06_00.iba`, `mn06_01..05.iba` (6 `.iba`) | Button config screen (`ボタン設定`, `攻撃/強攻撃`, `必殺技`, `防御`, `キャラ交代`, `デフォルトに戻す`, `設定終了`) | Same as Base |
| `Main_Menu_Sub.pack` | `mn07_00.iba` **[SP-CHG]**, `mn07_01..08.iba`, `mn07_b03..b09.iba`, **`mn07_09_1..4.iba` [SP-NEW]** (20 JP `.iba`) | Environment config — **4 difficulties** in Special (`易しい`, `普通`, `難しい`, `電撃`) + `ボイス`, `文字`, `難易度`, `ボタン設定`, `初期設定に戻す`, `設定終了`, `遅い/普通/速い`, `デフォルト/カスタム` | `mn07_09_1..4.iba` (40×24) are the 4 difficulty highlight buttons |
| `data/moji.ebp` + `Main_Menu.pack` + `Main_Menu_Sub.pack` | `moji.ebp` (2 identical copies), `moji2.ebp`, `Main_Menu::moji.iba`, `mn08_00.iba`, `mn08_01.iba`, `mn08_ue.iba` **[SP-CHG]**, `mn08_{back,delete,kana,ok,space}{,_on}.iba` | Name entry screen (`名前入力`, `操作説明`, `L/R: かな/カナ 切替`, `B: 1文字消去/戻る`, `STARTボタン: 決定`, kana/katakana grids, buttons) | Paired with `System.pack::mojitrans.bin`; update all copies |
| `Main_Menu.pack` | `mn10_base.iba`, `mn10_01..06{,on}.iba`, `mn10_07.iba` (14 `.iba`) | Pause menu (`メニュー`, `アイテム`, `電撃カード`, `隊列`, `必殺技`, `ステータス`, `オプション`, `セーブ`, `ロード`, `環境設定`, `ゲーム終了`, `キャラ選択`) | Same as Base |
| `Main_Menu.pack` | `mn11_01base`, `mn11_02base`, `mn11_01`, `mn11_02` (4 `.iba`) | Item menu (`アイテム`, `消費アイテム`, `重要品`, `アイテム名`) | Same as Base |
| `Main_Menu.pack` | `mn13_base`, `mn13_base2` (2 `.iba`) | Party formation (`隊列`, `戦闘キャラ`, `ヘルパーキャラ`, `ヘルパー`) | Same as Base |
| `Main_Menu.pack` | `mn14_base.iba` | Special moves list (`必殺技`, `技名`, `消費EP`) | Same as Base |
| `Main_Menu.pack` | `mn15_base.iba`, `mn15_base2.iba` | Status screen (`ステータス`, `属性`, `攻撃力`, `防御力`, `体力`, `精神`, `得意`) | Same as Base |
| `Main_Menu.pack` | `mn16_base.iba`, `mn16_01..04{,on}.iba` (9 `.iba`) | Options submenu (`オプション`, `セーブ`, `ロード`, `環境設定`, `ゲーム終了`) | Same as Base |
| `Main_Menu.pack` | `mn30_base.iba`, `mn30_01.iba` | Level-up stat allocation (`レベルアップ`, `獲得ポイント`, `攻撃力/防御力/体力/精神`, `終了`) | Same as Base |
| `Main_Menu.pack` | `battle.iba`, `map_menu.iba` (2 `.iba`) | Controls guides (`戦闘画面操作`, `マップ・メニュー操作`) | Same as Base |
| `Main_Menu.pack` + `Main_System.pack` | `ac01/bd01/id01/id09/is01/kt01/nh01/or01/ss01/td01_name.iba` (10 in `Main_Menu`, 9 in `Main_System`) | Character nameplates (`水無神操緒`, `ドクロ`, `インデックス`, `御坂美琴`, `伊里野加奈`, `キノ`, `乃木坂春香`, `デンゲキ`, `シャナ`, `逢坂大河`) | **Identical duplicates** in both packs (`or01_name` only in `Main_Menu`) |
| `Main_System.pack` | `mn09_01base.iba`, **`mn09_01base2.iba` [SP-NEW]**, `mn09_02base.iba` (3 `.iba`) | Bottom-screen RPG HUD (`所持金`, `円`, `コイン`, `枚`, `プレイ`, `戦闘キャラ`, `ヘルパーキャラ`) | `mn09_01base2.iba` adds the 3D map minimap layout |

### C. Card Menu (`CardMenu.pack`)
| Pack / File | Asset(s) | Japanese Text / Role | Notes |
|---|---|---|---|
| `CardMenu.pack` | `mn12_01base1..3`, `mn12_01d1..d4`, `mn12_01d3_01`, `mn12_02d2`, `mn12_01..04`, `mn12_02_01`, `mn12_03_02`, `mn12_05` (16 `.iba`) | Dengeki Card UI (`電撃カード`, `リスト`, `生成`, `成長`, `デッキ`, `カード名`, `枚数`, `属性`, `コア/ユニット/アビリティカード`, `レシピ`, `外す`, `選択`) | Pixel-identical to Base |

### D. School Hub, Shop, Library, Bookshelf, Illustrated Tutorials & Casino/MiniGames
| Pack / File | Asset(s) | Japanese Text / Role | Notes |
|---|---|---|---|
| `Main_Gakuen.pack` | `mn17_01_*`, `mn17_02_*` (32 `.iba`) | School Shop (`購買部/アイテム`, `購買部/カード`, `購入`, `売却`, `やめる`, `所持金`, `値段`, `所持数`, etc.) | Pixel-identical to Base |
| `Main_Gakuen.pack` | `mn21_01_00..04{,on}`, `mn21_02_00..05{,on}`, `mn21_03_00..03{,on}` (23 `.iba`) | Library menu (`図書室`, `キズナと話す`, `文庫本`, `図鑑`, `電撃文庫図鑑`, `キャラクター図鑑`, `カード図鑑`, `イベント図鑑`, `次の世界の話`, `チュートリアル`) | `mn21_01_05{,on}` (`短編集`) **removed in Special** |
| `Main_Gakuen.pack` + `Main_Gakuen_Sub.pack` | `mn22_01`, `mn22_02`, `mn22_b01..b16`, `mn22_bs`, `mn22_bs01..03` + `_lp`/`_on` twins (61 `.iba`) | Bookshelf tabs (`文庫本`, `短編集` leftover) + 20 chapter book spines | Short-story spines (`mn22_bt*`) and novel UI (`mn26_00..sousa2`) **removed in Special** (`page_l.ebp` remains unused) |
| `Main_Gakuen_Sub.pack` | `mn28_00`, `mn28_01_1..mn28_15_6` (50 `.iba`; **`mn28_07_3.iba` [SP-CHG]**) | Illustrated Tutorial Viewer (`チュートリアル` index + 49 full-screen 256×192 tutorial pages; `mn28_07_3` updated Chain Attack explanation) | 49/50 pixel-identical to Base |
| `MiniGame_Sub3.pack` **[SP-NEW]** | `mn20_01_00..04`, `mn20_02_00`, `mn20_02_01{,a,b}`, `mn20_02_02..06`, `mn20_03_00/01`, `mn20_04_00/10` (18 `.iba`) | Revamped Arcade/Casino menu moved here from Base's `Main_Gakuen_Sub2.pack` (`遊技場`, `ミニゲーム`, `コイン購入`, `商品交換`, `やめる`, `ガールズペア`, `シャッフル4`, `ヴィーナスルーレット`, **`ダンプ`**, `購入金額`, `カード名`, `コイン`, `所持数`, `枚`, `円`) | Adds 4th minigame `ダンプ` ("Dump") |
| `MiniGame.pack` + `MiniGame_Sub1.pack` + `MiniGame_Sub2.pack` **[SP-NEW]** | `MiniGame::mg_t00` (`残念…`); `MiniGame_Sub1::mg01_01_2`, `mg02_01_2`, `mg04_00`, `mg04_01`, `mg04_02`, `mg04_06..09`, `mg_t01` (`クリア`), `mg_t02` (`アタリ`); `MiniGame_Sub2::mg03_01_2` (13 `.iba`) | Revamped Casino HUDs & popups (`所持 枚 / 獲得 枚`, `残り回数`, `回数`, `枚数`, `賭`, `捨てカード：フィーロ 枚 / Player 枚`, `インデックス`, `シャナ`, `逢坂大河`, `乃木坂春香`, `残念…`, `クリア`, `アタリ`, `mg04_00` watermark) | Replaces Base's `MiniGame::mg01..03_01.iba` (`mg_t03`/`04` = Win/Lose, `mg04_10` = Dump Card, `mg03_00_2` = English wheel with "Syana") |

### E. Encyclopedia (`Main_Zukan.pack`)
| Pack / File | Asset(s) | Japanese Text / Role | Notes |
|---|---|---|---|
| `Main_Zukan.pack` | `mn23_00` **[SP-CHG, `/258`]**, `mn23_00_01..10`, `mn23_01`, `mn23_02`, `mn24_00`, `mn24_00_01`, `mn24_01`, **`mn24_02_1`, `mn24_02_2` [SP-NEW]**, `mn25_01`, `mn25_01_00..07`, `mn25_02`, `mn25_02_01..03`, `mn25_03`, `mn27_00`, `mn27_01` (34 `.iba`) | Zukan screens & tabs (`電撃文庫図鑑`, `総数 /258 完成率 %`, `あ行..わ行`, `キャラクター図鑑`, **`シーン再生 / シーン番号 / 再生 / 戻る / 総数 /`** replacing Base's `mn24_02`, `カード図鑑`, `イベント図鑑`) | `mn24_02_1/2` adds Scene Replay mode |

### F. Battle HUD, Results, Helper Nameplates & In-Battle Tutorials (`btl_uni_ini.pack`, `btl_help.pack`, `Main_Menu_Sub.pack`)
| Pack / File | Asset(s) | Japanese Text / Role | Notes |
|---|---|---|---|
| `btl_uni_ini.pack` | `result.iba` (256×192) | Battle Result screen (`戦闘結果`, `最大コンボ数`, `獲得経験値`, `経験値ボーナス（装備品＋コンボ数）`, `獲得金額`) | Pixel-identical to Base |
| `btl_uni_ini.pack` + `Main_Menu_Sub.pack` | `tutrial_waku.iba` **[SP-CHG]** + `tutrial01_00..tutrial11_01` (34 `.iba` total in `btl_uni_ini`), `tutrial00`, `tutrial12_00..04` (6 `.iba` in `Main_Menu_Sub`) | In-battle & level-up tutorial popups (`チュートリアル` frame + 39 text overlays) | Same text layout as Base |
| `btl_help.pack` | `icn16.bpg` (64×96) | Helper nameplates (`インデックス`, `乃木坂春香`, `水無神操緒`) + 4 attribute kanji (`無/闘/恋/知`) | Pixel-identical to Base |

### G. Dengeki Cards & Book Covers (Large Artwork Sets)
| Pack / File | Count | Description | Proposed Handling |
|---|---:|---|---|
| `Main_Zukan_card1.pack` (`.iba`) + `btl_help.pack` (`.bpg`) | 100 pairs (200 files) | Ability cards (`hoj_ef01..15`, `kai_ef01..07`, `kou_ef01..20`, `sou_ef01..37`, `syo_ef01..20`, `tok_ef01`) with **vertical Japanese skill name down right edge**; **4 changed in Special** (`sou_ef04`, `sou_ef27`, `sou_ef28`, `syo_ef16`) | In scope (batch-generate both `.iba` and `.bpg` twins from translated card names in Phase 6) |
| `Main_Zukan_book{,2,3}.pack` | **258** `.iba` (86+86+86; Base had 220) | Published Japanese Dengeki Bunko light novel cover art thumbnails (80×112) | Titles, authors and publisher lettered in English, groups `covers1` to `covers14` (§4) |
| `Main_Zukan_card2.pack` (`c_01..31`) & `Main_Zukan_card3.pack` (`u_01..83`) | 31 + **83** = 114 `.iba` (Base had 31+98=129) | Core & Unit cards — miniaturized Japanese novel cover art inside card frames | Take over the English of their cover, group `covercards` (§4) |

### H. Graphics Already English / No Japanese Text (**verified**)
- `Main_Menu.pack`: `LBN_GW.iba`, `LicensedByNintendo_GrayWhite.iba` **[SP-NEW]**, `game_over.iba`, `mn_con.iba`, `start_press.iba`, `start_wait.iba`, `amw_logo.iba`, `pj_logo.iba`, `MobiclipBlackForBackground.iba`
- `Chapter_Ep16.pack`: `fin.iba` ("Fin."), `fin00.iba`
- `System.pack`: `font.ebp` (`0123456789:/-`), `crimwlogo.iba`, `mn_new.iba` ("NEW")
- `MiniGame_Sub1.pack`: `mg_t03.iba` ("Win"), `mg_t04.iba` ("Lose"), `mg04_10.iba` ("Dump Card"), `mg01_00_2.iba` / `mg02_00_2.iba` ("DENGEKI CASINO")
- `MiniGame_Sub2.pack`: `mg03_00_2.iba` ("DENGEKI CASINO", "Syana", "Taiga", "Index", "Iriya")
- `btl_uni_ini.pack`: `pause.iba`, `chain_y.iba`, `hit.iba`, `hit_0..9`, `suuji_*`
- `btl_help.pack` / `CardMenu.pack`: `card_bg00..03.bpg`, `icn32.bpg`, `mn12_04_*` ("NO CARD", "LV.")
- `Rpg_Object_*`: character/NPC/object sprites (14 new Special packs verified to be character/event/object sprites + `.ifb` scripts, no UI text).

---

## 3. Mobiclip FMVs (`.mods`, 20 files — **verified** header + SHA-1 comparison vs Base)
- `data/opening.mods` (`7,599,064` B, 256×192, **3,210 frames @ 30 fps = 107.0 s**, `acodec = 0x20003`) **[SP-CHG]**:
  upgraded from Base's 20 fps (`2,140` frames, 107.0 s) to 30 fps. **Verified in Phase 2** (sampled on cold boot before
  title): same promotional anime opening structure, no spoken dialogue.
- `data/ending.mods` (`995,880` B) and all 18 world-warp FMVs (`data/warp01..15.mods`, `warp17_{bk,ik,ok}.mods`):
  **100% byte-identical to Base** (`CX9J`). No spoken dialogue; `warp*.mods` contain baked-in Japanese keyword phrases.
  The build letters all 18 in English (`tools/warp.py`, words in `gfx/video/warp.tsv`) with the project's own encoder
  (`tools/mobiclip.py`), and caches them by content, so only the first build is slow.

---

## 4. Redraws (Phase 6)
- `gfx/survey.tsv` is the full list of pictures and videos with lettering that was or looked Japanese. States: `redraw` (group),
  `video` (table in `gfx/video/`), `none` (nothing Japanese to see, with the reason), `unused` (never loaded, with the reason),
  `japanese` (left as it is; needs a ruling of the owner in `docs/decisions.md` that names it; there is none today).
  `python -X utf8 tools/redraw.py check` fails on anything else, on a label that doesn't fit and on art turned see-through.
  `python -X utf8 tools/labels.py` compares the names on pictures with the script, and the 100 ability cards (encyclopedia and
  battle copy) with the name in the card's own record.
- Recipes are `gfx/<group>.tsv`, looks are `gfx/styles_<group>.tsv`. `tools/redraw.py sheet REGEX --out FILE` shows before
  and after. `tools/gfxdiff.py` says which pictures are the same as the base game's, moved, changed or new.
- Special's own groups: `special` (logos, settings, cards, Scene Replay, boss select), `casino` (the four card games),
  `signs` (lettering inside the 3D map textures: gate plates, notices, the chapter 5 wall plates and the chapter 6 floor).
- Book covers: `covers1` to `covers8` were taken over from the base game (same books, new scans, so the erase colours were
  fitted again), `covers9` to `covers14` are Special's own books. `covercards`: `cover:pack/file:x,y,scale` in `tools/redraw.py`
  copies a cover's repair and words onto the smaller card; about 30 cards are lettered by hand instead.
- `posters`: book posters in the festival classroom and the Comiket hall. Two of them and one checkered poster show no
  legible lettering in the original (`none` in the survey).
- The opening (`tools/opening.py`, words in `gfx/video/opening.tsv`): the line above the logo, the katakana under it, eleven
  move names, the attribute icons and the heading of the club form. Its pictures are the base game's at 1.5 times the
  number (30 instead of 20 a second), except the logo, which is Special's. Only the stretches with a changed word are
  encoded again.
- Not seen yet on the 3D models: the `signs` pictures. Phase 8 looks at them in game.
