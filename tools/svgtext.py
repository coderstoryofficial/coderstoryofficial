"""Turn text into SVG glyph outlines (shaped with HarfBuzz, drawn with fontTools).

GitHub shows README SVGs as images, and images cannot load fonts. Outlines keep the brand
typefaces without shipping any font. Each glyph is defined once in <defs> and placed with
<use>, so repeated letters cost almost nothing.
"""
import io
import os

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
FONT_FILES = {
    # key: (id prefix for its glyphs, file, weight to pin for a variable font)
    "serif": ("s", "SourceSerif4-Black.otf", None),
    "serifi": ("i", "source-serif-4-latin-wght-italic.woff2", 900),
    "mono": ("m", "SourceCodePro-Regular.otf", None),
    "monob": ("b", "SourceCodePro-Bold.otf.woff2", None),
}


class Font:
    def __init__(self, key, path, wght=None):
        self.key = key
        tt = TTFont(path)
        if wght is not None and "fvar" in tt:
            tt = instancer.instantiateVariableFont(tt, {"wght": wght})
        buf = io.BytesIO()
        tt.flavor = None
        tt.save(buf)
        data = buf.getvalue()
        self.tt = TTFont(io.BytesIO(data))
        self.upem = self.tt["head"].unitsPerEm
        self.glyphset = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()
        self.hbfont = hb.Font(hb.Face(hb.Blob(data)))
        self.used = {}

    def reset(self):
        """Forget which glyphs were used (call before starting a new SVG file)."""
        self.used = {}

    def _glyph_id(self, gid):
        name = self.order[gid]
        if name not in self.used:
            pen = SVGPathPen(self.glyphset, ntos=lambda v: f"{v:.0f}")
            self.glyphset[name].draw(pen)
            self.used[name] = (f"{self.key}{len(self.used)}", pen.getCommands())
        return self.used[name][0]

    def shape(self, text, tracking=0.0):
        """Return ([(glyph id or None for a space, x in font units, char)], advance in font units).
        tracking is in em, e.g. -0.02."""
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hbfont, buf, {"kern": True, "liga": False})
        out, x = [], 0
        track = tracking * self.upem
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            ch = text[info.cluster]
            if info.codepoint == 0 and ch.strip():
                raise ValueError(f"font {self.key!r} has no glyph for {ch!r}")
            gid = None if not ch.strip() else self._glyph_id(info.codepoint)
            out.append((gid, x + pos.x_offset, ch))
            x += pos.x_advance + track
        return out, x - track

    def width(self, text, size, tracking=0.0):
        return self.shape(text, tracking)[1] * size / self.upem

    def defs(self):
        return "".join(f'<path id="{i}" d="{d}"/>' for i, d in self.used.values())


def load_fonts():
    return {key: Font(prefix, os.path.join(FONT_DIR, name), wght)
            for key, (prefix, name, wght) in FONT_FILES.items()}


def run(font, text, x, y, size, tracking=0.0, fill=None, cls=None, anchor="start",
        per_letter=None, extra=""):
    """Place one line of text with its baseline at (x, y). Returns (svg, width in px).

    anchor: "start", "middle" or "end".
    per_letter(i, ch) may return attributes for a wrapper <g> around each letter, so letters
    can be animated one by one (CSS transforms on that wrapper move in pixels).
    extra: more attributes for the outer <g> (for example a stroke)."""
    glyphs, adv = font.shape(text, tracking)
    s = size / font.upem
    w = adv * s
    if anchor == "middle":
        x -= w / 2
    elif anchor == "end":
        x -= w
    attrs = (f' fill="{fill}"' if fill else "") + (f' class="{cls}"' if cls else "")
    attrs += f" {extra}" if extra else ""
    if not per_letter:
        parts = [f'<use href="#{gid}" x="{gx:.0f}"/>' for gid, gx, ch in glyphs if gid]
        return (f'<g{attrs} transform="translate({x:.2f} {y:.2f}) scale({s:.5f} {-s:.5f})">'
                + "".join(parts) + "</g>"), w
    parts, li = [], 0
    for gid, gx, ch in glyphs:
        if gid is None:
            continue
        px = x + gx * s
        parts.append(f'<g {per_letter(li, ch) or ""}><use href="#{gid}" '
                     f'transform="translate({px:.2f} {y:.2f}) scale({s:.5f} {-s:.5f})"/></g>')
        li += 1
    return f"<g{attrs}>" + "".join(parts) + "</g>", w
