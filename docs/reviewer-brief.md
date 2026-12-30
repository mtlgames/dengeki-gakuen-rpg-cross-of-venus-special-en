# Translation reviewer brief - Dengeki Gakuen RPG: Cross of Venus

You review one pairs file of a Japanese to English fan translation of a Nintendo DS crossover RPG (Dengeki Bunko light
novels: Shana, Toradora!, Index, Kino, Dokuro-chan, Iriya, Nogizaka Haruka, Asura Cryin', Spice and Wolf, Baccano!,
Inukami!). Read-only: no edits, no git, no other agents, no web. Your last message is the report; the controller saves it.
The check tool already enforced ids, control codes, encoding, width, glossary spellings and stub lines: judge
translation quality.

## Inputs
- The pairs file named in your dispatch: every translated entry as `>> id | JP` and its English below, with +-2 context
  lines. Read ALL of it, in passes, until its last line `## END - N entries`; state N in your report.
- `glossary.md` (rulings at the top), `docs/style-reference.md` (voice table), `docs/story-notes.md` (who is who, traps,
  puzzle rulings: those are decided, don't reopen them).
- English is stored unwrapped; the build wraps it. `\n` is a deliberate line break, `<BR>` and other tags are codes.
  Dialogue has 3 lines of about 36 letters, so shorter wordings are often deliberate: only report a loss that matters.
- Honorifics are kept (-san, -kun, -sensei), names in Western order. Novel pages are printed in ASCII only.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP and say what
  it means.
- Names: glossary names exactly. For authors, illustrators, book characters and staff, flag a reading you know is wrong.
- Jokes and wordplay that lost their punch; abbreviated names; stock phrases that read awkwardly in English.
- Voice, against each speaker's row in the style reference: quirks, register and emotional strength must come through.
- Naturalness: stiff or calqued English, wrong register for the scene.
Don't report a line that is merely phrased differently from how you would phrase it.

## Report
### Issues
#### Critical (meaning reversed, broken grammar around a code, wrong speaker, a puzzle clue the player can't solve)
#### Important (clear mistranslation, inconsistent name, voice flattened, joke dead)
#### Minor (style)
Each: `id - JP gist - problem - suggested EN`.
### Assessment
Approved | Needs fixes - one sentence why.
### Fixes
A fenced block, one line per Critical, Important and Minor issue that a new English line solves:
`id<TAB>C|I|M<TAB>complete new English of that entry` (all codes kept, same storage format, about the old length or
shorter).
