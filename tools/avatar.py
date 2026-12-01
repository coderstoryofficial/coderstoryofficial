"""Draws a square profile picture (the "Cs" monogram) in the brand style.

Run: tools/.venv/bin/python tools/avatar.py   (writes extras/avatar.svg)
GitHub crops profile pictures to a circle, so the monogram stays inside the middle.
"""
import os

from svgtext import load_fonts, run

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRIMSON, CHARCOAL, WHITE = "#fa003f", "#151515", "#ffffff"
SIDE = 800


def main():
    f = load_fonts()
    size, tr, gap = 430, -0.03, 0.01
    wc = f["serif"].width("C", size, tr)
    ws = f["serifi"].width("s", size, tr)
    x = (SIDE - (wc + gap * size + ws)) / 2
    base = SIDE / 2 + size * 0.33
    c, _ = run(f["serif"], "C", x, base, size, tr, fill=WHITE)
    s, _ = run(f["serifi"], "s", x + wc + gap * size, base, size, tr, fill=CRIMSON)
    defs = "".join(font.defs() for font in f.values())
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SIDE} {SIDE}" width="{SIDE}" height="{SIDE}" '
           f'role="img" aria-labelledby="t"><title id="t">Coderstory monogram</title><defs>{defs}</defs>'
           f'<rect width="{SIDE}" height="{SIDE}" fill="{CHARCOAL}"/>{c}{s}</svg>')
    out = os.path.join(ROOT, "extras")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "avatar.svg"), "w", encoding="utf-8") as fh:
        fh.write(svg)
    print("wrote extras/avatar.svg")


if __name__ == "__main__":
    main()
