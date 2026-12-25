"""Writes assets/telemetry.svg, the last slice of the page: public totals, languages by size, and daily
contributions over the last 31 days as a smooth line, read through GitHub's GraphQL API.

Needs GITHUB_TOKEN in the environment. Standard library only, so the workflow installs nothing.
"""
import collections
import datetime as dt
import html
import json
import os
import urllib.request
from pathlib import Path

import buddy
import loop
import page

RIDE_S = 16.0          # one ride of the critter along the curve; the line redraws on the same beat

LOGIN = "mfala22ss"
OUT = Path(__file__).resolve().parent.parent / "assets"
BG, INK, DIM, GRID = "#0d1117", "#e6edf3", "#7d8590", "#21262d"
LINE_TOP, LINE_MID, LINE_LOW = "#fde725", "#35b779", "#31688e"
SANS = "ui-sans-serif, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
DAYS = 31
W, H = 1200, 380
X0, X1, Y0, Y1 = 80, 1150, 310, 80   # plot box: left, right, bottom, top

# only public repositories are asked for, so a token with wider access cannot leak private ones
QUERY = """query($login:String!){user(login:$login){
 all:repositories(ownerAffiliations:OWNER,privacy:PUBLIC){totalCount}
 own:repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){nodes{stargazerCount
  languages(first:20){edges{size node{name}}}}}
 contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
TOP_LANGUAGES = 6
PALETTE = ["#fde725", "#35b779", "#7fa8e8", "#e8845c", "#d6b25e", "#26828e", "#6e7681"]


def fetch():
    body = json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", body, {
        "Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-activity"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise RuntimeError(f"GitHub GraphQL error: {data['errors']}")
    return data["data"]["user"]


def streaks(counts):
    """Current and longest run of days with a contribution. A quiet today does not break the current run yet."""
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    past = counts[:-1] if counts and not counts[-1] else counts
    current = 0
    for c in reversed(past):
        if not c:
            break
        current += 1
    return current, longest


def shares(user):
    """(language, share of bytes) over the account's own public repositories, largest first, the rest as Other."""
    sizes = collections.Counter()
    for repo in user["own"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            sizes[edge["node"]["name"]] += edge["size"]
    total = sum(sizes.values())
    if not total:
        return []
    head = sizes.most_common(TOP_LANGUAGES)
    rest = total - sum(v for _, v in head)
    return [(k, v / total) for k, v in head] + ([("Other", rest / total)] if rest else [])


def tiles(user, counts):
    """Totals that are not zero. GitHub reports no contributions at all while an account keeps its activity private."""
    current, longest = streaks(counts)
    found = [(user["contributionsCollection"]["contributionCalendar"]["totalContributions"], "contributions, last year"),
             (current, "day streak"), (longest, "longest streak, last year"), (user["all"]["totalCount"], "public repositories"),
             (len({e["node"]["name"] for r in user["own"]["nodes"] for e in r["languages"]["edges"]}), "languages"),
             (sum(r["stargazerCount"] for r in user["own"]["nodes"]), "stars")]
    return [(n, label) for n, label in found if n][:5]


def percent(share):
    return "under 0.1%" if share < 0.001 else f"{share * 100:.1f}%"


def telemetry(user):
    days = [d for w in user["contributionsCollection"]["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    left, width = 64, 1072
    parts = []
    shown = tiles(user, [d["contributionCount"] for d in days])
    for i, (n, label) in enumerate(shown):
        x = left + i * width / 5
        parts.append(f'<text x="{x:.0f}" y="176" class="n">{n:,}</text><text x="{x:.0f}" y="206" class="l">{label}</text>')
    parts.append(f'<text x="{left}" y="268" class="l">Token distribution: languages by bytes of code</text>'
                 f'<clipPath id="bar"><rect x="{left}" y="286" width="{width}" height="16" rx="8"/></clipPath>')
    x, bar = left, []
    mix = shares(user)
    for i, (name, share) in enumerate(mix):
        bar.append(f'<rect x="{x:.1f}" y="286" width="{share * width:.1f}" height="16" fill="{PALETTE[i]}"/>')
        x += share * width
        cx, cy = left + (i % 4) * width / 4, 340 + (i // 4) * 34
        parts.append(f'<circle cx="{cx + 6:.0f}" cy="{cy - 6}" r="6" fill="{PALETTE[i]}"/><text x="{cx + 22:.0f}" y="{cy}" class="g">{html.escape(name)} <tspan class="l">{percent(share)}</tspan></text>')
    parts.append(f'<g clip-path="url(#bar)">{"".join(bar)}</g>')
    parts.append(page.nest(svg(days[-DAYS:]), page.MARGIN, 420, page.W - 2 * page.MARGIN))
    parts.append(f'<text x="{page.W / 2:.0f}" y="{page.SLICES["telemetry"] - 48}" text-anchor="middle" class="end">loss: decreasing     curiosity: not converging</text>')
    css = page.HALO + (f".n{{font:700 46px {SANS};fill:{INK};letter-spacing:-1px}}.l{{font:400 17px {SANS};fill:{page.DIM}}}"
           f".g{{font:500 18px {SANS};fill:{INK}}}.end{{font:400 18px {page.MONO};fill:{page.GOLD};white-space:pre}}")
    said = "; ".join([f"{n:,} {label}" for n, label in shown] + [f"{html.escape(k)} {percent(v)}" for k, v in mix])
    return page.page_slice("telemetry", "".join(parts), f"Telemetry. {said}.", css)


def smooth(pts):
    """Catmull-Rom through the points, written as cubic Beziers."""
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for i in range(len(pts) - 1):
        p0, p1, p2 = pts[max(i - 1, 0)], pts[i], pts[i + 1]
        p3 = pts[min(i + 2, len(pts) - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        c1, c2 = (c1[0], min(c1[1], Y0)), (c2[0], min(c2[1], Y0))   # never dip below zero
        d += f" C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}"
    return d


def nice_ceiling(v):
    for step in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000):
        if v <= step * 4:
            return step * 4, step
    return v, v / 4


def svg(days):
    counts = [d["contributionCount"] for d in days]
    top, step = nice_ceiling(max(counts) or 1)
    sx = (X1 - X0) / (len(days) - 1)
    pts = [(X0 + i * sx, Y0 - (Y0 - Y1) * c / top) for i, c in enumerate(counts)]
    line = smooth(pts)
    area = f"{line} L{X1} {Y0} L{X0} {Y0} Z"
    grid, ticks = [], []
    for k in range(5):
        y = Y0 - (Y0 - Y1) * k / 4
        grid.append(f'<line x1="{X0}" y1="{y:.1f}" x2="{X1}" y2="{y:.1f}" stroke="{GRID}"/>')
        ticks.append(f'<text x="{X0 - 14}" y="{y + 5:.1f}" text-anchor="end" class="t">{int(step * k)}</text>')
    for i, d in enumerate(days):
        if i % 5 == 0 or i == len(days) - 1:
            day = dt.date.fromisoformat(d["date"])
            ticks.append(f'<text x="{X0 + i * sx:.1f}" y="{Y0 + 26}" text-anchor="middle" class="t">{day.day} {day:%b}</text>')
    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{BG}" stroke="{LINE_TOP}" stroke-width="2"/>' for x, y in pts)
    total = sum(counts)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t">
<title id="t">Contributions per day over the last {DAYS} days, {total} in total.</title>
<style>.h{{font:600 20px {SANS};fill:{INK}}}.t{{font:400 13px {SANS};fill:{DIM}}}
.ln{{stroke-dasharray:3000;animation:draw {RIDE_S}s ease-out infinite}}
{loop.keyframes("draw", 0.3, 2.4, RIDE_S, RIDE_S - 0.9, hidden="stroke-dashoffset:3000", shown="stroke-dashoffset:0", fade=0.6)}
@media (prefers-reduced-motion: reduce){{.ln{{animation:none;stroke-dashoffset:0}}.ride{{display:none}}}}
.rest{{display:none}}@media (prefers-reduced-motion: reduce){{.rest{{display:inline}}}}{buddy.CSS}</style>
<defs>{buddy.symbol()}
<linearGradient id="stroke" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="{LINE_LOW}"/><stop offset=".5" stop-color="{LINE_MID}"/><stop offset="1" stop-color="{LINE_TOP}"/></linearGradient>
<linearGradient id="fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{LINE_MID}" stop-opacity=".35"/><stop offset="1" stop-color="{LINE_LOW}" stop-opacity="0"/></linearGradient>
</defs>
<rect width="{W}" height="{H}" rx="16" fill="{BG}"/>
<text x="{X0}" y="46" class="h">Training curve: contributions per day, last {DAYS} days</text>
<text x="{X1}" y="46" text-anchor="end" class="t">{total} in total, updated {dt.date.today():%d %b %Y}</text>
{"".join(grid)}
<path d="{area}" fill="url(#fill)"/>
<path class="ln" d="{line}" fill="none" stroke="url(#stroke)" stroke-width="3" stroke-linejoin="round"/>
{dots}
{"".join(ticks)}
<g class="ride"><animateMotion dur="{RIDE_S:g}s" repeatCount="indefinite" path="{line}"/>
<g transform="translate({-buddy.WIDTH / 2} {-buddy.HEIGHT - 2})"><use href="#buddy" class="hop" width="{buddy.WIDTH}" height="{buddy.HEIGHT}"/></g></g>
<g class="rest" transform="translate({X1 - buddy.WIDTH / 2} {pts[-1][1] - buddy.HEIGHT + 2:.1f})"><use href="#buddy" width="{buddy.WIDTH}" height="{buddy.HEIGHT}"/></g>
</svg>
'''


if __name__ == "__main__":
    (OUT / "telemetry.svg").write_text(telemetry(fetch()))
    print("wrote telemetry.svg")
