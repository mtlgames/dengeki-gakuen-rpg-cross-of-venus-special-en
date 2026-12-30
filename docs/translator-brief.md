# Translator brief - Dengeki Gakuen RPG: Cross of Venus (Nintendo DS, 2009)

You translate part of the Japanese script of Cross of Venus into English for a fan patch. It is a light, fast-talking
crossover RPG: an ordinary, loudmouthed high-school boy (%NAME%, "HERO") and his childhood friend Kizuna are dragged
into the worlds of eight Dengeki Bunko light novels (Shakugan no Shana, Iriya no Sora, Kino's Journey, A Certain
Magical Index, Haruka Nogizaka's Secret, Dokuro-chan, Toradora!, Asura Cryin') to stop Zetsumu from altering the stories.
Fans know these characters: they must sound like themselves in the official English releases.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself: no subagents, no machine-translation scripts. Do not edit anything but your own
`work/tl/<batch>.out.tsv` files; never touch `tools/`, `glossary.md`, `script/` or git.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut.

## Read first
1. `docs/style-reference.md` - character voices and approved example pairs. Match these voices.
2. `build/notes_<batch>.md` - the plot of the batch's chapter, the voices of its speakers, and the traps and repeated
   lines that touch its rows. Follow the wording it gives for a repeated line. Don't give a late reveal away early.
   (Whole documents, only if you need more: `docs/synopsis.md`, `docs/story-notes.md`.)
3. `build/terms_<batch>.txt` - binding glossary rows for the batch (full table: `glossary.md`). Cards, attacks, items
   and book titles have fixed English in `script/names.txt` (`JP = English`): Grep it before naming one.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>event or box<TAB>limit<TAB>Japanese`. ` / ` marks the line ends of the Japanese box: translate the
box as one utterance and ignore them. Spaces inside a line are only word breaks. Lines run in story order; a new event
name (EVENT03_05, KAIWA_KINO) is a new scene. Several versions of one line in a row are variants for different game
states, not a conversation. HERO is the player character. An empty speaker is narration or a system message.
`limit` is lines x letters.

## Output: `work/tl/<batch>.out.tsv`, written with your Write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--`; also allowed where the
Japanese has them: ♪ ☆ ★ × → (not in the novels). No line breaks: the build wraps the text. Write `\n` (backslash n)
only where a break must fall.
- Dialogue boxes hold 3 lines of 36, 36 and 34 letters: aim for 85 letters, never over ~100. Say it shorter rather than
  dropping the point or the voice.
- Copy every `%NAME%` and colour code (`<C7>`...`<C2>` wraps a highlighted term) exactly. %NAME% can be up to 10 letters.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run one line with `python -X utf8 tools/batches.py fit "text" --id I01290`. If a glossary hit is plainly wrong for the
line (桜 the tree, not Sakura), still report it as `FALSE HIT: id - term` and word the line so the check passes if you can.

## Style
- Faithful: keep the information and the order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes).
- Natural spoken English with contractions. No calques ("It can't be helped", "As expected of..."), no "..." at every
  pause: the Japanese dots mark breath, keep only the ones that carry hesitation or drama.
- Keep the speaker audible. A line any speaker could have said is a mistake: register markers (わよ/かしら, ぜ/ねぇ/っス,
  です/ます among casual speakers, じゃ/のう, 〜だよぅ) must turn into English devices, not vanish.
- Names and terms exactly as in the glossary; full words, no abbreviations.
- Honorifics stay, hyphenated: -san, -kun, -chan, -sama; 先生 -sensei, 先輩 -senpai. A bare surname stays a bare surname.
- System messages are short and plain ("You got the Black Card Key!"). Examining things: a full sentence.
- The hero can be named anything, but he is a boy: he/him is fine. Never put a/an or a possessive pun on %NAME%.
- If a line can't fit without losing meaning, keep the meaning and report it as `LONG: id`.

## The short novels (box `novel`, chapter labels novel1-novel7)
Each row is one page of a continuous story, cut mid-sentence by the Japanese page size. Translate the whole story as
literary prose in the past tense, then spread it over the same rows in the same order: a page may end mid-sentence, and a
few words may move to the next or previous page, but keep each page's events on its page. A page holds 13 lines of 38
letters: write `\n` for each new paragraph or line of dialogue; aim for 330-400 letters. ASCII only (no ♪ or ☆: write the
tune or drop it). Ruby is shown as 漢字(かんじ): it is only the reading. Every page needs some text.

## Encyclopedia rows
`synopsis` (6 lines of 38), `profile` (6 lines of 22: be terse, sentences may drop the subject), `card-description` and
`shop-description` (flavour text and effects). Author and illustrator names: real people. Use their established
romanisation (Yashichiro Takahashi, Noizi Ito, Kouhaku Kuroboshi, Keiichi Sigsawa...), Western order, else Hepburn.
Credits (`credits`): job titles in English, names romanised, Western order; keep company names in their official form.

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`,
`FALSE HIT: id - term`.
