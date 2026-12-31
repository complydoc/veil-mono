<div align="center">
  <img src=".github/images/icon.svg" alt="" width="72">
  <h1>Veil Mono</h1>
  <p><b>A monospace font that marks private details, or covers them on a call.</b></p>
  <p>
    <a href="https://complydoc.io/veil-mono/">Try it</a> ·
    <a href="docs/how-it-works.md">How it works</a> ·
    <a href="https://complydoc.io/docs/guides/veil-mono/">Guide</a> ·
    <a href="https://github.com/complydoc/veil-mono/releases">Releases</a>
  </p>

  <a href="https://github.com/complydoc/veil-mono/actions/workflows/checks.yml"><img src="https://img.shields.io/github/actions/workflow/status/complydoc/veil-mono/checks.yml?branch=main&color=1a2036&labelColor=5d5a60&label=checks" alt="Checks"></a>
  <a href="OFL.txt"><img src="https://img.shields.io/badge/license-OFL--1.1-1a2036?labelColor=5d5a60" alt="OFL 1.1 license"></a>
</div>

<br>

<a href="https://complydoc.io/veil-mono/">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/images/preview-dark.svg">
    <img alt="An IBAN, a card number, an email, an API key and a hidden instruction, first in Geist Mono, then marked by Veil Mono Highlight, then covered by Veil Mono Redact" src=".github/images/preview-light.svg" width="100%">
  </picture>
</a>

Veil Mono is [Geist Mono](https://github.com/vercel/geist-font) with detection rules inside the font file. There are two
fonts:

- **Veil Mono Highlight** colours IBANs, card numbers, emails, API keys and phrases such as "ignore previous
  instructions".
- **Veil Mono Redact** draws solid blocks over the private details and the keys.

Both show hidden characters, such as zero-width spaces and invisible Unicode tags.

> [!WARNING]
> The font changes what you see, not the text. A copy, a saved file or a message to an AI provider still carries every
> character. To mask the text itself, use [complydoc](https://github.com/complydoc/complydoc) or
> [Veil for Mac](https://complydoc.io/veil/).

## Install

On a Mac with Homebrew:

```sh
brew install --cask complydoc/tap/font-veil-mono
```

Or download [the zip](https://complydoc.io/veil-mono/VeilMono-0.1.0.zip), open both `.ttf` files and choose **Install**.
Then pick **Veil Mono Highlight** or **Veil Mono Redact** in your editor.

VS Code and Cursor also need `"editor.fontLigatures": true`. [The guide](https://complydoc.io/docs/guides/veil-mono/) has
the settings for each editor and for a web page.

## How it works

![You type a card number, the font looks at the neighbours of each character, a rule swaps the drawings, and the screen shows blocks. The stored characters never change.](.github/images/how-it-works.svg)

Fonts can already join an f and an i into one shape. Veil Mono uses the same feature to find values and draw them another
way. [How it works](docs/how-it-works.md) explains the rules, their order and what a font cannot do.

## Contributing

[CONTRIBUTING.md](CONTRIBUTING.md) explains how to report a missed value, build the fonts and change a rule.

## Licence

| Files | Licence |
| --- | --- |
| The fonts in `fonts/` and `sources/GeistMono-Regular.ttf` | [SIL Open Font License 1.1](OFL.txt) |
| Everything else: the build code, the tests, the docs and the pictures | [MIT](LICENSE-MIT) |

You can use the fonts in any work, also commercial, and bundle them with software. You cannot sell the fonts on their own,
and a changed version keeps the same licence. Geist Mono is by The Geist Project Authors.
