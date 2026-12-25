"""Draws every image used in README.md in pixel art: a rover on Mars.

Usage: python make_assets.py   (needs `gh` logged in, no extra packages)
Run it again to refresh the GitHub stats. Private repos are counted, but only totals are drawn.
"""
import json
import math
import random
import subprocess
from collections import Counter
from datetime import date
from pathlib import Path

USER = "khanhnlm"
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


# ---------- stat cards: square cells, labels in the viewer's own font ----------
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
CARD = {"dark": dict(bg="#161b22", edge="#30363d", empty="#21262d", ink="#e6edf3", soft="#8b949e",
                     heat=["#7a3018", "#96401f", "#b5532c", "#d0662f", "#e87f35", "#f59b3d", "#ffb944", "#ffd23d"],
                     lang={"C": "#8b949e", "C++": "#f34b7d", "Dart": "#00b4ab", "JavaScript": "#f1e05a", "Python": "#4b8bd0"}),
        "light": dict(bg="#ffffff", edge="#d1d9e0", empty="#eceff2", ink="#1f2328", soft="#59636e",
                      heat=["#f5b98f", "#efa06c", "#e8874c", "#dd6f33", "#cb5c25", "#b54b1c", "#973b15", "#772c0f"],
                      lang={"C": "#6e7781", "C++": "#d6336c", "Dart": "#00918a", "JavaScript": "#c9a400", "Python": "#3572a5"})}


def lbl(x, y, s, size, color, weight=400, anchor="start"):
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{s}</text>'


def sq(x, y, size, color):
    return f'<path fill="{color}" d="M{x:g} {y:g}h{size}v{size}h-{size}z"/>'


def card(w, h, title, sub, body, c):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{title}: {sub}">'
            f'<title>{title}: {sub}</title><g font-family="{SANS}"><rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="6" fill="{c["bg"]}" stroke="{c["edge"]}"/>'
            + sq(16, 18, 6, c["heat"][4]) + lbl(28, 25, title, 14, c["ink"], 600) + lbl(16, 45, sub, 11, c["soft"]) + body + "</g></svg>")


def stat_row(y, w, items, c):
    s = [f'<path d="M16 {y}H{w-16}" stroke="{c["edge"]}"/>']
    for i, (name, value) in enumerate(items):
        x = 16 + i * (w - 32) / len(items)
        s.append(lbl(x, y + 17, name, 10.5, c["soft"]) + lbl(x, y + 37, value, 15, c["ink"], 700))
    return "".join(s)


def activity(theme, d):
    c, rows, size, x0, y0 = CARD[theme], 8, 11, 46, 60
    weeks, peak = d["weeks"], max(max(n for _, n in d["weeks"]), 1)
    step, s = (864 - x0) / len(weeks), []
    for i, (day, n) in enumerate(weeks):
        x = round(x0 + i * step, 1)
        level = max(1, round(math.sqrt(n / peak) * rows)) if n else 0  # square root keeps quiet weeks visible
        s += [sq(x, y0 + (rows - 1 - r) * 15, size, c["heat"][r] if r < level else c["empty"]) for r in range(rows)]
        if day.day <= 7 and i < len(weeks) - 1:
            s.append(lbl(x, y0 + rows * 15 + 12, day.strftime("%b"), 10, c["soft"]))
    s += [lbl(38, y0 + 9, peak, 10, c["soft"], anchor="end"), lbl(38, y0 + 114, 0, 10, c["soft"], anchor="end")]
    s.append(stat_row(208, 880, [("Total", d["total"]), ("Commits", d["commits"]), ("Pull requests", d["prs"]), ("New repos", d["new_repos"]),
                                 ("Longest streak", f'{d["streak"]} days'), ("Best day", d["best"])], c))
    return card(880, 260, "Contributions", f'{d["total"]} in the last 12 months · one column per week', "".join(s), c)


def languages(theme, d):
    c, rows, total = CARD[theme], d["langs"], sum(n for _, n in d["langs"])
    ring = [(math.atan2(x, -y) % math.tau, x, y) for x in range(-9, 10) for y in range(-9, 10) if 5.6 <= math.hypot(x, y) <= 9.2]
    ring.sort()
    s, start = [], 0
    for i, (name, n) in enumerate(rows):
        end = round(len(ring) * sum(m for _, m in rows[:i + 1]) / total)
        color, y = c["lang"].get(name, c["soft"]), 92 + i * 27
        s += [sq(100 + x * 8 - 3, 142 + y_ * 8 - 3, 6.5, color) for _, x, y_ in ring[start:end]]
        start = end
        s += [sq(206, y - 9, 9, color), lbl(224, y, name, 12, c["ink"]), lbl(352, y, n, 11, c["soft"], anchor="end"),
              lbl(418, y, f"{round(100 * n / total)}%", 12, c["ink"], 700, "end")]
    s += [lbl(100, 145, total, 20, c["ink"], 700, "middle"), lbl(100, 160, "repos", 10, c["soft"], anchor="middle")]
    return card(434, 240, "Languages", "Main language of each repo", "".join(s), c)


def journey(theme, d):
    c, cols, peak, s = CARD[theme], 34, max(max(n for _, n in d["years"]), 1), []
    for i, (year, n) in enumerate(d["years"][-5:]):
        y, level = 82 + i * 24, max(1, round(n / peak * cols)) if n else 0
        s.append(lbl(16, y, year, 11, c["soft"]))
        s += [sq(56 + k * 9, y - 7, 7, c["heat"][k * 8 // cols] if k < level else c["empty"]) for k in range(cols)]
        s.append(lbl(418, y, n, 12, c["ink"], 700, "end"))
    s.append(stat_row(188, 434, [("Repos", d["repos"]), ("Public", d["public"]), ("Active days", d["active"])], c))
    return card(434, 240, "Journey", f'Contributions per year since {d["years"][0][0]}', "".join(s), c)


# ---------- GitHub data ----------
def gql(query):
    run = subprocess.run(["gh", "api", "graphql", "-f", f"query={query}"], check=True, capture_output=True)
    return json.loads(run.stdout)["data"]["viewer"]


def collect():
    me = gql("""{viewer{createdAt repositories(first:100,ownerAffiliations:OWNER,isFork:false){nodes{name isPrivate primaryLanguage{name}}}
      contributionsCollection{totalCommitContributions totalPullRequestContributions totalRepositoryContributions
      contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}""")
    cc, repos = me["contributionsCollection"], me["repositories"]["nodes"]
    weeks = [w["contributionDays"] for w in cc["contributionCalendar"]["weeks"]]
    days = [d["contributionCount"] for w in weeks for d in w]
    streak = run = 0
    for n in days:
        run = run + 1 if n else 0
        streak = max(streak, run)
    span = range(int(me["createdAt"][:4]), date.today().year + 1)
    per_year = gql("{viewer{" + "".join(f'y{y}:contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{y}-12-31T23:59:59Z")'
                                        "{contributionCalendar{totalContributions}}" for y in span) + "}}")
    # The profile repo is left out of the languages: it only holds this script.
    langs = Counter(r["primaryLanguage"]["name"] for r in repos if r["primaryLanguage"] and r["name"] != USER)
    return dict(weeks=[(date.fromisoformat(w[0]["date"]), sum(d["contributionCount"] for d in w)) for w in weeks],
                total=cc["contributionCalendar"]["totalContributions"], commits=cc["totalCommitContributions"],
                prs=cc["totalPullRequestContributions"], new_repos=cc["totalRepositoryContributions"],
                streak=streak, best=max(days), active=sum(1 for n in days if n), repos=len(repos),
                public=sum(1 for r in repos if not r["isPrivate"]), langs=sorted(langs.items(), key=lambda kv: (-kv[1], kv[0])),
                years=[(str(y), per_year[f"y{y}"]["contributionCalendar"]["totalContributions"]) for y in span])


data = collect()
print({k: v for k, v in data.items() if k != "weeks"}, len(data["weeks"]), "weeks")
images = {"banner": banner, "footer": footer}
images.update({f"h-{k}": heading(v) for k, v in SECTIONS.items()})
cards = {"activity": activity, "languages": languages, "years": journey}
for theme, colors in THEMES.items():
    for name, draw in images.items():
        (OUT / f"{name}-{theme}.svg").write_text(draw(colors, data), encoding="utf-8")
    for name, draw in cards.items():
        (OUT / f"{name}-{theme}.svg").write_text(draw(theme, data), encoding="utf-8")
