# Special marker build and text limits

Run `python -X utf8 tools/marker.py --check` from the repository root. It needs the verified dump,
ndspy, the skill, the qa-6 emulator and the phase 2 save `work/saves/base_school.dsv`.
Without `--check` it only builds `build/marker.nds` and the TSV reports. This is a diagnostic
cartridge. Keep it separate from the Japanese identity build and any playable patch.

## Insertion

`tools/english.py` accepts encoded bytes by Special script ID. It checks the dump first, rejects
unknown and protected IDs, reserializes the affected members, preserves each archive's 32 or
512 byte alignment and compares the unpacked output with the edited members. There are two
special cases outside NitroFS.

* The DS menu banner has six 256-byte UTF-16LE fields, each including a two-byte terminator.
  Recompute the banner CRC over 0x20..0x83f. Firmware shows these titles. DeSmuME boots the
  cart directly, so they have no in-game window.
* Store the decompressed ARM9 with `compressed_static_end` at +0xb9c cleared. Relocate the
  16 display strings into a third autoload block at 0x02127160, following overlay 0 and its BSS.
  Check the old pointer at each reference before redirecting it. Advance the arena low at
  0x020057f0 by the payload size rounded up to 32 bytes. Keep both original autoload descriptors,
  static BSS and overlay 0 intact. See [rom_map.md](rom_map.md).

## Script heap

Full markers broke the original 0x3c000-byte pool during scene changes. In the ending warp, the
scene was Menu_Ending on frame 260 and a fragment of I03384 on frame 264. The first free
offset was 0x7b43c, beyond the allocation. Several chapters went blank. Changing the constant
at 0x020d143c alone left the live capacity unchanged. Many call sites have their own literals.

The shared constructor at 0x020455a0 saves the requested size in r5, allocates size + 8 and
calls 0x020456c4 to initialize the block chain. At 0x020455ac use `mov r5, #0x50000` in place
of `mov r5, r1`. The extra 80 KiB costs game heap space. Check the translated build again
under load. `marker_ink.pool_free` follows the handle at 0x020dfbc4 and checks every link
in each cold-boot state. The upper 24 bits of a block header are the next aligned offset,
starting at 4 and ending at capacity minus 8. The free-space total is a snapshot after
loading. It cannot measure the transient peak or guarantee a contiguous allocation.

## Window measurements

Use `marker.group(row)` and `marker.windows()` when preparing batches. The extractor's
`box` field is provisional. [boxes.tsv](../boxes.tsv) gives wrap mode, ASCII cells and proof
shot per group. The note starts with the maximum rows and the marker code. Short components
carry trailing ID digits. The last letter of a padded probe is W. Outputs under
`work/qa/marker/` include the following.

* `text.tsv` contains the visible text for 13,095 in-game probes. Control tags are removed
  for measurement and the player variable reserves ten cells. `marker.measure` checks
  every row at six pixels per cell, including the `px` groups. 4,113 probes at least double
  the JP payload, including 2,598 at 2.5 times or more.
* `excluded.tsv` lists the 854 candidates outside the marker set. The removed story reader
  accounts for 786 orphaned novel/test pages and ten selector strings. See the reachability
  analysis in [text.md](text.md). The other 58 are diagnostics, trace fragments, control
  arrows and the character-list lookup key. Keep I12224 synchronized with M00960 and I46074
  in the final script. I46075 is the unnamed battle fallback. Leave the extractor's 44,895
  protected slots alone, including effect and asset keys.
* `jp-over.tsv` keeps the 177 original strings exceeding the chosen English limits. Thirty
  are dialogue with automatic wrapping and 48 are debug descriptions. Other rows use
  wider Japanese quotes, different shares of a joined line or narrower English margins
  at prices, covers, arrows, buttons and neighbouring fields. The original is retained
  in the export. English needs explicit word boundaries before the engine wraps mid-word.

Keep the built-in 6×12 ASCII font. Replace the yen at 0x5c with a backslash and duplicate
the less-than glyph at 0x7f. Use 0x7f for a literal less-than in message text and retain
0x3c for real commands. The viewer checks the printable range plus a double space.
The three full rows of I00532 are 36, 36 and 34 cells. Compare `probes/m0002_bounds.png`
with `boot/final.png` for the arrow and side margins. Retain the original color, sound
and substitution controls in translation. The probe generator simplifies them.

Pay special attention to these combinations when fitting the final English.

* Boss Rush has 16 cells in the list. The quoted selection joins I11583 and I11585.
  Scene Replay titles have 26 cells, with 12 for the empty-state label.
* Dump uses a separate inset for prompts. Giving each bet fragment the full width ran
  off the screen. Use 12 cells for I13316, three for the coin count and 15 for I13317.
* For card growth reserve 24 for the name, eight before BR, then 12, two point digits
  and 16 for the suffix. Keep I00455–458 numeric. Shop confirmations and save actions
  also join pieces. Use the smaller limit across list and detail views.
* Battle results use 128-byte records. The copy/append at 0x02071dc0 and format/append
  at 0x02071fdc index by the result number shifted left seven. Keep item names within
  30 cells, then four bytes for the protected break and 16 for the drop suffix. Battle
  table records independently allow 31 payload bytes.

## Reproducing the shots

`tools/marker_tour.py` runs the scene list, an ordinary smoke boot, detail routes, battle
results and the viewer. In warp.lua, travel sets flags 2044, 2047 and 490, then queues
KAIWA_YOUKO once area 4 loads its string. CARDS seeds ten-byte records at 0x020ed79c,
located by comparing states before and after buying card 201. GROW provides compatible
units. DROP injects item 501 for the result loop under the interpreter. A separate
Y-button route triggers the attack banner. These controls exist only in the emulator.

`tools/marker_ink.py` matches complete probe lines to the font in the built ROM and checks
the 16-pixel row spacing. For diagnosis, `python -X utf8 tools/marker_ink.py "states/*.png"`
prints visible IDs and coordinates. Proof covers representative layouts. It does not show
every ID in play, validate graphics, or test the final translation, keyboard or every
possible combination of variables. Repeat stress routes and full coverage in translated QA.
