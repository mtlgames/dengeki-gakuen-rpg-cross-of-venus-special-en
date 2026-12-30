# Story order brief

The script is stored by map and event, not in the order a player reads it. You put the scenes of your chapters in play
order, so a reviewer can read each chapter like a book. You translate nothing and change no script file.

## Read (in parts: offset/limit)
1. `work/order/<chapter>.txt`: every scene, `=== pack class event (n lines)  names: ..`, then `id | speaker | English`.
   `names:` lists other scenes the scene's code names. That is your best evidence: a cutscene `EV_0103` that names
   `EVENT01_04` hands over to that map event, and an event that names `BATTLE02` starts that fight.
2. The chapter's section in `docs/synopsis.md` (find it by its `scripts:` line): the plot in order, with ids.
   For names or relations: `docs/story-notes.md` (Grep the id or the name).

## Write
`work/order/<chapter>.tsv`, one line per segment, two columns with a real tab: the id of the segment's first line, and a
label. Top to bottom is play order. A segment runs from its first line to the end of its scene, or to the next id of that
scene that you list.
- Every scene's first line must be listed. Split a scene (list a line in its middle too) where another scene comes in
  between, and at each branch: yes / no answers, "already done" repeats, first and later talks, endings, battle won or
  lost, lines that depend on who is in the party. Don't split plain running dialogue.
- Label: 3 to 12 English words that tell a reader where we are, no spoiler hints needed. Start it with a tag when one fits:
  `Optional: ` (side content a player can miss), `If ..: ` (a branch: say on what), `Ending ..: `, `Repeat: ` (what
  is said again when you come back), `Prompt: ` (locks, item pick-ups, menus, save questions).
- Main events in story order. A map's small texts (locks, item pick-ups, notices) go where the player first meets them:
  right after the scene that sends the party there, not in a heap at the end. Party talk (`PartyTalk`), which the player
  can call up at any time, goes to the end, split by topic when the lines belong to different points of the story.
- The clear-save question comes after everything that precedes it on screen; scenes shown after the credits come last.
- Sure of the order from the code names, the event numbers or the text? Fine. If not, choose the likeliest place and add
  ` (place uncertain)` to the label.

## Check
`python -X utf8 work/tmp/order_check.py <chapter>` must end with 0 problems and all lines placed. Then read
`work/order/<chapter>.read.txt` once from top to bottom as a player would and fix what jumps.

## Report
Per chapter in one or two lines: what you were unsure of. Nothing else.
