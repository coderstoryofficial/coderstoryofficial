"""Draws every image of the profile README, each in a dark and a light variant.

Run: tools/.venv/bin/python tools/build.py   (writes assets/<name>-dark.svg and -light.svg)

To change wording, edit the text in the function for that image and run this again.
Motion rule: entrance animations only in the hero (it is on screen when the page opens);
everything further down loops, because visitors scroll to it after an entrance would be over.
"""
import html
import math
import os
import random

from svgtext import load_fonts, run

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")

CRIMSON, CHARCOAL, WHITE = "#fa003f", "#151515", "#ffffff"
W = 1200
EASE = "cubic-bezier(.16,1,.3,1)"
REDUCED = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"


class Theme:
    accent = CRIMSON
    on_accent = CHARCOAL

    def __init__(self, name, ink, panel):
        self.name, self.ink, self.panel = name, ink, panel

    def dim(self, opacity, floor=0.62):
        """Opacity for secondary text. Charcoal on white needs at least .62 to stay readable
        (4.5:1); white on the dark page is fine from .5."""
        return f"{opacity if self.name == 'dark' else max(opacity, floor):.2f}"


DARK = Theme("dark", WHITE, CHARCOAL)
LIGHT = Theme("light", CHARCOAL, WHITE)
F = load_fonts()


def document(w, h, title, style, body):
    defs = "".join(f.defs() for f in F.values())
    for f in F.values():
        f.reset()
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" width="{w:.0f}" '
            f'height="{h:.0f}" role="img" aria-labelledby="t"><title id="t">{html.escape(title)}</title>'
            f"<style>{style}{REDUCED}</style><defs>{defs}</defs>{body}</svg>")


def grain(t, w, h):
    v = "1" if t is DARK else ".08"
    return ('<filter id="grain" x="0" y="0" width="100%" height="100%">'
            '<feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" stitchTiles="stitch"/>'
            f'<feColorMatrix values="0 0 0 0 {v} 0 0 0 0 {v} 0 0 0 0 {v} 0 0 0 .05 0"/></filter>'
            f'<rect width="{w}" height="{h}" filter="url(#grain)"/>')


# ------------------------------------------------------------------ hero
def hero(t):
    tr, pad, gap = -0.03, 48, 0.015
    w1 = F["serif"].width("Coder", 1, tr)
    w2 = F["serifi"].width("story", 1, tr)
    size = (W - 2 * pad) / (w1 + w2 + gap)
    base = 92 + size * 0.75
    band_h = 64
    h = round(base + size * 0.26 + 24 + band_h)
    band_y = h - band_h

    def rise(offset):
        return lambda i, ch: f'class="rise" style="animation-delay:{offset + i * 55}ms"'

    coder, _ = run(F["serif"], "Coder", pad, base, size, tr, fill=t.ink, per_letter=rise(250))
    story, _ = run(F["serifi"], "story", pad + (w1 + gap) * size, base, size, tr, fill=t.accent,
                   per_letter=rise(250 + 5 * 55))
    m_l, _ = run(F["mono"], "(CS) CODERSTORY", pad, 52, 13, 0.14, fill=t.ink)
    m_c, _ = run(F["mono"], "SAAS BUILDER / CONTENT CREATOR", W / 2, 52, 13, 0.14, fill=t.ink, anchor="middle")
    m_r, _ = run(F["mono"], "BUCHAREST, RO", W - pad, 52, 13, 0.14, fill=t.ink, anchor="end")
    note, _ = run(F["mono"], "(2020 — NOW)", W - pad, base - size * 0.62, 15, 0.08, fill=t.accent, anchor="end")

    phrase = "BUILDING SAAS  •  MAKING CONTENT  •  SHIPPING IN PUBLIC  •  "
    pw = F["monob"].width(phrase, 22, 0.06) + 22 * 0.06
    copies = math.ceil(W / pw) + 1
    tick = "".join(run(F["monob"], phrase, k * pw, band_y + 40, 22, 0.06)[0] for k in range(copies))

    style = (f".rise{{animation:rise 1.1s {EASE} both}}"
             f"@keyframes rise{{from{{transform:translateY({size * 1.05:.0f}px)}}}}"
             ".fade{animation:fade 1.2s ease .9s both}@keyframes fade{from{opacity:0}}"
             f".tick{{animation:tick 22s linear infinite}}@keyframes tick{{to{{transform:translateX({-pw:.2f}px)}}}}"
             ".glow{animation:glow 14s ease-in-out infinite alternate}"
             "@keyframes glow{to{transform:translate(520px,40px)}}"
             f".rule{{transform-box:fill-box;transform-origin:left;animation:rule 1.4s {EASE} .1s both}}"
             "@keyframes rule{from{transform:scaleX(0)}}")
    glow_op = ".22" if t is DARK else ".13"
    body = ('<clipPath id="frame"><rect width="{W}" height="{h}" rx="16"/></clipPath>'
            '<g clip-path="url(#frame)">'
            '<rect width="{W}" height="{h}" fill="{panel}"/>'
            '<radialGradient id="glow"><stop offset="0" stop-color="{accent}" stop-opacity="{glow_op}"/>'
            '<stop offset="1" stop-color="{accent}" stop-opacity="0"/></radialGradient>'
            '<ellipse class="glow" cx="300" cy="{gy:.0f}" rx="420" ry="220" fill="url(#glow)"/>'
            "{grain}"
            '<g class="fade" opacity=".62">{m_l}{m_c}{m_r}</g>'
            '<rect class="rule" x="{pad}" y="74" width="{rw}" height="1" fill="{ink}" opacity=".16"/>'
            '<clipPath id="line"><rect x="0" y="{ct:.0f}" width="{W}" height="{chh:.0f}"/></clipPath>'
            '<g clip-path="url(#line)">{coder}{story}</g>'
            '<g class="fade">{note}</g>'
            '<rect y="{band_y}" width="{W}" height="{band_h}" fill="{accent}"/>'
            '<g class="tick" fill="{on_accent}">{tick}</g>'
            "</g>"
            '<rect x=".5" y=".5" width="{bw}" height="{bh}" rx="15.5" fill="none" stroke="{ink}" stroke-opacity=".12"/>'
            ).format(W=W, h=h, panel=t.panel, accent=t.accent, glow_op=glow_op, gy=base - size * 0.3,
                     grain=grain(t, W, h), m_l=m_l, m_c=m_c, m_r=m_r, pad=pad, rw=W - 2 * pad, ink=t.ink,
                     ct=base - size * 0.8, chh=size * 1.07, coder=coder, story=story, note=note,
                     band_y=band_y, band_h=band_h, on_accent=t.on_accent, tick=tick, bw=W - 1, bh=h - 1)
    return document(W, h, "Coderstory: SaaS builder and content creator, Bucharest", style, body)


# ------------------------------------------------------------------ section headings
def heading(t, index, title, tag):
    h = 92
    idx, _ = run(F["monob"], f"({index})", 2, 63, 20, 0.04, fill=t.accent)
    ttl, tw = run(F["serif"], title, 86, 66, 56, -0.02, fill=t.ink)
    tg, gw = run(F["mono"], tag, W - 2, 52, 14, 0.14, fill=t.ink, anchor="end")
    x0, x1 = 86 + tw + 28, W - 2 - gw - 28
    dash = 96
    style = (".scan{animation:scan 3.4s ease-in-out infinite alternate}"
             f"@keyframes scan{{to{{transform:translateX({x1 - x0 - dash:.0f}px)}}}}")
    body = (f"{idx}{ttl}<g opacity=\"{t.dim(.6)}\">{tg}</g>"
            f'<rect x="{x0:.0f}" y="47" width="{x1 - x0:.0f}" height="1" fill="{t.ink}" opacity=".22"/>'
            f'<rect class="scan" x="{x0:.0f}" y="46" width="{dash}" height="3" fill="{t.accent}"/>')
    return document(W, h, f"({index}) {title}", style, body)


# ------------------------------------------------------------------ (01) what I build
def build_cards(t):
    h, cw, gap, pad = 268, 588, 24, 36
    cards = [
        ("(A) SAAS", "Software products",
         ["Small, focused tools: designed, coded", "and shipped solo, idea to launch."], "caret"),
        ("(B) CONTENT", "Short videos",
         ["The story behind the code: building,", "AI coding and the honest numbers."], "wave"),
    ]
    rnd = random.Random(11)
    parts = []
    for k, (label, title, lines, deco) in enumerate(cards):
        x = k * (cw + gap)
        right = x + cw - pad
        parts.append(f'<rect x="{x + .5}" y=".5" width="{cw - 1}" height="{h - 1}" rx="16" fill="{t.panel}" '
                     f'stroke="{t.ink}" stroke-opacity=".14"/>')
        parts.append(run(F["monob"], label, x + pad, 60, 15, 0.14, fill=t.accent)[0])
        parts.append(run(F["serif"], title, x + pad, 136, 52, -0.02, fill=t.ink)[0])
        body = "".join(run(F["mono"], line, x + pad, 186 + j * 32, 21, 0, fill=t.ink)[0]
                       for j, line in enumerate(lines))
        parts.append(f'<g opacity=".66">{body}</g>')
        if deco == "caret":
            parts.append(f'<g opacity="{t.dim(.5)}">' + run(F["monob"], ">", right - 36, 62, 26, 0, fill=t.ink)[0] + "</g>")
            parts.append(f'<rect class="blink" x="{right - 17}" y="58" width="17" height="4" fill="{t.accent}"/>')
        else:
            for b in range(9):
                bh = 8 + rnd.random() * 24
                parts.append(f'<rect class="wv" x="{right - 68 + b * 8}" y="{52 - bh / 2:.1f}" width="4" '
                             f'height="{bh:.1f}" rx="2" fill="{t.accent}" '
                             f'style="animation-delay:{-rnd.random() * 1.2:.2f}s"/>')
    style = (".blink{animation:blink 1.1s step-end infinite}@keyframes blink{50%{opacity:0}}"
             ".wv{transform-box:fill-box;transform-origin:center;animation:wv 1.1s ease-in-out infinite alternate}"
             "@keyframes wv{from{transform:scaleY(.3)}}")
    return document(W, h, "What I build: software products and short videos", style, "".join(parts))


# ------------------------------------------------------------------ (02) the story so far
def story(t):
    rows = [
        ("2020", "Joined GitHub", "chapter one", ""),
        ("2021", "First JavaScript", "callbacks, promises", ""),
        ("2022", "First small apps", "converters, a mood app", ""),
        ("2024–25", "Going full-stack", "React, Node, APIs", ""),
        ("2026", "SaaS + videos", "build, ship, film", "now"),
        ("NEXT", "First public launch", "to be continued", "next"),
    ]
    rh, tx = 78, 170
    h = rh * len(rows) + 1
    step = 1.1
    cycle = step * len(rows)
    parts = []
    for i, (year, title, sub, kind) in enumerate(rows):
        y0, base = i * rh, i * rh + 53
        parts.append(f'<rect y="{y0}" width="{W}" height="1" fill="{t.ink}" opacity=".16"/>')
        parts.append(f'<rect class="read" x="{tx - 26}" y="{y0 + 20}" width="4" height="{rh - 39}" fill="{t.accent}" '
                     f'opacity="0" style="animation-delay:{i * step:.1f}s"/>')
        yr, _ = run(F["monob"], year, 2, base - 4, 20, 0.06, fill=t.accent if kind == "now" else t.ink)
        parts.append(yr if kind == "now" else f'<g opacity="{t.dim(.5)}">{yr}</g>')
        ttl, tw = run(F["serif"], title, tx, base, 42, -0.02, fill=t.ink)
        parts.append(f'<g opacity="{t.dim(.45, floor=.55)}">{ttl}</g>' if kind == "next" else ttl)
        parts.append(f'<g opacity="{t.dim(.55)}">' + run(F["mono"], sub, W - 2, base - 4, 17, 0, fill=t.ink, anchor="end")[0] + "</g>")
        if kind == "now":
            cx, cy = tx + tw + 30, base - 14
            parts.append(f'<circle class="ring" cx="{cx:.0f}" cy="{cy}" r="7" fill="{t.accent}" opacity="0"/>'
                         f'<circle cx="{cx:.0f}" cy="{cy}" r="7" fill="{t.accent}"/>')
            parts.append(run(F["monob"], "NOW", cx + 20, base - 8, 14, 0.14, fill=t.accent)[0])
        if kind == "next":
            parts.append(f'<rect class="blink" x="{tx + tw + 10:.0f}" y="{base - 4}" width="24" height="5" fill="{t.accent}"/>')
    parts.append(f'<rect y="{h - 1}" width="{W}" height="1" fill="{t.ink}" opacity=".16"/>')
    style = (f".read{{animation:read {cycle:.1f}s linear infinite}}"
             "@keyframes read{0%{opacity:0}3%{opacity:1}14%{opacity:1}18%{opacity:0}100%{opacity:0}}"
             ".ring{transform-box:fill-box;transform-origin:center;animation:ring 1.8s ease-out infinite}"
             "@keyframes ring{from{opacity:.7;transform:scale(1)}to{opacity:0;transform:scale(3.2)}}"
             ".blink{animation:blink 1.1s step-end infinite}@keyframes blink{50%{opacity:0}}")
    return document(W, h, "The story so far, from joining GitHub in 2020 to building SaaS and making videos now",
                    style, "".join(parts))


# ------------------------------------------------------------------ (03) stack
STACK = [["TypeScript", "React", "Node.js", "Express", "Vite"],
         ["Tailwind CSS", "Supabase", "Postgres", "Stripe", "Docker"]]


def stack(t):
    size, tr, ch, padx, gap = 27, 0.06, 66, 28, 14
    h = len(STACK) * ch + (len(STACK) - 1) * gap + 2
    n = sum(len(r) for r in STACK)
    step = 0.8
    parts, i = [], 0
    for r, row in enumerate(STACK):
        x, y = 1, 1 + r * (ch + gap)
        for label in row:
            label = label.upper()
            tw = F["monob"].width(label, size, tr)
            cw = tw + 2 * padx
            delay = f'style="animation-delay:{i * step:.1f}s"'
            parts.append(f'<rect class="hopbg" x="{x:.1f}" y="{y}" width="{cw:.1f}" height="{ch}" rx="{ch / 2}" '
                         f'fill="{t.accent}" opacity="0" {delay}/>'
                         f'<rect x="{x:.1f}" y="{y}" width="{cw:.1f}" height="{ch}" rx="{ch / 2}" fill="none" '
                         f'stroke="{t.ink}" stroke-opacity=".3" stroke-width="1.5"/>')
            parts.append(run(F["monob"], label, x + padx, y + ch / 2 + size * 0.33, size, tr, fill=t.ink,
                             cls="hoptx", extra=delay)[0])
            x += cw + gap
            i += 1
    style = (f".hopbg{{animation:hopbg {n * step:.1f}s linear infinite}}"
             "@keyframes hopbg{0%{opacity:0}2%{opacity:1}9%{opacity:1}12%{opacity:0}100%{opacity:0}}"
             f".hoptx{{animation:hoptx {n * step:.1f}s linear infinite}}"
             f"@keyframes hoptx{{0%{{fill:{t.ink}}}2%{{fill:{t.on_accent}}}9%{{fill:{t.on_accent}}}"
             f"12%{{fill:{t.ink}}}100%{{fill:{t.ink}}}}}")
    names = ", ".join(label for row in STACK for label in row)
    return document(W, h, f"Stack: {names}", style, "".join(parts))


# ------------------------------------------------------------------ (05) link pills
LINKS = ["YouTube", "Instagram", "TikTok", "LinkedIn", "X"]


def link(t, label, k):
    h, size, tr, padx = 60, 20, 0.1, 28
    txt, tw = run(F["monob"], label.upper(), padx, 37, size, tr, fill=t.ink)
    ax = padx + tw + 14
    w = ax + 16 + padx
    style = (f".nud{{animation:nud .8s ease-in-out {k * 0.18:.2f}s infinite alternate}}"
             "@keyframes nud{to{transform:translate(3px,-3px)}}")
    body = (f'<rect x="1" y="1" width="{w - 2:.1f}" height="{h - 2}" rx="{h / 2 - 1}" fill="none" stroke="{t.ink}" '
            f'stroke-opacity=".32" stroke-width="1.5"/>{txt}'
            f'<g class="nud"><path d="M{ax:.1f} 37L{ax + 14:.1f} 23M{ax + 4:.1f} 23H{ax + 14:.1f}V33" fill="none" '
            f'stroke="{t.accent}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></g>')
    return document(w, h, f"{label} (opens in a new page)", style, body)


# ------------------------------------------------------------------ footer
def footer(t):
    h, size, tr = 132, 84, -0.01
    s = size / F["serif"].upem
    base = 96
    space, sep = size * 0.26, 46
    wa = F["serif"].width("THE STORY", size, tr)
    wb = F["serif"].width("CONTINUES", size, tr)
    pw = wa + space + wb + sep + 18 + sep
    outline = f'fill="none" stroke="{t.ink}" stroke-opacity=".6" stroke-width="{1.6 / s:.1f}"'
    parts = []
    for k in range(math.ceil(W / pw) + 1):
        x = k * pw
        parts.append(run(F["serif"], "THE STORY", x, base, size, tr, extra=outline)[0])
        parts.append(run(F["serif"], "CONTINUES", x + wa + space, base, size, tr, fill=t.accent)[0])
        parts.append(f'<circle cx="{x + wa + space + wb + sep + 9:.1f}" cy="{base - 27}" r="9" fill="{t.accent}"/>')
    style = (f".mq{{animation:mq 26s linear infinite}}@keyframes mq{{to{{transform:translateX({-pw:.2f}px)}}}}")
    body = (f'<rect width="{W}" height="1" fill="{t.ink}" opacity=".16"/>'
            f'<rect y="{h - 1}" width="{W}" height="1" fill="{t.ink}" opacity=".16"/>'
            f'<g class="mq">{"".join(parts)}</g>')
    return document(W, h, "The story continues", style, body)


# ------------------------------------------------------------------ all images
HEADINGS = [
    ("01", "What I build", "SAAS + CONTENT"),
    ("02", "The story so far", "2020 — NOW"),
    ("03", "Stack", "WHAT I BUILD WITH"),
    ("04", "Latest videos", "UPDATED DAILY"),
    ("05", "Find me", "SAY HI"),
]


def images(t):
    yield "hero", hero(t)
    for index, title, tag in HEADINGS:
        yield f"h-{index}", heading(t, index, title, tag)
    yield "build", build_cards(t)
    yield "story", story(t)
    yield "stack", stack(t)
    for k, label in enumerate(LINKS):
        yield f"link-{label.lower()}", link(t, label, k)
    yield "footer", footer(t)


def main():
    os.makedirs(OUT, exist_ok=True)
    total = 0
    for theme in (DARK, LIGHT):
        for name, svg in images(theme):
            path = os.path.join(OUT, f"{name}-{theme.name}.svg")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(svg)
            total += len(svg.encode("utf-8"))
    print(f"wrote {2 * len(list(images(DARK)))} files, {total / 1024:.0f} KB in total")


if __name__ == "__main__":
    main()
