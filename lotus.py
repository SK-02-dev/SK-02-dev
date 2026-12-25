"""Draws lotus.svg: an animated lotus made of code characters.

Every GitHub contribution in the last year adds one firefly around the flower.

Try it with any number:  python lotus.py 50
On GitHub, .github/workflows/lotus.yml runs it daily with the real number.
No libraries needed. Change the settings below and run it again.
"""
import json
import math
import os
import random
import sys
import urllib.request
from html import escape

# ---------- settings ----------
NAME = "Shakthi"
SUBTITLE = "Computer Science @ UCL"
LINES = [  # keep the right-hand side under about 24 characters
    ("Languages: ", "Python, C, C#"),
    ("Interests: ", "AI, algorithms, cybersecurity"),
]
BACKGROUND = "#08060d"
BASE, MIDDLE, TIP = (134, 52, 204), (255, 70, 158), (255, 205, 230)  # petal colours, bottom to top
SECONDS = 9          # time for the lotus to close and open again
CLOSED = 0.50        # how far it closes: 0 = tight bud, 1 = never closes
WIDTH, HEIGHT = 1200, 540
CENTRE, WATER = 838, 396
MAX_FIREFLIES = 60  # stops the picture getting too busy

# Each petal: angle from vertical, length, half-width, curve, x offset, brightness.
# Listed back to front, because later petals are drawn on top of earlier ones.
PETALS = [
    (-45, 276, 46, -.06, -14, .66), (45, 276, 46, .06, 14, .66), (0, 304, 52, 0, 0, .74),
    (-70, 272, 43, .13, -30, .82), (70, 272, 43, -.13, 30, .82),
    (-23, 268, 54, -.02, -12, .92), (23, 268, 54, .02, 12, .92),
    (-91, 226, 33, .26, -40, .95), (91, 226, 33, -.26, 40, .95),
    (-48, 216, 51, .10, -24, 1.05), (48, 216, 51, -.10, 24, 1.05), (0, 204, 60, 0, 0, 1.15),
]
CHAR_W, CHAR_H = 6, 9
DENSITY = [".`:", ":;-~", "=+<>i", "*vczr/", "xo?{}t", "kahXY&", "#%8B@W"]  # faint to bold
BANDS = 9            # colour bands from the base of a petal to its tip

rng = random.Random(7)


def half_width(p):
    """Petal outline: how wide it is (0 to 1) at p, from base (0) to tip (1)."""
    if p <= 0 or p >= 1:
        return 0
    if p < .5:
        return math.sin(math.pi * p) ** .7
    return math.cos(math.pi * (p - .5)) ** .82


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def colour(p, light):
    c = mix(BASE, MIDDLE, p / .6) if p < .6 else mix(MIDDLE, TIP, (p - .6) / .4)
    return "#%02x%02x%02x" % tuple(min(255, round(v * light)) for v in c)


def outline(length, width, curve):
    """A solid shape behind each petal, so it hides the petals further back."""
    steps = [i / 24 for i in range(25)]
    right = [(curve * length * p * p + half_width(p) * width, -p * length) for p in steps]
    left = [(curve * length * p * p - half_width(p) * width, -p * length) for p in reversed(steps)]
    return "M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in right + left) + "Z"


def petal(index, angle, length, width, curve, offset, light):
    groups = {}
    for row in range(1, int(length / CHAR_H) + 1):
        y = -row * CHAR_H
        p = -y / length
        reach = half_width(p) * width
        middle = curve * length * p * p
        for col in range(-12, 13):
            x = col * CHAR_W
            side = (x - middle) / reach if reach else 9
            if abs(side) >= 1:
                continue
            rim = max(0, (abs(side) - .6) / .4) ** 1.4
            vein = .16 * (1 - p) if abs(x - middle) < 3 else 0
            glow = light * (.16 + .46 * p ** 1.3 + .10 * (1 - side) / 2 * p + .42 * rim * (.25 + .75 * p) + vein)
            level = min(len(DENSITY) - 1, int(glow * 7.2))
            band = min(BANDS - 1, int(p * BANDS))
            groups.setdefault((band, level), []).append((x, y, rng.choice(DENSITY[level])))
    letters = ""
    for (band, level), chars in sorted(groups.items()):
        xs = " ".join(str(c[0]) for c in chars)
        ys = " ".join(str(c[1]) for c in chars)
        shade = colour((band + .5) / BANDS, .60 + .11 * level)
        letters += (f'<text class="s{band}" fill="{shade}" x="{xs}" y="{ys}">'
                    f'{escape("".join(c[2] for c in chars))}</text>')
    shape = outline(length, width, curve)
    return (f'<g transform="translate({offset} 0)"><g class="p{index}">'
            f'<path d="{shape}" fill="{BACKGROUND}" stroke="{BACKGROUND}" stroke-width="7"/>{letters}</g></g>')


def contributions():
    """Ask GitHub how many contributions the account made in the last year."""
    query = "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions}}}}"
    body = json.dumps({"query": query, "variables": {"u": os.environ["GH_USER"]}}).encode()
    request = urllib.request.Request("https://api.github.com/graphql", body, {
        "Authorization": "bearer " + os.environ["GH_TOKEN"], "User-Agent": "lotus"})
    with urllib.request.urlopen(request, timeout=30) as reply:
        user = json.load(reply)["data"]["user"]
    return user["contributionsCollection"]["contributionCalendar"]["totalContributions"]


def fireflies(count):
    """Same seed every time, so new contributions add fireflies without moving the old ones."""
    spots, placed, out = random.Random(21), [], ""
    while len(placed) < min(count, MAX_FIREFLIES):
        angle, away = spots.uniform(-.05, math.pi + .05), spots.uniform(.98, 1.32)
        x, y = CENTRE + math.cos(angle) * 292 * away, WATER - 20 - math.sin(angle) * 300 * away
        gap = 62 if len(placed) < 25 else 24
        tries = 0
        while tries < 40 and (y < 18 or x > WIDTH - 14 or any(math.dist((x, y), q) < gap for q in placed)):
            angle, away, tries = spots.uniform(-.05, math.pi + .05), spots.uniform(.98, 1.32), tries + 1
            x, y = CENTRE + math.cos(angle) * 292 * away, WATER - 20 - math.sin(angle) * 300 * away
        x, y = min(x, WIDTH - 14), max(y, 18)
        placed.append((x, y))
        tint = spots.choice(["pink", "pink", "blue"])
        size, time, wait = spots.uniform(.7, 1.25), spots.uniform(5, 9), spots.uniform(0, 9)
        out += (f'<g transform="translate({x:.0f} {y:.0f}) scale({size:.2f})"><g class="fly" style="animation-duration:{time:.1f}s;'
                f'animation-delay:-{wait:.1f}s"><circle r="13" fill="url(#{tint})"/><circle r="1.9" fill="#fff"/></g></g>')
    return out


def styles():
    css = ("text{font:700 10px ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;text-anchor:middle}"
           "[class^=s]:not(.star){stroke:#ffc4e2;stroke-width:.7;stroke-opacity:0}"
           ".info text{text-anchor:start}.info{filter:url(#glow)}")
    for i, (angle, *_) in enumerate(PETALS):
        css += (f"@keyframes p{i}{{0%,14%,100%{{transform:rotate({angle}deg)}}"
                f"57%{{transform:rotate({angle * CLOSED:.1f}deg) scale(.88,.97)}}}}"
                f".p{i}{{transform:rotate({angle}deg);animation:p{i} {SECONDS}s cubic-bezier(.45,0,.55,1) infinite}}")
    # A pulse of light climbs each petal, one colour band after another.
    css += "@keyframes light{0%,18%,100%{stroke-opacity:0}8%{stroke-opacity:.6}}"
    for band in range(BANDS):
        css += f".s{band}{{animation:light 4.5s linear {band * .13:.2f}s infinite}}"
    css += (".float{animation:float 6s ease-in-out infinite}@keyframes float{50%{transform:translateY(5px)}}"
            ".mirror{animation:mirror 5s ease-in-out infinite}@keyframes mirror{0%,100%{transform:skewX(-2deg)}50%{transform:skewX(2deg)}}"
            ".ripple{animation:ripple 3s linear infinite}@keyframes ripple{to{transform:translateY(18px)}}"
            ".halo{animation:halo 9s ease-in-out infinite}@keyframes halo{57%{opacity:.55}}"
            ".fly{animation:fly 7s ease-in-out infinite}@keyframes fly{0%,100%{transform:translate(0,0);opacity:.95}"
            "30%{transform:translate(9px,-12px);opacity:.35}65%{transform:translate(-8px,-7px);opacity:1}}"
            ".star{animation:star 4s ease-in-out infinite}@keyframes star{50%{opacity:.1}}"
            ".wave{animation:wave 7s ease-in-out infinite alternate}@keyframes wave{to{transform:translateX(26px)}}"
            ".cursor{animation:cursor 1.1s steps(1) infinite}@keyframes cursor{50%{opacity:0}}"
            "@media(prefers-reduced-motion:reduce){*{animation:none!important}}")
    return css


def info():
    y = 172
    out = f'<text x="64" y="{y}" fill="#ff78b8" style="font-size:46px">{escape(NAME)}</text>'
    out += f'<text x="64" y="{y + 36}" fill="#f0e6f6" style="font-size:20px;font-weight:500">{escape(SUBTITLE)}</text>'
    out += f'<path d="M64 {y + 58}h300" stroke="#5c3c78" stroke-width="2"/>'
    y += 94
    for label, value in LINES:
        out += (f'<text x="64" y="{y}" fill="#be82ff" style="font-size:17px">{escape(label)}:</text>'
                f'<text x="184" y="{y}" fill="#e2daec" style="font-size:17px;font-weight:500">{escape(value)}</text>')
        y += 32
    out += f'<text x="64" y="{y + 10}" fill="#6cd6ee" style="font-size:19px">&gt;</text>'
    return out + f'<rect class="cursor" x="84" y="{y - 6}" width="10" height="19" fill="#ff78b8"/>'


def build(count):
    petals = "".join(petal(i, *p) for i, p in enumerate(PETALS))
    stars = ""
    for _ in range(34):
        x, y = rng.randint(20, WIDTH - 20), rng.randint(16, 330)
        if (x < 500 and y > 110) or abs(x - CENTRE) < 300 - y * .1 and y > 70:
            continue  # keep the words and the flower clear
        stars += (f'<text class="star" style="animation-delay:-{rng.uniform(0, 4):.1f}s" x="{x}" y="{y}" '
                  f'fill="#beaae1" fill-opacity=".6">{rng.choice("..+")}</text>')
    waves = ""
    for row, reach, strength in ((9, 330, .6), (45, 290, .4), (88, 230, .25)):
        for x in range(-reach, reach, 7):
            if math.sin(x / 21 + row) + .5 * math.sin(x / 8.3) > .35:
                waves += (f'<text x="{CENTRE + x}" y="{WATER + row}" fill="#6eceeb" '
                          f'fill-opacity="{strength * (1 - (x / reach) ** 2):.2f}">~</text>')
    gaps = "".join(f'<path d="M500 {y}H{WIDTH}"/>' for y in range(WATER - 18, HEIGHT + 18, 18))
    label = f"{NAME}, {SUBTITLE}. " + ". ".join(f"{a}: {b}" for a, b in LINES)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="An animated pink lotus made of code characters above still water. {escape(label)}.">
<style>{styles()}</style>
<defs>
<filter id="glow" x="-10%" y="-20%" width="120%" height="140%"><feGaussianBlur stdDeviation="5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<radialGradient id="halo"><stop offset="0" stop-color="#ff3d9a" stop-opacity=".42"/><stop offset=".55" stop-color="#a02fc0" stop-opacity=".12"/><stop offset="1" stop-color="#a02fc0" stop-opacity="0"/></radialGradient>
<radialGradient id="pink"><stop offset="0" stop-color="#ff8cc8" stop-opacity=".85"/><stop offset="1" stop-color="#ff3d9a" stop-opacity="0"/></radialGradient>
<radialGradient id="blue"><stop offset="0" stop-color="#8fe6ff" stop-opacity=".75"/><stop offset="1" stop-color="#3dbdff" stop-opacity="0"/></radialGradient>
<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".42"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<mask id="water"><rect x="480" y="{WATER}" width="720" height="{HEIGHT - WATER}" fill="url(#fade)"/></mask>
<clipPath id="air"><rect width="{WIDTH}" height="{WATER}"/></clipPath>
<g id="lotus">{petals}</g>
</defs>
<rect width="{WIDTH}" height="{HEIGHT}" fill="{BACKGROUND}"/>
{stars}
<ellipse class="halo" cx="{CENTRE}" cy="265" rx="350" ry="245" fill="url(#halo)"/>
<g mask="url(#water)"><g transform="translate({CENTRE} {WATER + 2}) scale(1 -.62)"><g class="mirror"><use href="#lotus"/></g></g>
<g class="ripple" stroke="{BACKGROUND}" stroke-width="5">{gaps}</g></g>
<g class="wave">{waves}</g>
<g clip-path="url(#air)"><g transform="translate({CENTRE} {WATER - 8})"><g class="float"><use href="#lotus"/></g></g></g>
{fireflies(count)}
<g class="info">{info()}</g>
</svg>
'''


if __name__ == "__main__":
    if len(sys.argv) > 1:
        total = int(sys.argv[1])
    elif "GH_TOKEN" in os.environ:
        total = contributions()
    else:
        total = 17
    with open("lotus.svg", "w", encoding="utf-8") as f:
        f.write(build(total))
    print(f"Saved lotus.svg with {min(total, MAX_FIREFLIES)} fireflies")
