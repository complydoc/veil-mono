#!/usr/bin/env python3
"""Draw the icon, and the diagram of how the font works and of where the text stays readable."""

from html import escape

from specimen import GEIST, HIGHLIGHT, IMAGES, REDACT

CARD = "4111 1111 1111 1111"
WIDTH, HEIGHT = 1200, 716
INK, SOFT, WHITE = "#1a2036", "#4d5268", "#ffffff"
CREAM, SKY, SUN = "#f4f3ec", "#d3ecfd", "#ffeebb"
BLUE, YELLOW, EYES = "#5cb6fb", "#ffc02e", "#101828"
FONT = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
LABEL = (
    "How Veil Mono works. You type a card number. The font spots four groups of four digits and swaps the drawings: "
    "Highlight colours each digit and Redact draws a block. On your screen, in a call or in a screenshot, the number "
    "is covered. The text itself still holds the number, so a copy, a saved file and a message to an AI show it."
)

# complydoc's mascot, 16 cells by 15, as on the site. Only the eyes change.
CAT = "M2 0h1v1h1v1h1v1h6v-1h1v-1h1v-1h1v1h1v3h1v11h-3v-1h-2v1h-6v-1h-2v1h-3v-11h1v-3h1z"
HIDING = "M3 8h3v1h-3zM10 8h3v1h-3z"


def awake(x: int, y: int) -> str:
    """Open eyes that look `x` cells to the right and `y` cells down."""
    return "".join(f"M{left + x} {6 + y}h2v3h-2z" for left in (4, 10))


def cat(x: float, y: float, size: float, colour: str, eyes: str) -> str:
    return (
        f'<g transform="translate({x} {y}) scale({size / 16:g})" shape-rendering="crispEdges">'
        f'<path fill="{colour}" d="{CAT}"/><path fill="{EYES}" d="{eyes}"/></g>'
    )


def text(x: float, y: float, words: str, size: float, weight: int = 400, fill: str = INK) -> str:
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}">{escape(words)}</text>'


def box(x: float, y: float, width: float, height: float, radius: int, fill: str) -> str:
    return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" fill="{fill}"/>'


def arrow(x: float, y: float) -> str:
    return (
        f'<path d="M{x} {y}h30m-9 -9l9 9l-9 9" fill="none" stroke="{INK}" stroke-width="2.5" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
    )


def step(x: float, title: str, note: str) -> str:
    return text(x, 74, title, 25, 600) + text(x, 214, note, 18, 400, SOFT)


def steps() -> str:
    """From the keyboard to the screen, on one line."""
    groups = "".join(box(431 + i * 72, 120, 66, 44, 8, WHITE) for i in range(4))
    # A whole number, because the font marks and covers nothing less. Only its last digit is shown.
    marked = HIGHLIGHT.draw(CARD, 936 - 18 * 24, 156, 40, INK)
    return (
        box(0, 0, WIDTH, 264, 24, CREAM)
        + step(44, "You type", "The app keeps every character.")
        + GEIST.draw(CARD, 44, 150, 24, INK)
        + arrow(352, 142)
        + step(431, "The font spots a pattern", "Four groups of four is a card.")
        + groups
        + GEIST.draw(CARD, 435, 150, 24, INK)
        + arrow(752, 142)
        + step(832, "It swaps the drawings", "Highlight colours. Redact covers.")
        + GEIST.outline("one", INK, 832, 156, 0.04)
        + arrow(876, 142)
        + f'<svg x="936" y="100" width="24" height="80" viewBox="936 100 24 80">{marked}</svg>'
        + REDACT.outline("one.red", INK, 984, 156, 0.04)
    )


def result(x: float, paper: str, title: str, number: str, notes: tuple[str, str], pet: str) -> str:
    lines = "".join(text(x + 44, 602 + i * 30, note, 20, 400, SOFT) for i, note in enumerate(notes))
    return box(x, 288, 588, 428, 24, paper) + text(x + 44, 362, title, 32, 600) + number + lines + pet


def diagram() -> str:
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" '
        f'role="img" aria-label="{LABEL}" font-family="{FONT}">',
        steps(),
        result(
            0,
            SKY,
            "On your screen, it is covered",
            box(44, 404, 500, 92, 12, WHITE) + REDACT.draw(CARD, 72, 463, 39, INK),
            ("In a call, a recording", "or a screenshot"),
            cat(364, 548.5, 180, BLUE, HIDING),
        ),
        result(
            612,
            SUN,
            "In the text, it is still there",
            box(656, 404, 500, 92, 12, WHITE) + GEIST.draw(CARD, 684, 463, 39, INK),
            ("In a copy, a saved file", "or a message to an AI"),
            cat(976, 548.5, 180, YELLOW, awake(-1, -2)),
        ),
        "</svg>",
    ]
    return "\n".join(parts) + "\n"


def icon() -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" role="img" aria-label="Veil Mono">'
        f"{cat(0, 0.5, 16, BLUE, HIDING)}</svg>\n"
    )


if __name__ == "__main__":
    (IMAGES / "how-it-works.svg").write_text(diagram())
    (IMAGES / "icon.svg").write_text(icon())
