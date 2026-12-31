#!/usr/bin/env python3
"""Draw the diagram of how the font works, and of where the text stays readable."""

from html import escape

from specimen import GEIST, HIGHLIGHT, IMAGES, REDACT

CARD = "4111 1111 1111 1111"
WIDTH, HEIGHT = 1240, 700
INK, SOFT, QUIET = "#232329", "#4a4b57", "#60616d"
PANEL, WHITE, LINE = "#f7f7f9", "#ffffff", "#d5d5de"
FONT = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
LABEL = (
    "How Veil Mono works. You type a card number and the app stores its characters. The font looks at each "
    "character and its neighbours, a rule swaps the drawings, and the screen shows a marked or covered number. "
    "The stored characters never change, so a copy, a saved file and a message to an AI still hold the real number. "
    "Only a screenshot, a call or a recording carries the blocks."
)
VEIL = (
    '<g transform="translate({x} {y}) scale(.28)"><rect width="128" height="128" rx="28" fill="#0a0a0a"/>'
    '<path fill="#fff" transform="translate(64 66) scale(.88) translate(-50 -52)" '
    'd="M6 14L34 14L64 65.82L50 90ZM78 14L94 14L67 60.64L59 46.82ZM62 14L71 14L55.5 40.77L51 33Z"/></g>'
)


def text(x: float, y: float, words: str, size: float = 13, weight: int = 400, fill: str = QUIET, end: str = "") -> str:
    anchor = f' text-anchor="{end}"' if end else ""
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}"{anchor}>{escape(words)}</text>'
    )


def panel(x: float, y: float, width: float, height: float, radius: int = 18, fill: str = PANEL) -> str:
    return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" fill="{fill}" stroke="{LINE}"/>'


def arrow(path: str) -> str:
    return f'<path d="{path}" fill="none" stroke="{QUIET}" stroke-width="1.5" marker-end="url(#arrow)"/>'


def step(x: int, title: str, subtitle: str, notes: list[str]) -> str:
    rule = f'<line x1="{x + 20}" y1="250" x2="{x + 240}" y2="250" stroke="#e2e2ea"/>'
    lines = "".join(text(x + 20, 360 + i * 22, note) for i, note in enumerate(notes))
    return (
        panel(x, 176, 260, 224, 16)
        + text(x + 20, 210, title, 16, 600, INK)
        + text(x + 20, 232, subtitle, 12.5, 500, SOFT)
        + rule
        + lines
    )


def typed() -> str:
    codes = " ".join(f"{ord(c):02X}" for c in CARD[:7])
    return (
        step(
            40,
            "1. You type",
            "The app stores the characters",
            ["Each one is a code: 34 is a 4.", "The font never changes it."],
        )
        + GEIST.draw(CARD, 60, 290, 19, INK)
        + GEIST.draw(f"{codes} …", 60, 322, 14, QUIET)
    )


def matched() -> str:
    """One slot for each digit, and what the rule for cards accepts there."""
    slots = ""
    for place, char in enumerate(CARD):
        if char != " ":
            x = 360 + place * 11.4
            slots += f'<rect x="{x + 0.7:.1f}" y="271" width="10" height="26" rx="3" fill="{WHITE}" stroke="{LINE}"/>'
    return (
        step(
            340,
            "2. The font looks",
            "At a character and its neighbours",
            ["First digit 2 to 6, then 15 more,", "with nothing joined to either end."],
        )
        + slots
        + GEIST.draw(CARD, 360, 290, 19, INK)
        + GEIST.draw("2-6 0-9 0-9 0-9 …", 360, 322, 14, QUIET)
    )


def swapped() -> str:
    names = GEIST.draw("one", 677, 326, 13, QUIET) + GEIST.draw("one.red", 794, 326, 13, QUIET)
    # Taken from the end of a whole number, because the font covers nothing less.
    block = REDACT.outline("one.red", INK, 804, 304, 0.05)
    return (
        step(
            640,
            "3. A rule swaps",
            "One drawing for another",
            ["The same rules join f and i into ﬁ", "in fonts that have ligatures."],
        )
        + GEIST.outline("one", INK, 672, 304, 0.05)
        + arrow("M720 288H782")
        + block
        + names
    )


def seen() -> str:
    return (
        step(
            940,
            "4. You see",
            "The same text, drawn another way",
            ["Highlight marks it.", "Redact covers it."],
        )
        + HIGHLIGHT.draw(CARD, 960, 284, 19, INK)
        + REDACT.draw(CARD, 960, 324, 19, INK)
    )


def still_there() -> str:
    places = [
        ("Copy and paste", "Into a chat, a form, a terminal"),
        ("Saved file", "On disk, in Git, in a backup"),
        ("Message to an AI", "The model reads every digit"),
    ]
    out = panel(40, 464, 860, 196) + text(68, 498, "The text is not hidden", 17, 600, INK)
    out += text(872, 498, "The real number leaves with it", 13, end="end")
    for i, (title, note) in enumerate(places):
        x = 68 + i * 272
        out += panel(x, 520, 260, 112, 12, WHITE) + text(x + 18, 548, title, 14.5, 600, INK)
        out += GEIST.draw(CARD, x + 18, 580, 19, INK) + text(x + 18, 612, note, 12.5)
    return out


def only_pixels() -> str:
    return (
        panel(940, 464, 260, 196)
        + text(960, 498, "Only the picture is covered", 16, 600, INK)
        + panel(960, 520, 220, 112, 12, WHITE)
        + text(974, 548, "Call or screenshot", 14.5, 600, INK)
        + REDACT.draw(CARD, 974, 580, 16.5, INK)
        + text(974, 612, "Use Redact for this", 12.5)
    )


def diagram() -> str:
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" '
        f'role="img" aria-label="{LABEL}" font-family="{FONT}">',
        '<defs><marker id="arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto">'
        f'<path d="M0 .5L7.5 4L0 7.5z" fill="{QUIET}"/></marker></defs>',
        f'<rect width="{WIDTH}" height="{HEIGHT}" rx="20" fill="{WHITE}"/>',
        panel(40, 36, 1160, 92),
        VEIL.format(x=64, y=64),
        text(116, 78, "Veil Mono", 18, 600, INK),
        text(116, 101, "Geist Mono, with detection rules inside the font file", 13.5),
        text(1172, 88, "No plugin · no program · no connection", 13, end="end"),
        *(typed(), matched(), swapped(), seen()),
        *(arrow(f"M{x} 288H{x + 38}") for x in (300, 600, 900)),
        arrow("M170 400V462"),
        text(184, 436, "the characters, unchanged"),
        arrow("M1070 400V462"),
        text(1056, 436, "the drawing", end="end"),
        *(still_there(), only_pixels()),
        "</svg>",
    ]
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    (IMAGES / "how-it-works.svg").write_text(diagram())
