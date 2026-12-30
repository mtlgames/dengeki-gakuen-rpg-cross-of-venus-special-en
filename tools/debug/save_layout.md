# Save File Layout (`TPGJ` / 32 KB EEPROM `.dsv`)

Verified from `arm9.bin` (`NSC_BackupRom` at `0x02089740..0x02089920`) and `Main_Menu.pack::Menu_SaveLoad.saveData` / `loadData`, and bit-verified against a genuine in-game save (`work/saves/base_school.dsv`).

## 1. Slot Map (Dual-Mirrored for Recovery)
Configured by `GameData::GameData`: `new BackupRom(3, 4096, 1024)`.
DeSmuME `.dsv` stores raw 32,768-byte EEPROM followed by a 122-byte DeSmuME footer (`32,890` bytes total).

| Slot | Primary Offset | Backup Offset | Size | Purpose |
|---|---:|---:|---:|---|
| 0 | `0x0000` | `0x0400` | `0x0400` (1,024 B) | System header / global metadata |
| 1 | `0x0800` | `0x1800` | `0x1000` (4,096 B) | Save Slot 1 |
| 2 | `0x2800` | `0x3800` | `0x1000` (4,096 B) | Save Slot 2 |
| 3 | `0x4800` | `0x5800` | `0x1000` (4,096 B) | Save Slot 3 |

## 2. Slot Header (`0x00..0x2F`, 48 bytes) & Checksums
Checksums use NitroSDK `SVC_GetCRC16` (reflected poly `0xA001`, init `0xA5C3`, at `0x020897c4`, `0x02089834`, `0x02089920`).

| Offset | Type | Field | Notes |
|---:|---|---|---|
| `0x00` | `4s` | Magic | `b"1PSD"` (`0x44535031`, `'DSP1'` LE; Base used `b"7NED"`) |
| `0x04` | `u16 LE` | `payload_crc` | `SVC_GetCRC16(0xA5C3, slot[0x30:0x1000])` (4,048 bytes) |
| `0x06` | `u16 LE` | `header_crc` | `SVC_GetCRC16(0xA5C3, hdr_zeroed_6_to_21)` (48 bytes) |
| `0x08..0x15` | `14 B` | Reserved | Zeroed during `header_crc` calculation |
| `0x16` | `u8` | `valid` | `1` for populated slot, `0` for empty |
| `0x18` | `u64 LE` | `rtc` | NitroSDK RTC timestamp |
| `0x20` | `u32 LE` | `flag1` | `PlayerNameCode[0..3]` (4 × `u8` indices into `mojitrans.bin`) |
| `0x24` | `u32 LE` | `flag2` | `PlayerNameCode[4]` (`u8`) |
| `0x28` | `u32 LE` | `flag3` | Packed: `level[6:0] \| chapter[11:7] \| mapID[16:12] \| areaID[24:17] \| clearGame[26:25] \| saveChapter[31:27]` |
| `0x2C` | `u32 LE` | `flag4` | `m_GD_PlayTime` (seconds) |

## 3. Payload Bit-Stream (`0x30..0x66F`, 400 × `u32 LE` words, LSB-first within each `u32`)
Expanded from Base's 83 leading words to **104 leading words** (`0..103`, bits `0..3327`):
- Words `0..69` (`m_GD_flags`, 70 u32): 2,240 story/event/unlock flag bits (e.g. `496`/`2186` Boss Rush, `2045..2047` Bunko).
- Words `70..72` (`m_aryKityouFlag`, 3 u32): key items bitmask (96 bits).
- Words `73..79` (`m_aryCardZukanFlag`, 7 u32): Card Zukan bitmask (224 bits).
- Words `80..81` (`m_aryCharZukanFlag`, 2 u32): Character Zukan bitmask (64 bits).
- Words `82..84` (`m_aryEventZukanFlag`, 3 u32): Event CG Zukan bitmask (96 bits).
- Word `85` (`m_aryBookZukanFlag`, 1 u32): Book Zukan bitmask (32 bits).
- Word `86` (`m_GD_KobaiNewItemFlag`, 1 u32): Shop new item flags.
- Words `87..93` (`m_GD_KobaiNewCardFlag`, 7 u32): Shop new card flags.
- Words `94..98` (`m_GD_GetSceneFlag`, 5 u32): Character Zukan Scene Replay unlock flags (160 bits).
- Words `99..103` (`m_GD_NewSceneFlag`, 5 u32): Character Zukan Scene Replay NEW flags.

Bit `3328` (`104 * 32`) onward: tightly bit-packed stream (`writeStream` / `readStream`, LSB-first):
- `m_aryItemFlag[0..33]`: **34 × 7 bits** (238 bits; Base had 25)
- 3D Positions (`posX` 32b, `posZ` 32b, `posV` 9b, `realPosX` 32b, `realPosY` 32b, backups same): **274 bits** (Base had 182)
- `m_GD_ClearChapter` (5b), `m_GD_ClearGame` (1b), `m_GD_PlayTimeCount` (6b), `m_GD_SpecialBookFlag` (2b)
- `m_GD_RorensuFlag` (16b), `m_GD_HoroFlag` (16b), `m_GD_FiroFlag` (16b)
- `m_GD_Party_Money` (32b), `m_GD_Party_Gold` (16b)
- `m_GD_Party_Tairetu[0..2]` (3×7b), `m_GD_Party_HelperTairetu[0..2]` (3×7b)
- `m_GD_Party_Member` (12b), `m_GD_Party_PowerPoint` (8b), `m_GD_BattleWinCharID` (7b), `m_GD_BattleTutorial` (32b), `m_GD_BattleSouguuRitu` (1b sign + 16b mag)
- `m_GD_Party_Status[0..10]`: 11 × 214 bits (`HP/EP/maxHP/maxEP` 4×14b, `AP/DP/TAIRYOKU/SEISINRYOKU` 4×10b, `Level` 7b, `NextEXP/EXP` 2×32b, `HissatuCount[0..3]` 4×10b, `Hissatu` 3b, `Status` 4b)
- `m_GD_Party_Card[0..149]`: 150 × 39 bits (`cardID` 9b, `levelUpPoint` 6b, `zokusei1/2` 2×3b, `baseCore/Unit` 2×9b)
- Card Decks (`3 × 4 × 8b` = 96b)
- Volumes (`BGM/Voice/SE` 3×3b), `GameLevel` (2b: 0=Easy, 1=Normal, 2=Hard, 3=Dengeki), `MessageSpeed` (2b), `KeyConfig[0..3]` (4×2b)
- `DoorStatus[0..19]` (20×9b), `NumDoorStatus` (5b), `BGM` (16b), `BattleCustomKey` (1b), `SubMissionFlag1/2` (2×8b), `BattleRE` (8b), `BattleHardRankCount` (16b), `TanpenShiori[0..8]` (9×10b), `SaveChapterBackup` (5b), `m_GD_positionUp` (32b).
