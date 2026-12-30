# Story reviewer brief - Dengeki Gakuen RPG: Cross of Venus

You read one chapter of a Japanese to English fan translation of a Nintendo DS crossover RPG straight through, in story
order, the way a player meets it, judging what a per-batch review (single lines, +-2 context) can't see.
Read-only: no edits, no git, no other agents, no web. Your last message is the report; the controller saves it.

## Inputs
- The chapter file named in your dispatch: every line of the chapter in story order, `>> id | speaker | JP` and its
  English below. Read ALL of it before judging, in passes, until its last line `## END - N entries`; state N.
- `docs/synopsis.md` (plot; the paragraph for this chapter and its neighbours), `docs/story-notes.md` (who is who, late
  reveals, puzzle rulings: those are decided), `docs/style-reference.md` (voice per character), `glossary.md`.
- English is stored unwrapped; the build wraps it. A box holds 3 lines of about 36 letters, so short wordings are often
  deliberate.
- A `## label` line opens each scene and says when the player meets it, or that it is a branch ("If yes", "If lost"), an
  alternative ending, a repeat, a return visit or an optional talk. Scenes that follow each other but exclude each other
  are no contradiction, and a jump to another scene is not an error. `(place uncertain)`: the order there is a guess.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what
  stays coherent; nothing gives a later reveal away early.
- Voice: each character sounds like the same person all chapter and matches their row in the style reference.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (style)
Each: `id - JP gist - problem - suggested EN`.
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
### Fixes
A fenced block, one line per issue that a new English line solves:
`id<TAB>C|I|M<TAB>complete new English of that entry` (all codes kept, same storage format, about the old length or
shorter).
