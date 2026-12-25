"""Draws every image used in README.md in pixel art: a rover on Mars.

Usage: python make_assets.py   (no extra packages needed)
Run it again to refresh the GitHub stats (public data only).
"""
import json
import random
import re
import urllib.request
from collections import Counter
from datetime import date
from pathlib import Path

USER = "khanhnlm"
LANGS = {"C", "C++", "Python", "JavaScript", "Dart"}
SECTIONS = {"stats": "GITHUB STATS", "stack": "TECH STACK", "projects": "PROJECTS"}
OUT = Path(__file__).parent
THEMES = {
    "dark": dict(ink="#f0e6d8", soft="#8b949e", accent="#f0883e", dim="#2b3038", ground="#b5532c", top="#e07a43"),
    "light": dict(ink="#1f2328", soft="#59636e", accent="#c2571f", dim="#e3dcd6", ground="#b5532c", top="#e07a43"),
}

# 5x7 font, one number per row, 5 bits each
FONT = {k: [int(v[i:i + 2], 16) for i in range(0, 14, 2)] for k, v in dict(
    A="0E11111F111111", B="1E11111E11111E", C="0E11101010110E", D="1C12111111121C", E="1F10101E10101F", F="1F10101E101010",
    G="0E11101711110F", H="1111111F111111", I="0E04040404040E", J="0702020202120C", K="11121418141211", L="1010101010101F",
    M="111B1515111111", N="11111915131111", O="0E11111111110E", P="1E11111E101010", Q="0E11111115120D", R="1E11111E141211",
    S="0F10100E01011E", T="1F040404040404", U="1111111111110E", V="11111111110A04", W="1111111515150A", X="11110A040A1111",
    Y="1111110A040404", Z="1F01020408101F").items()}
FONT.update({k: [int(v[i:i + 2], 16) for i in range(0, 14, 2)] for k, v in {
    "0": "0E11131519110E", "1": "040C040404040E", "2": "0E11010204081F", "3": "1F02040201110E", "4": "02060A121F0202",
    "5": "1F101E0101110E", "6": "0608101E11110E", "7": "1F010204080808", "8": "0E11110E11110E", "9": "0E11110F01020C",
    "+": "0004041F040400", ".": "00000000000404", "/": "00010204081000", " ": "00000000000000"}.items()})


# ---------- pixel helpers ----------
def cells(points, size, x=0, y=0):
    """Path data for square cells; neighbours in a row are merged."""
    pts, d = sorted(set(points), key=lambda p: (p[1], p[0])), []
    i = 0
    while i < len(pts):
        cx, cy = pts[i]
        n = 1
        while i + n < len(pts) and pts[i + n] == (cx + n, cy):
            n += 1
        d.append(f"M{x + cx * size:g} {y + cy * size:g}h{n * size:g}v{size:g}h{-n * size:g}z")
        i += n
    return "".join(d)


def fill(points, size, color, x=0, y=0, extra=""):
    return f'<path fill="{color}"{extra} d="{cells(points, size, x, y)}"/>'


def text(s, x, y, size, color, anchor="start"):
    x -= {"start": 0, "end": (len(s) * 6 - 1) * size}[anchor]
    pts = [(i * 6 + c, r) for i, ch in enumerate(s) for r, row in enumerate(FONT[ch]) for c in range(5) if row >> (4 - c) & 1]
    return fill(pts, size, color, x, y)


def sprite(rows, colors, size, x, y):
    return "".join(fill([(c, r) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch == key], size, color, x, y)
                   for key, color in colors.items())


def svg(w, h, label, body, style=""):
    style = f"<style>{style}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>" if style else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" shape-rendering="crispEdges" '
            f'role="img" aria-label="{label}"><title>{label}</title>{style}{body}</svg>')


# ---------- the scene ----------
PX = 6
ROVER = [
    "...wwwwww.................",
    "...wkkwkw...............r.",
    "...wwwwww...............g.",
    "......gg................g.",
    "......gg..bbbbbbbbbbbb..g.",
    "......gg..bcbbcbbcbbcb..g.",
    "......gg......gg........g.",
    "...wwwwwwwwwwwwwwwwwwwwww.",
    "...woowwwwwwwwwwwwwwgwgww.",
    "...ssssssssssssssssssssss.",
    "....gggggggggggggggggggg..",
    "...gg......gg.......gg....",
]
WHEEL = [["..tttt..", ".tthhtt.", ".thtthtt", ".tthttht", ".tthhtt.", "..tttt.."],
         ["..tttt..", ".tthttt.", ".ttthhtt", ".thhtttt", ".ttthtt.", "..tttt.."]]
EARTH = ["...bbbb...", "..bggbbb..", ".bggggbbb.", "bbggggbbgb", "bbbggbbggg", "bbbbgbbggb", "bbbbggbbbb", ".bbbggbbb.", "..bbgbbb..", "...wwww..."]


def dunes(seed, low, high, run):
    """Heights for one 200-cell tile that joins with itself."""
    rnd, hs, h = random.Random(seed), [], low
    while len(hs) < 200:
        hs += [h] * rnd.randint(*run)
        h = max(low, min(high, h + rnd.choice((-1, 1))))
    hs = hs[:200]
    for i in range(12):  # come back down to the starting height
        hs[199 - i] = min(hs[199 - i], low + i // 3)
    return hs


def ground(hs, base, color, cls, extra=""):
    pts = [(x + t, base - y) for t in (0, 200) for x, h in enumerate(hs) for y in range(h)]
    return f'<g class="{cls}">{fill(pts, PX, color, -1200)}{extra}</g>'


STYLE = ("@keyframes roll{to{transform:translateX(1200px)}}@keyframes bl{50%{opacity:0}}@keyframes bob{50%{transform:translateY(-6px)}}"
         "@keyframes sig{0%,20%{opacity:0}21%,70%{opacity:1}71%,100%{opacity:0}}"
         "@keyframes shoot{0%,90%{transform:translate(0,0);opacity:0}91%{opacity:1}97%,100%{transform:translate(-360px,120px);opacity:0}}"
         ".near{animation:roll 48s steps(200) infinite}.far{animation:roll 160s steps(200) infinite}"
         ".tw{animation:bl 2.8s steps(1) infinite}.t2{animation-delay:-1s}.t3{animation-delay:-1.9s}"
         ".led{animation:bl 1s steps(1) infinite}.bob{animation:bob 1.6s steps(1) infinite}"
         ".w1{animation:bl .8s steps(1) infinite}.w2{animation:bl .8s steps(1) -.4s infinite}"
         ".s{animation:sig 2.4s steps(1) infinite}.s2{animation-delay:.3s}.s3{animation-delay:.6s}.shoot{animation:shoot 11s linear infinite}")


def terrain(base, c):
    near, rnd = dunes(7, 2, 5, (7, 20)), random.Random(3)
    lit = [(x + t, base - h + 1) for t in (0, 200) for x, h in enumerate(near)]
    rocks = [(x + t, base - rnd.randint(0, 1)) for x in rnd.sample(range(200), 26) for t in (0, 200)]
    extra = fill(lit, PX, c["top"], -1200) + fill(rocks, PX, "#8a3b20", -1200)
    return ground(near, base, c["ground"], "near", extra)


def banner(c, _):
    c = THEMES["dark"]  # a night scene in both themes
    rnd = random.Random(21)
    s = [f'<rect width="1200" height="360" fill="#0d1117"/>']
    for cls, n, color in (("", 34, "#5b6470"), ("tw", 13, "#dfe5ec"), ("tw t2", 13, "#dfe5ec"), ("tw t3", 12, "#ffd9b0")):
        pts = [(rnd.randrange(300), rnd.randrange(68)) for _ in range(n * 2)]
        pts = [(a, b) for a, b in pts if not (12 < a < 166 and 9 < b < 70)][:n]  # keep the text clear
        s.append(fill(pts, 4, color, extra=f' class="{cls}"'))
    s.append('<g class="shoot">' + fill([(0, 0), (1, 0)], 4, "#ffffff", 980, 20) + fill([(2, -1), (3, -1), (4, -2), (5, -2)], 4, "#8b949e", 980, 20) + "</g>")
    s.append(sprite(EARTH, {"b": "#3b82d6", "g": "#4fae5c", "w": "#e8eef5"}, PX, 1080, 36))
    s.append(ground(dunes(11, 8, 17, (3, 9)), 59, "#4a241d", "far") + terrain(59, c))
    s.append(text("NGUYEN LUU", 62, 48, 4, c["soft"]) + text("MINH KHANH", 60, 92, 10, c["ink"]))
    s.append(f'<path fill="#e5533d" d="M60 176h90v6h-90z"/><path fill="#ffc83d" d="M150 176h42v6h-42z"/>')
    s.append(text("EMBEDDED ENGINEER", 60, 198, 5, c["accent"]) + text("ESP32 / STM32 / RTOS", 60, 250, 3, c["soft"]))
    q, x, y = 8, 846, 316  # rover pixel size and position
    s.append('<g class="bob">' + sprite(ROVER, {"w": "#e8eef5", "s": "#aab4c0", "g": "#7d8794", "k": "#12161c", "b": "#2f6fc4",
                                                "c": "#8fc1ff", "o": "#ffc83d", "r": "#e5533d"}, q, x, y - 14 * q)
             + fill([(24, 1)], q, "#ffd23d", x, y - 14 * q, ' class="led"') + "</g>")
    for wx in (1, 9, 17):
        for f in (0, 1):
            s.append(f'<g class="w{f + 1}">' + sprite(WHEEL[f], {"t": "#4a525e", "h": "#c9d1d9"}, q, x + wx * q, y - 2 * q) + "</g>")
    arcs = ([(1, -2), (2, -1)], [(1, -4), (2, -4), (3, -3), (4, -2), (4, -1)], [(1, -6), (2, -6), (3, -6), (4, -5), (5, -4), (6, -3), (6, -2), (6, -1)])
    for i, pts in enumerate(arcs, 1):
        s.append(fill(pts, 6, "#ffc83d", x + 25 * q, y - 13 * q, f' class="s s{i}"'))
    return svg(1200, 360, "Nguyen Luu Minh Khanh, Embedded Engineer", "".join(s), STYLE)


def heading(title):
    def draw(c, _):
        x0 = (len(title) * 24 + 60) // 6
        rnd = random.Random(title)
        line = [(x, 5) for x in range(x0, 200)]
        rocks = [(x + dx, 4) for x in rnd.sample(range(x0 + 2, 194), 5) for dx in range(rnd.randint(1, 3))]
        return svg(1200, 52, title.title(), fill([(0, 0), (1, 0), (0, 1), (1, 1)], 7, c["accent"], 2, 19) + text(title, 32, 12, 4, c["ink"])
                   + fill(line, PX, c["ground"]) + fill(rocks, PX, c["top"]))
    return draw


def footer(c, _):
    return svg(1200, 42, "Mars ground", terrain(6, c), STYLE)


def activity(c, data):
    weeks, x0, base, size = data["weeks"], 70, 236, 16
    peak = max(max(v for _, v in weeks), 1)
    step, unit = 1130 / len(weeks), max(1, -(-peak // 10))
    s = [text("CONTRIBUTIONS PER WEEK", 0, 6, 4, c["ink"]), text("LAST 12 MONTHS", 1200, 10, 3, c["soft"], "end")]
    for i, (day, n) in enumerate(weeks):
        x = round(x0 + i * step)
        s.append(f'<path fill="{c["dim"]}" d="M{x} {base}h{size}v4h-{size}z"/>')
        for k in range(-(-n // unit)):
            s.append(f'<path fill="{c["top"] if k == -(-n // unit) - 1 else c["ground"]}" d="M{x} {base - 18 * (k + 1)}h{size}v{size}h-{size}z"/>')
        if day.day <= 7 and i < len(weeks) - 1:
            s.append(text(day.strftime("%b").upper(), x, base + 16, 3, c["soft"]))
    s += [text(str(peak), 50, base - 18 * -(-peak // unit), 3, c["soft"], "end"), text("0", 50, base - 16, 3, c["soft"], "end")]
    for x, label, value in ((0, "TOTAL", data["total"]), (310, "ACTIVE DAYS", data["active"]), (620, "BEST WEEK", peak),
                            (930, "LONGEST STREAK", f'{data["streak"]} DAYS')):
        s.append(text(label, x, 304, 3, c["soft"]) + text(str(value), x, 336, 5, c["ink"]))
    return svg(1200, 376, f'{data["total"]} contributions in the last 12 months', "".join(s))


def blocks(title, note, key, unit, size):
    def draw(c, data):
        rows = data[key]
        s = [text(title, 0, 6, 4, c["ink"]), text(note, 0, 46, 3, c["soft"])]
        for i, (name, n) in enumerate(rows):
            y, full = 88 + i * 38, -(-n // unit)
            s.append(text(name.upper(), 0, y, 3, c["ink"]))
            s += [f'<path fill="{c["top"] if k == full - 1 else c["ground"]}" d="M{200 + k * (size + 2)} {y}h{size}v21h-{size}z"/>' for k in range(full)]
            s.append(text(str(n), 540, y, 3, c["ink"], "end"))
        return svg(580, 270, f"{title.title()}: " + ", ".join(f"{a} {b}" for a, b in rows), "".join(s))
    return draw


# ---------- public GitHub data ----------
def get(url):
    return urllib.request.urlopen(url, timeout=30).read().decode()


def calendar(query=""):
    html = get(f"https://github.com/users/{USER}/contributions{query}")
    days = {i: date.fromisoformat(d) for d, i in re.findall(r'data-date="([\d-]+)" id="([^"]+)"', html)}
    tips = re.findall(r'<tool-tip[^>]* for="([^"]+)"[^>]*>(No|[\d,]+) contribution', html)
    counts = {days[i]: 0 if n == "No" else int(n.replace(",", "")) for i, n in tips if i in days}
    return dict(sorted(counts.items()))


def collect():
    days = calendar()
    weeks = {}
    for d, n in days.items():
        start = date.fromordinal(d.toordinal() - d.toordinal() % 7)  # weeks start on Sunday
        weeks[start] = weeks.get(start, 0) + n
    streak = run = 0
    for n in days.values():
        run = run + 1 if n else 0
        streak = max(streak, run)
    years = []
    for y in range(2023, date.today().year + 1):
        cal = calendar(f"?from={y}-01-01&to={y}-12-31")
        years.append((str(y), sum(n for d, n in cal.items() if d.year == y)))
    langs, size = Counter(), Counter()
    for repo in json.loads(get(f"https://api.github.com/users/{USER}/repos?per_page=100")):
        if repo["fork"] or repo["name"] == USER:
            continue
        for name, n in json.loads(get(repo["languages_url"])).items():
            if name in LANGS:
                langs[name] += 1
                size[name] += n
    rows = sorted(langs.items(), key=lambda kv: (-kv[1], -size[kv[0]]))
    return dict(weeks=sorted(weeks.items()), total=sum(days.values()), active=sum(1 for n in days.values() if n),
                streak=streak, years=years, langs=rows)


data = collect()
print({k: v for k, v in data.items() if k != "weeks"}, len(data["weeks"]), "weeks")
images = {"banner": banner, "footer": footer, "activity": activity,
          "languages": blocks("LANGUAGES", "PUBLIC REPOS USING EACH ONE", "langs", 1, 70),
          "years": blocks("JOURNEY", "CONTRIBUTIONS PER YEAR", "years", max(1, -(-max(n for _, n in data["years"]) // 24)), 10)}
images.update({f"h-{k}": heading(v) for k, v in SECTIONS.items()})
for name, draw in images.items():
    for theme, colors in THEMES.items():
        (OUT / f"{name}-{theme}.svg").write_text(draw(colors, data), encoding="utf-8")
