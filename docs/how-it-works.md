# How Veil Mono works

Veil Mono is Geist Mono with extra drawings and a list of rules that say when to use them. Every
app that draws text already runs rules of this kind. There is no plugin, no program and no
network connection.

![How the font works, and where the text stays readable](../.github/images/how-it-works.svg)

## The characters stay

A text file holds a code for each character: `4` is 34 and `1` is 31. The app keeps those codes and asks the font for a
drawing of each one. The font can change the drawing. It cannot change the code.

So a covered card number is still a card number:

| Where the text goes | What arrives |
| --- | --- |
| Copy and paste | The real number |
| A saved file, a commit or a backup | The real number |
| A message to an AI provider | The real number |
| A PDF or a web page with selectable text | The real number |
| A call, a recording or a screenshot | The blocks |

To see it, type `4111 1111 1111 1111` in Veil Mono Redact, copy it, and paste it into an app that uses another font.

Use Veil Mono Redact when people look at your screen. To mask the text itself, use
[complydoc](https://github.com/complydoc/complydoc) or [Veil for Mac](https://complydoc.io/veil/).

## From a key press to a block

1. **A glyph for each character.** A glyph is one drawing in the font. The `cmap` table turns the character `1` into the
   glyph `one`.
2. **Rules on the neighbours.** The `GSUB` table can replace a glyph when certain glyphs stand around it. Coding fonts
   use this to turn `->` into an arrow. Veil Mono uses the same feature, `calt`, to look for values.
3. **Another glyph.** When a whole pattern fits, `one` becomes `one.pii`, and in Redact `one.red`.
4. **Colour.** The `COLR` and `CPAL` tables draw `one.pii` as a light blue background with the digit on top. `one.red` is a
   plain block in the colour of your text, so it works in light and dark themes.

Each character keeps its own glyph and its own width. The cursor, the selection and the columns stay where they were.

## The extra glyphs

| Ending | Drawing | Used for |
| --- | --- | --- |
| `.pii` | Blue | Bank details and emails |
| `.sec` | Yellow | Keys |
| `.inj` | Coral | Instructions to a model, and Unicode tag characters |
| `.red` | A block | What Redact covers |
| `.eml` | Same as the plain letter | A note that an email is being matched |
| `.tag`, `.raw` | Never seen | A first glyph for a hidden character, so that a rule can replace it |

## The rules, in order

The rules run from top to bottom, and each one sees what the earlier ones changed. The source is
[`sources/rules.py`](../sources/rules.py).

| Rule | What it matches |
| --- | --- |
| Hidden characters | Zero-width characters, text direction characters and Unicode tags. Each gets a visible glyph. |
| Keys | A known start such as `sk-` or `ghp_`, with 10 to 20 more characters after it. The mark then spreads to the end of the key. |
| Emails | An `@` with a letter or digit after it. The mark spreads both ways. |
| IBANs | The country code and the exact length for that country, in groups of four or written together. |
| IBANs being typed | Two letters, two digits, and at least two more groups. |
| Cards | 16 digits that start with 2 to 6, or 15 that start with 3, with spaces, hyphens or nothing between the groups. |
| Instructions | A list of phrases such as "ignore previous instructions", in capitals or not. |
| Cover | Only in Redact. Every blue and yellow glyph becomes a block. |

Emails run before cards, so an address with a card number in it is covered whole. A value must start at the start of a
word, and a longer run of digits is not a card.

## What a font cannot do

- **Check digits.** A font cannot do arithmetic, so 16 digits in the shape of a card are marked even when the number is
  not real.
- **Names, addresses and phone numbers.** They have no fixed shape. Veil Mono does not contain a Veil model.
- **More than one line.** An app shapes one line at a time. When a value wraps, the part on the next line can show.
- **Length.** A block is as long as the value under it.
- **Apps that skip the rules.** Some apps turn `calt` off, or split a line by colour before they draw it. Native Mac apps
  drop hidden characters before the font sees them.

Try your own app with made-up values before you rely on the font. [The guide](https://complydoc.io/docs/guides/veil-mono/)
has the settings for editors and web pages.
