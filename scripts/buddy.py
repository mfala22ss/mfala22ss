"""The little pixel buddy, now drawn only on the training-curve card (activity.svg).

One <symbol> per SVG (an image cannot share defs with another image), drawn on a 14 x 9 grid
from the reference sprite: a wide body, two side nubs, two eyes, four legs.
"""
PX = 4                      # one sprite pixel, in SVG units
BODY, EYE = "#d97757", "#0d1117"
# Rows of the sprite: B body, E eye, N side nub, L leg, . empty.
ROWS = [
    "..BBBBBBBBBB..",
    "..BBEBBBBEBB..",
    "NNBBEBBBBEBBNN",
    "..BBBBBBBBBB..",
    "..BBBBBBBBBB..",
    "..BBBBBBBBBB..",
    "...L.L..L.L...",
    "...L.L..L.L...",
]
WIDTH, HEIGHT = len(ROWS[0]) * PX, len(ROWS) * PX


def symbol():
    rects = []
    for y, row in enumerate(ROWS):
        for x, ch in enumerate(row):
            if ch in "BNL":
                rects.append(f'<rect x="{x * PX}" y="{y * PX}" width="{PX}" height="{PX}" fill="{BODY}"/>')
            elif ch == "E":
                rects.append(f'<rect x="{x * PX}" y="{y * PX}" width="{PX}" height="{PX}" fill="{EYE}"/>')
    return (f'<symbol id="buddy" viewBox="0 0 {WIDTH} {HEIGHT}" overflow="visible">'
            f'<g class="blink-eyes">{"".join(rects)}</g></symbol>')


CSS = """
.hop{animation:hop .6s cubic-bezier(.3,0,.5,1) infinite alternate;transform-box:fill-box;transform-origin:50% 100%}
@keyframes hop{0%{transform:translateY(0) scaleY(.88) scaleX(1.08)}25%{transform:translateY(-6px) scaleY(1.05)}100%{transform:translateY(-22px) scaleY(1)}}
.walk{animation:walk var(--dur,14s) linear infinite}
@keyframes walk{0%{transform:translateX(0)}48%{transform:translateX(var(--dist))}50%{transform:translateX(var(--dist)) scaleX(-1)}98%{transform:translateX(0) scaleX(-1)}100%{transform:translateX(0)}}
@media (prefers-reduced-motion: reduce){.hop,.walk{animation:none!important}}
"""


def walker(x, y, dist, dur=14, delay=0.0):
    """A buddy that hops from x to x+dist and back along the baseline y (feet on y)."""
    return (f'<g transform="translate({x} {y - HEIGHT})"><g class="walk" style="--dist:{dist}px;--dur:{dur}s;'
            f'animation-delay:{delay}s;transform-box:fill-box;transform-origin:50% 50%">'
            f'<use href="#buddy" class="hop" width="{WIDTH}" height="{HEIGHT}"/></g></g>')


def hopper(x, y, delay=0.0):
    """A buddy hopping on the spot with its feet on y."""
    return (f'<g transform="translate({x} {y - HEIGHT})">'
            f'<use href="#buddy" class="hop" style="animation-delay:{delay}s" width="{WIDTH}" height="{HEIGHT}"/></g>')
