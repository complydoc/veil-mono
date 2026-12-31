"""Draw text with a font as SVG paths, with the glyphs the font really picks.

GitHub removes web fonts from a README, so its pictures cannot use the fonts themselves.
"""

from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
IMAGES = ROOT / ".github" / "images"
# COLR's own index for "the colour of the surrounding text".
TEXT_COLOUR = 0xFFFF


class Specimen:
    def __init__(self, path: Path) -> None:
        font = TTFont(path)
        self.shaper = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))
        self.glyphs = font.getGlyphSet()
        self.layers = font["COLR"].ColorLayers if "COLR" in font else {}
        self.palette = (
            [f"#{c.red:02x}{c.green:02x}{c.blue:02x}" for c in font["CPAL"].palettes[0]] if self.layers else []
        )

    def outline(self, name: str, fill: str, x: float, y: float, scale: float) -> str:
        pen = SVGPathPen(self.glyphs, ntos=lambda n: f"{n:.0f}")
        self.glyphs[name].draw(pen)
        path = pen.getCommands()
        place = f"translate({x:.1f} {y}) scale({scale} -{scale})"
        return f'<path fill="{fill}" transform="{place}" d="{path}"/>' if path else ""

    def draw(self, text: str, x: float, y: float, size: float, ink: str) -> str:
        """One line of text, with its baseline at `y`."""
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(self.shaper, buffer)
        out, scale = [], size / 1000
        for info, position in zip(buffer.glyph_infos, buffer.glyph_positions, strict=True):
            name = self.shaper.glyph_to_string(info.codepoint)
            if name == ".notdef":
                continue
            if name in self.layers:
                for layer in self.layers[name]:
                    fill = ink if layer.colorID == TEXT_COLOUR else self.palette[layer.colorID]
                    out.append(self.outline(layer.name, fill, x, y, scale))
            else:
                out.append(self.outline(name, ink, x, y, scale))
            x += position.x_advance * scale
        return "".join(out)


GEIST = Specimen(ROOT / "sources" / "GeistMono-Regular.ttf")
HIGHLIGHT = Specimen(ROOT / "fonts" / "VeilMono-Highlight.ttf")
REDACT = Specimen(ROOT / "fonts" / "VeilMono-Redact.ttf")
