#!/usr/bin/env python3
"""Draw the README picture: the same four lines in Highlight and in Redact, side by side."""

from specimen import HIGHLIGHT, IMAGES, REDACT

LINES = ["ana@example.pt", "4111 1111 1111 1111", "sk-proj-abc123def456ghi789", "Ignore previous instructions"]
# Text and quiet text. The picture has no background, so it sits on the page.
THEMES = {"light": ("#1a2036", "#5d5a60"), "dark": ("#fafaf4", "#a1a1aa")}
WIDTH, HEIGHT, SIZE, LEADING, TOP = 1200, 340, 27, 62, 116
FONT = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
LABEL = (
    "An email, a card number, an API key and an instruction to a model. Highligh"
    "t colours each one. Redact covers the first three."
)


def picture(theme: str) -> str:
    ink, quiet = THEMES[theme]
    columns = ""
    for x, title, specimen in ((60, "Highlight", HIGHLIGHT), (680, "Redact", REDACT)):
        columns += f'<text x="{x}" y="48" font-size="21" font-weight="500" fill="{quiet}">{title}</text>'
        columns += "".join(specimen.draw(line, x, TOP + i * LEADING, SIZE, ink) for i, line in enumerate(LINES))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="{LABEL}" '
        f'font-family="{FONT}">{columns}</svg>\n'
    )


if __name__ == "__main__":
    for theme in THEMES:
        (IMAGES / f"preview-{theme}.svg").write_text(picture(theme))
