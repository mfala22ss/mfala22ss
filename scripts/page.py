"""The one rectangular page that every picture in the README is a slice of.

The background (a painted night sky and a gold frame) is laid out once in page coordinates. Each slice draws the part
that falls inside it, so slices stacked edge to edge read as a single panel. Standard library only,
because the daily workflow builds the last slice with it.
"""
import base64
import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W, BG, GOLD, PALE = 1200, "#060809", "#d6b25e", "#f3dc94"
INK, DIM = "#e6edf3", "#aab3bd"
SANS = "ui-sans-serif, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, 'Fira Code', SFMono-Regular, Menlo, Consolas, monospace"
MARGIN, RADIUS = 40, 24
CARD_SCALE = (W - 2 * MARGIN) / W

# slice name -> height, in reading order
SLICES = {"hero": 630, "network": 760, "chat": 690, "workflow": 680, "model": 690, "interests": 765,
          "brain": 650, "synapse": 710, "timeseries": 560, "zeta": 800, "physics": 560, "atom": 580, "strings": 610,
          "relativity": 580, "tools": 260, "telemetry": 920}
HEADINGS = {"chat": "PROMPTING AND AGENTS", "model": "MODEL CARD", "interests": "INTERESTS",
            "brain": "BRAIN AND MODELLING", "zeta": "MATHEMATICS AND PHYSICS", "tools": "WEIGHTS AND BIASES", "telemetry": "TELEMETRY"}
PAGE_H = sum(SLICES.values())
LIFT = {"#0d1117": BG, "#7d8590": "#aab3bd", "#21262d": "#3b444f"}      # card colours adjusted to sit on the sky: panel, small text, rules
HALO = f"text{{paint-order:stroke;stroke:{BG};stroke-opacity:.75;stroke-width:3px;stroke-linejoin:round}}"      # keeps stars off the letters
TWINKLES = 6               # per slice, over the painted sky


def top(name):
    names = list(SLICES)
    return sum(SLICES[n] for n in names[:names.index(name)])


def sky(name):
    """The slice's piece of the one painted sky (render_sky.py), as an image element."""
    data = base64.b64encode((ROOT / "data" / "sky" / f"{name}.webp").read_bytes()).decode()
    return f'<image width="{W}" height="{SLICES[name]}" preserveAspectRatio="none" href="data:image/webp;base64,{data}"/>'


def twinkles(name):
    """A few live stars among the painted ones."""
    rnd = random.Random(name)
    return "".join(f'<circle cx="{rnd.uniform(20, W - 20):.0f}" cy="{rnd.uniform(20, SLICES[name] - 20):.0f}" r="{rnd.uniform(0.9, 1.6):.1f}" '
                   f'fill="{rnd.choice(["#fff", "#dfe8ff", "#ffeccf"])}" opacity=".3" class="pg-tw" style="animation-delay:-{i * 1.3:.1f}s"/>' for i in range(TWINKLES))


def frame(name):
    """The page's rounded outline and matching clip, as seen from one slice."""
    y = -top(name)
    return (f'<clipPath id="pg-clip"><rect y="{y}" width="{W}" height="{PAGE_H}" rx="{RADIUS}"/></clipPath>',
            f'<rect x="1" y="{y + 1}" width="{W - 2}" height="{PAGE_H - 2}" rx="{RADIUS - 1}" fill="none" stroke="{GOLD}" stroke-opacity=".3" stroke-width="2"/>')


def lettering(text, x, y, size, colour):
    """Text set in the hero's outlined serif."""
    font = json.loads((ROOT / "data" / "hero_glyphs.json").read_text())
    scale, parts = size / font["upm"], []
    for ch in text:
        glyph = font["glyphs"][ch]
        parts.append(f'<path style="fill:{colour};stroke:none" transform="translate({x:.1f} {y}) scale({scale:.5f} {-scale:.5f})" d="{glyph["d"]}"/>')
        x += glyph["w"] * scale + size * 0.03
    return "".join(parts)      # styled inline: some cards restyle every path


def nest(svg, x, y, width):
    """A finished card placed on the page: its own panel is removed and its panel colour becomes the page's."""
    vx, vy, vw, vh = map(float, re.search(r'viewBox="([^"]+)"', svg)[1].split())
    inner = svg[svg.index(">", svg.index("<svg")) + 1:svg.rindex("</svg>")]
    inner = re.sub(r'<rect width="1200" height="\d+" rx="16" fill="#0d1117"/>', "", inner, count=1)
    for old, new in LIFT.items():
        inner = inner.replace(old, new)
    return (f'<svg x="{x:g}" y="{y:g}" width="{width:g}" height="{width * vh / vw:.2f}" viewBox="{vx:g} {vy:g} {vw:g} {vh:g}" '
            f'overflow="visible">{inner}</svg>')


def page_slice(name, body, label, css=""):
    """One slice as a whole SVG. preserveAspectRatio none lets it fill the pixel-snapped box, so no hairline shows."""
    h, (clip, outline) = SLICES[name], frame(name)
    title = lettering(HEADINGS[name], MARGIN + 24, 82, 34, GOLD) if name in HEADINGS else ""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" preserveAspectRatio="none" role="img" aria-label="{label}">
<style>@keyframes pg-tw{{50%{{opacity:1}}}}.pg-tw{{animation:pg-tw 6.5s ease-in-out infinite}}{css}
@media (prefers-reduced-motion: reduce){{.pg-tw{{animation:none}}}}</style>
<defs>{clip}</defs><g clip-path="url(#pg-clip)"><rect width="{W}" height="{h}" fill="{BG}"/>{sky(name)}{twinkles(name)}</g>
{title}{body}{outline}</svg>
'''
