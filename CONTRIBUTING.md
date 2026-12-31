# Contributing

A value the font misses, or marks when it should not, is a bug worth an
[issue](https://github.com/complydoc/veil-mono/issues). Say which app you use, and make up a value of the same shape. Do
not send a real one.

## Build

You need [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run python sources/build.py     # fonts/, and the zip in dist/
uv run pytest                      # shapes text with HarfBuzz, as Chrome does
uv run ruff check && uv run ruff format --check
```

The same sources give the same bytes, and the checks fail when `fonts/` does not match `sources/`.

## Change a rule

1. Add a value to `tests/test_shaping.py`, and one that looks similar and must stay plain.
2. Change `sources/rules.py`. [How it works](docs/how-it-works.md) explains the order of the rules.
3. Build, test, and commit `fonts/` with the change.

After a change to how the font looks, draw the pictures again:

```bash
uv run python sources/preview.py
uv run python sources/diagram.py
```

## Release

1. Set the version in `pyproject.toml` and `package.json`, build, and merge.
2. Create the GitHub release `v<version>` with the zip from `dist/`.
3. Copy the zip and the `.woff2` files to the complydoc.io site.
4. Set the version and the SHA-256 of the zip in the cask in `complydoc/homebrew-tap`.

## Licence of your work

Changes to the fonts are under the [SIL Open Font License](OFL.txt). Changes to the code are under the
[MIT License](LICENSE-MIT).
