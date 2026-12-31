#!/usr/bin/env python3
"""Build Veil Mono Highlight and Veil Mono Redact from Geist Mono into fonts/."""

from __future__ import annotations

import copy
import tomllib
import zipfile
from pathlib import Path

from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable

import rules

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "fonts"
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
STAMP = (2026, 12, 31, 0, 0, 0)

# Index in the palette. TEXT is COLR's own index for the colour of the surrounding text.
PALETTE = ["#DC2626", "#FEE2E2", "#B45309", "#FEF3C7", "#7C3AED", "#EDE9FE", "#FFFFFF"]
TEXT = 0xFFFF
STYLES = {"sec": (1, 0), "pii": (3, 2), "inj": (5, 4)}

ZERO_WIDTH = [0x00AD, 0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF]
BIDI = [0x200E, 0x200F, *range(0x202A, 0x202F), *range(0x2066, 0x206A)]


def shape(*contours: list[tuple[int, int]]):
    pen = TTGlyphPen(None)
    for points in contours:
        pen.moveTo(points[0])
        for point in points[1:]:
            pen.lineTo(point)
        pen.closePath()
    return pen.glyph()


def box(x0: int, y0: int, x1: int, y1: int) -> list[tuple[int, int]]:
    return [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]


def rgba(colour: str) -> tuple[float, ...]:
    return tuple(int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)) + (1.0,)


def rename(font: TTFont, family: str) -> None:
    postscript = f"{family.replace(' ', '')}-Regular"
    names = font["name"]
    names.names = [r for r in names.names if r.nameID not in (7, 16, 17)]
    major, minor, patch = (int(part) for part in VERSION.split("."))
    values = {
        0: names.getDebugName(0) + ". Copyright 2026 The Veil Mono Project Authors (https://github.com/complydoc/veil-mono)",
        1: family,
        2: "Regular",
        3: f"{VERSION};CPLY;{postscript}",
        4: family,
        5: f"Version {major}.{minor:02d}{patch}",
        6: postscript,
        10: "Geist Mono with rules that mark private details, secrets and hidden characters.",
        11: "https://complydoc.io/veil-mono/",
    }
    for name_id, value in values.items():
        names.setName(value, name_id, 3, 1, 0x409)
        names.removeNames(nameID=name_id, platformID=1)
    font["head"].fontRevision = major + minor / 100 + patch / 1000
    font["OS/2"].achVendID = "CPLY"


def build(family: str, redact: bool) -> TTFont:
    font = TTFont(ROOT / "sources" / "GeistMono-Regular.ttf", recalcTimestamp=False)
    cmap, glyf, hmtx = font.getBestCmap(), font["glyf"], font["hmtx"]
    order = list(font.getGlyphOrder())
    width = hmtx["space"][0]
    top, bottom = font["OS/2"].sTypoAscender, font["OS/2"].sTypoDescender
    layers: dict[str, list[tuple[str, int]]] = {}

    def add(name: str, outline, advance: int = width) -> str:
        glyf[name] = outline
        outline.recalcBounds(glyf)
        hmtx[name] = (advance, getattr(outline, "xMin", 0) or 0)
        order.append(name)
        return name

    def name_of(char: str) -> str:
        return cmap[ord(char)]

    # Backgrounds reach into the next cell, which is drawn later, so no hairline shows between them.
    pill = add("veil.pill", shape(box(0, bottom + 40, width + 60, top - 40)))
    diamond = [(300, 535), (430, 355), (300, 175), (170, 355)]
    solid = add("veil.solid", shape(box(40, bottom + 120, width - 40, top - 120)))
    dot = add("veil.dot", shape(diamond))
    frame_box = shape(box(30, -100, width - 30, 810), box(100, -30, width - 100, 740)[::-1])

    for char in rules.STYLED:
        plain = name_of(char)
        for style, (ground, ink) in STYLES.items():
            styled = add(f"{plain}.{style}", copy.deepcopy(glyf[plain]))
            layers[styled] = [(pill, ground), (plain, ink)]
        add(f"{plain}.red", shape(box(-12, -120, width + 50, 780)))
        if char in rules.EMAIL_AT:
            add(f"{plain}.eml", copy.deepcopy(glyf[plain]))

    raw_zero = add("veil.zero.raw", copy.deepcopy(glyf[solid]))
    zero = add("veil.zero", shape(box(40, bottom + 120, width - 40, top - 120), diamond[::-1]))
    layers[zero] = [(solid, 4), (dot, 6)]
    raw_bidi = add("veil.bidi.raw", copy.deepcopy(frame_box))
    bidi = add("veil.bidi", frame_box)
    layers[bidi] = [(bidi, 4)]

    # A shaper hides default-ignorable characters unless a rule replaced their glyph.
    tags = {}
    extra = {cp: raw_zero for cp in ZERO_WIDTH} | {cp: raw_bidi for cp in BIDI}
    for char in rules.STYLED[:-1]:
        raw = add(f"{name_of(char)}.tag", copy.deepcopy(glyf[name_of(char)]))
        tags[raw] = f"{name_of(char)}.inj"
        extra[0xE0000 + ord(char)] = raw

    font.setGlyphOrder(order)
    full = CmapSubtable.newSubtable(12)
    full.platformID, full.platEncID, full.language = 3, 10, 0
    full.cmap = {**cmap, **extra}
    font["cmap"].tables.append(full)
    for table in font["cmap"].tables:
        if table.format == 4:
            table.cmap.update({cp: g for cp, g in extra.items() if cp <= 0xFFFF})

    font["CPAL"] = buildCPAL([[rgba(c) for c in PALETTE]])
    font["COLR"] = buildCOLR(layers, version=0)
    del font["GSUB"]
    source = rules.build(name_of, {raw_zero: zero, raw_bidi: bidi}, tags, redact)
    addOpenTypeFeaturesFromString(font, source)
    rename(font, family)
    return font


def main() -> None:
    OUT.mkdir(exist_ok=True)
    made = []
    for variant in ("Highlight", "Redact"):
        font = build(f"Veil Mono {variant}", variant == "Redact")
        for flavor, suffix in ((None, "ttf"), ("woff2", "woff2")):
            font.flavor = flavor
            path = OUT / f"VeilMono-{variant}.{suffix}"
            font.save(path)
            made.append(path)
            print(f"{path.name} {path.stat().st_size / 1024:.0f} KB")
    with zipfile.ZipFile(OUT / f"VeilMono-{VERSION}.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for path in [*made, ROOT / "OFL.txt"]:
            info = zipfile.ZipInfo(path.name, STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, path.read_bytes())


if __name__ == "__main__":
    main()
