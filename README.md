<div align="center">
  <h1>Veil Mono</h1>
  <p><b>A monospace font that shows what is private and what is hidden.</b></p>
  <p>
    <a href="https://complydoc.io/veil-mono/">Try it</a> ·
    <a href="https://complydoc.io/docs/guides/veil-mono/">Docs</a> ·
    <a href="https://complydoc.io/">complydoc</a>
  </p>
</div>

<a href="https://complydoc.io/veil-mono/">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/preview-dark.svg">
    <img alt="An IBAN, a card number, an email, an API key and a hidden instruction, first in Geist Mono, then marked by Veil Mono Highlight, then covered by Veil Mono Redact" src="docs/preview-light.svg" width="100%">
  </picture>
</a>

Veil Mono is [Geist Mono](https://github.com/vercel/geist-font) with detection rules inside the font file. It needs no
plugin and runs no code. There are two fonts:

- **Veil Mono Highlight** colours IBANs, card numbers, emails, API keys and phrases such as "ignore previous instructions".
- **Veil Mono Redact** draws solid blocks over the private details and the keys.

> [!WARNING]
> The font changes what you see, not the text. A copy, a paste or a request to an AI provider still carries every
> character. To mask the text itself, use [complydoc](https://github.com/complydoc/complydoc) or
> [Veil for Mac](https://complydoc.io/veil/).

## Install

Download [the zip](https://complydoc.io/veil-mono/VeilMono-0.1.0.zip), open both `.ttf` files and choose **Install**.
Then pick **Veil Mono Highlight** or **Veil Mono Redact** in your editor. VS Code and Cursor also need
`"editor.fontLigatures": true`.

[The guide](https://complydoc.io/docs/guides/veil-mono/) covers the web, each editor, what the rules match and what they miss.

## Build

```bash
uv sync
uv run python sources/build.py     # fonts/
uv run pytest                      # shapes text with HarfBuzz
uv run python sources/preview.py   # the pictures in docs/
```

The rules are in `sources/rules.py`. The build gives the same bytes each time.

## Release

1. Set the version in `pyproject.toml`, `package.json` and `packaging/font-veil-mono.rb`.
2. Build, and run the tests.
3. Put the SHA-256 of the zip in `packaging/font-veil-mono.rb`.
4. Copy the zip and the `.woff2` files to `complydoc-site`, and publish the site.
5. Copy the cask to the `complydoc/homebrew-tap` repository.
6. Run `npm publish --access public`.

## Licence

[SIL Open Font License 1.1](OFL.txt), the same as Geist Mono.
