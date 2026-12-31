#!/usr/bin/env python3
"""Build Veil Mono Highlight and Veil Mono Redact from Geist Mono.

The fonts go to `fonts/`, and the zip people download goes to `dist/`.
"""

import copy
import tomllib
import zipfile
from pathlib import Path

import rules
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from fontTools.ttLib.tables._g_l_y_f import Glyph

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "sources" / "GeistMono-Regular.ttf"
FONTS = ROOT / "fonts"
DIST = ROOT / "dist"
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
# A fixed date in the zip, so the same sources give the same bytes.
ZIP_DATE = (2026, 12, 31, 0, 0, 0)

# The colours of the cats: blue, yellow and coral papers with one dark ink, then the coral of hidden characters.
PALETTE = ["#1A2036", "#D3ECFD", "#FFEEBB", "#FFE0CB", "#FF8051", "#FFFFFF"]
CORAL, WHITE = 4, 5
# Background and text colour of each style, as places in the palette.
STYLES = {"pii": (1, 0), "sec": (2, 0), "inj": (3, 0)}

ZERO_WIDTH = [0x00AD, 0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF]
TEXT_DIRECTION = [0x200E, 0x200F, *range(0x202A, 0x202F), *range(0x2066, 0x206A)]
# Unicode tag characters are an invisible copy of ASCII that starts here.
TAGS = 0xE0000

Contour = list[tuple[int, int]]


def shape(*contours: Contour) -> Glyph:
    pen = TTGlyphPen(None)
    for points in contours:
        pen.moveTo(points[0])
        for point in points[1:]:
            pen.lineTo(point)
        pen.closePath()
    return pen.glyph()


def box(x0: int, y0: int, x1: int, y1: int) -> Contour:
    return [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]


def rgba(colour: str) -> tuple[float, ...]:
    return (*(int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)), 1.0)


class Drawings:
    """The glyphs Veil Mono adds to Geist Mono, and the coloured layers some of them have."""

    def __init__(self, font: TTFont) -> None:
        self.font = font
        self.cmap = font.getBestCmap()
        self.order = list(font.getGlyphOrder())
        self.layers: dict[str, list[tuple[str, int]]] = {}
        # Hidden character -> its own glyph, and that glyph -> the one the rules draw instead.
        self.hidden: dict[int, str] = {}
        self.shown: dict[str, str] = {}

        self.width = font["hmtx"]["space"][0]
        self.top = font["OS/2"].sTypoAscender
        self.bottom = font["OS/2"].sTypoDescender

    def name_of(self, char: str) -> str:
        return self.cmap[ord(char)]

    def add(self, name: str, outline: Glyph) -> str:
        self.font["glyf"][name] = outline
        outline.recalcBounds(self.font["glyf"])
        self.font["hmtx"][name] = (self.width, getattr(outline, "xMin", 0))
        self.order.append(name)
        return name

    def copy(self, source: str, name: str) -> str:
        return self.add(name, copy.deepcopy(self.font["glyf"][source]))

    def draw_all(self) -> None:
        # Backgrounds reach into the next cell, which is drawn later, so no hairline shows between them.
        pill = self.add("veil.pill", shape(box(0, self.bottom + 40, self.width + 60, self.top - 40)))
        block = box(40, self.bottom + 120, self.width - 40, self.top - 120)
        diamond = [(300, 535), (430, 355), (300, 175), (170, 355)]
        solid = self.add("veil.solid", shape(block))
        dot = self.add("veil.dot", shape(diamond))

        for char in rules.STYLED:
            self.draw_styles(char, pill)

        zero = self.draw_hidden("veil.zero", shape(block), shape(block, diamond[::-1]), ZERO_WIDTH)
        self.layers[zero] = [(solid, CORAL), (dot, WHITE)]
        frame = shape(box(30, -100, self.width - 30, 810), box(100, -30, self.width - 100, 740)[::-1])
        bidi = self.draw_hidden("veil.bidi", copy.deepcopy(frame), frame, TEXT_DIRECTION)
        self.layers[bidi] = [(bidi, CORAL)]

        for char in rules.STYLED:
            if char != rules.NBSP:
                plain = self.name_of(char)
                tag = self.copy(plain, f"{plain}.tag")
                self.hidden[TAGS + ord(char)] = tag
                self.shown[tag] = f"{plain}.inj"

    def draw_styles(self, char: str, pill: str) -> None:
        """The versions of one character that the rules swap in."""
        plain = self.name_of(char)
        for style, (background, ink) in STYLES.items():
            styled = self.copy(plain, f"{plain}.{style}")
            self.layers[styled] = [(pill, background), (plain, ink)]
        self.add(f"{plain}.red", shape(box(-12, -120, self.width + 50, 780)))
        if char in rules.EMAIL_AT:
            self.copy(plain, f"{plain}.eml")

    def draw_hidden(self, name: str, raw: Glyph, drawn: Glyph, characters: list[int]) -> str:
        """Two glyphs, because a shaper hides these characters unless a rule replaced their glyph."""
        self.add(f"{name}.raw", raw)
        self.add(name, drawn)
        self.hidden |= dict.fromkeys(characters, f"{name}.raw")
        self.shown[f"{name}.raw"] = name
        return name


def map_characters(font: TTFont, cmap: dict[int, str], hidden: dict[int, str]) -> None:
    """Give the hidden characters a glyph, in the old character table and in a new full one."""
    full = CmapSubtable.newSubtable(12)
    full.platformID, full.platEncID, full.language = 3, 10, 0
    full.cmap = {**cmap, **hidden}
    font["cmap"].tables.append(full)
    for table in font["cmap"].tables:
        if table.format == 4:
            table.cmap.update({code: glyph for code, glyph in hidden.items() if code <= 0xFFFF})


def rename(font: TTFont, family: str) -> None:
    """Set the names, and keep the designers, the copyright and the licence of Geist Mono."""
    postscript = f"{family.replace(' ', '')}-Regular"
    major, minor, patch = (int(part) for part in VERSION.split("."))
    names = font["name"]
    copyright_ = "Copyright 2026 The Veil Mono Project Authors (https://github.com/complydoc/veil-mono)"
    values = {
        0: f"{names.getDebugName(0)}. {copyright_}",
        1: family,
        2: "Regular",
        3: f"{VERSION};CPLY;{postscript}",
        4: family,
        5: f"Version {major}.{minor:02d}{patch}",
        6: postscript,
        10: "Geist Mono with rules that mark private details, secrets and hidden characters.",
        11: "https://complydoc.io/veil-mono/",
    }
    names.names = [record for record in names.names if record.nameID not in (7, 16, 17)]
    for name_id, value in values.items():
        names.setName(value, name_id, 3, 1, 0x409)
        names.removeNames(nameID=name_id, platformID=1)
    font["head"].fontRevision = major + minor / 100 + patch / 1000
    font["OS/2"].achVendID = "CPLY"


def build(family: str, redact: bool) -> TTFont:
    font = TTFont(BASE, recalcTimestamp=False)
    drawings = Drawings(font)
    drawings.draw_all()
    font.setGlyphOrder(drawings.order)
    map_characters(font, drawings.cmap, drawings.hidden)
    font["CPAL"] = buildCPAL([[rgba(colour) for colour in PALETTE]])
    font["COLR"] = buildCOLR(drawings.layers, version=0)
    del font["GSUB"]
    addOpenTypeFeaturesFromString(font, rules.Rules(drawings.name_of).feature(drawings.shown, redact))
    rename(font, family)
    return font


def pack(files: list[Path], target: Path) -> None:
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            info = zipfile.ZipInfo(path.name, ZIP_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, path.read_bytes())


def main() -> None:
    FONTS.mkdir(exist_ok=True)
    DIST.mkdir(exist_ok=True)
    made = []
    for variant in ("Highlight", "Redact"):
        font = build(f"Veil Mono {variant}", redact=variant == "Redact")
        for flavor, suffix in ((None, "ttf"), ("woff2", "woff2")):
            font.flavor = flavor
            made.append(FONTS / f"VeilMono-{variant}.{suffix}")
            font.save(made[-1])
    made.append(DIST / f"VeilMono-{VERSION}.zip")
    pack([*made[:-1], ROOT / "OFL.txt"], made[-1])
    for path in made:
        print(f"{path.relative_to(ROOT)} {path.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
