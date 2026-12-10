#!/usr/bin/env python3
"""Profile asset builder. Python standard library only, no third-party services.

Draws every graphic on the profile as SVG, in a dark and a light variant:

    assets/dark/*.svg   assets/light/*.svg

  static : hero, link pills, "now" strip, stack, section headers, project cards, footer
  live   : activity (contribution heatmap + stats) and languages  (needs GH_TOKEN)

Usage:
    GH_TOKEN=<token> python3 scripts/build.py

If the GitHub API call fails, the live SVGs are left untouched and the script exits 0,
so a bad day at the API never breaks the profile.
"""
import datetime as dt
import html
import json
import os
import sys
import urllib.request
from pathlib import Path

USER = os.environ.get("PROFILE_USER", "yash113gadia")
ROOT = Path(__file__).resolve().parent.parent
W = 728  # GitHub's profile column is at most ~728px wide

SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"

# Markup languages say nothing about skill; keep them out of the language bar.
EXCLUDE_LANGS = {"HTML", "CSS"}

THEMES = {
    "dark": dict(
        bg="#0b0f17", surface="#111826", surface2="#182236", border="#1f2b3f",
        text="#e6edf3", muted="#8b98a9", faint="#4b5a70",
        accent="#58a6ff", warm="#f5a524", good="#3fb950",
        heat=["#151e2d", "#17406f", "#1f6fb8", "#3d97f0", "#9ad0ff"],
    ),
    "light": dict(
        bg="#ffffff", surface="#f6f8fa", surface2="#e9edf1", border="#d0d7de",
        text="#1f2328", muted="#59636e", faint="#9aa4b0",
        accent="#0969da", warm="#bc4c00", good="#1a7f37",
        heat=["#e8ecf0", "#b6d6f9", "#6aa9ee", "#2f7fd8", "#0a4ea6"],
    ),
}


def esc(s):
    return html.escape(str(s), quote=True)


def doc(w, h, body, title, css="", defs=""):
    base = (
        "text{font-family:%s}.m{font-family:%s}"
        "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"
    ) % (SANS, MONO)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
        'role="img" aria-label="%s"><title>%s</title><defs>%s</defs><style>%s%s</style>%s</svg>\n'
        % (w, h, w, h, esc(title), esc(title), defs, base, css, body)
    )


def wrap(s, n):
    out, cur = [], ""
    for word in s.split():
        if cur and len(cur) + 1 + len(word) > n:
            out.append(cur)
            cur = word
        else:
            cur = (cur + " " + word).strip()
    if cur:
        out.append(cur)
    return out


def panel(w, h, t, r=14):
    return '<rect x=".5" y=".5" width="%s" height="%s" rx="%d" fill="%s" stroke="%s"/>' % (
        w - 1, h - 1, r, t["surface"], t["border"])


# --------------------------------------------------------------------------- hero
def hero(t):
    H, ry = 252, 206
    xs = [40, 256, 472, 688]
    labels = ["IDEA", "BUILD", "SHIP", "DELIVER"]
    T = 9.0
    arrive = [0.0, 2.5, 5.0, 7.5]
    hold_end = 8.6
    pts = [(0.0, 0), (0.7, 0), (2.5, 216), (3.2, 216), (5.0, 432), (5.7, 432), (7.5, 648), (hold_end, 648)]
    pct = lambda s: round(s / T * 100, 2)

    ride = "".join("%s%%{transform:translateX(%dpx);opacity:1}" % (pct(s), x) for s, x in pts)
    ride = "@keyframes ride{%s100%%{transform:translateX(648px);opacity:0}}" % ride
    prog = "".join("%s%%{transform:scaleX(%.4f);opacity:1}" % (pct(s), x / 648) for s, x in pts)
    prog = "@keyframes prog{%s100%%{transform:scaleX(1);opacity:0}}" % prog

    css = ride + prog
    css += ".parcel{animation:ride 9s ease-in-out infinite}"
    css += ".prog{transform-box:fill-box;transform-origin:0 50%;animation:prog 9s ease-in-out infinite}"
    css += ".flow{animation:flow 1.4s linear infinite}@keyframes flow{to{stroke-dashoffset:-9}}"
    css += ".draw{transform-box:fill-box;transform-origin:0 50%;animation:draw .9s .25s ease-out both}"
    css += "@keyframes draw{from{transform:scaleX(0)}to{transform:scaleX(1)}}"
    css += "@keyframes blink{0%%,49%%{fill:%s}50%%,100%%{fill:transparent}}.cur{animation:blink 1.1s steps(1) infinite}" % t["accent"]
    for i, a in enumerate(arrive):
        p = pct(a)
        if a == 0:
            lit = "0%{opacity:1}95.6%{opacity:1}100%{opacity:0}"
            lab = "0%%{fill:%s}95.6%%{fill:%s}100%%{fill:%s}" % (t["text"], t["text"], t["muted"])
        else:
            lit = "0%%{opacity:0}%s%%{opacity:0}%s%%{opacity:1}95.6%%{opacity:1}100%%{opacity:0}" % (round(p - 0.1, 2), p)
            end = t["warm"] if i == 3 else t["text"]
            lab = "0%%{fill:%s}%s%%{fill:%s}%s%%{fill:%s}95.6%%{fill:%s}100%%{fill:%s}" % (
                t["muted"], round(p - 0.1, 2), t["muted"], p, end, end, t["muted"])
        css += "@keyframes lit%d{%s}.lit%d{animation:lit%d 9s ease-in-out infinite}" % (i, lit, i, i)
        css += "@keyframes lab%d{%s}.lab%d{animation:lab%d 9s ease-in-out infinite}" % (i, lab, i, i)

    defs = (
        '<pattern id="dots" width="18" height="18" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="%s" opacity=".45"/></pattern>'
        '<radialGradient id="glow" cx="86%%" cy="0%%" r="70%%"><stop offset="0" stop-color="%s" stop-opacity=".22"/><stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>'
        '<clipPath id="clip"><rect x=".5" y=".5" width="%d" height="%d" rx="16"/></clipPath>'
    ) % (t["faint"], t["accent"], t["accent"], W - 1, H - 1)

    b = '<g clip-path="url(#clip)"><rect width="%d" height="%d" fill="%s"/>' % (W, H, t["surface"])
    b += '<rect width="%d" height="%d" fill="url(#dots)"/><rect width="%d" height="%d" fill="url(#glow)"/></g>' % (W, H, W, H)
    b += '<rect x=".5" y=".5" width="%d" height="%d" rx="16" fill="none" stroke="%s"/>' % (W - 1, H - 1, t["border"])

    b += '<text class="m" x="40" y="46" font-size="11" letter-spacing="1.6" fill="%s">NIET  /  B.TECH + M.TECH CS  /  2024-29  /  GREATER NOIDA</text>' % t["muted"]
    b += '<text x="38" y="100" font-size="46" font-weight="800" letter-spacing="-1.2" fill="%s">Yash Gadia</text>' % t["text"]
    b += '<rect class="draw" x="40" y="113" width="56" height="4" rx="2" fill="%s"/>' % t["accent"]
    b += '<text x="40" y="146" font-size="19" font-weight="600" fill="%s">Full-stack developer</text>' % t["text"]
    b += ('<text x="40" y="172" font-size="16" fill="%s">Building the future of logistics <tspan fill="%s" font-weight="600">@ SpeedoExpress</tspan>'
          '<tspan class="cur" dx="4" fill="%s">▍</tspan></text>') % (t["muted"], t["accent"], t["accent"])

    # route
    b += '<line class="flow" x1="40" y1="%d" x2="688" y2="%d" stroke="%s" stroke-width="2" stroke-dasharray="2 7" stroke-linecap="round"/>' % (ry, ry, t["faint"])
    b += '<rect class="prog" x="40" y="%s" width="648" height="3" rx="1.5" fill="%s"/>' % (ry - 1.5, t["accent"])
    for i, (x, lab) in enumerate(zip(xs, labels)):
        b += '<circle cx="%d" cy="%d" r="7" fill="%s" stroke="%s" stroke-width="2"/>' % (x, ry, t["surface"], t["faint"])
        b += '<circle class="lit%d" cx="%d" cy="%d" r="7" fill="%s"/>' % (i, x, ry, t["warm"] if i == 3 else t["accent"])
        anchor = "start" if i == 0 else ("end" if i == 3 else "middle")
        lx = x - 6 if i == 0 else (x + 6 if i == 3 else x)
        b += '<text class="m lab%d" x="%d" y="%d" text-anchor="%s" font-size="10.5" letter-spacing="1.8" fill="%s">%s</text>' % (i, lx, ry + 28, anchor, t["muted"], lab)
    b += ('<g transform="translate(40,%d)"><g class="parcel"><circle r="15" fill="%s" opacity=".16"/>'
          '<rect x="-8" y="-8" width="16" height="16" rx="4" fill="%s"/>'
          '<path d="M-8 -1H8" stroke="%s" stroke-width="1.6" opacity=".45"/></g></g>') % (ry, t["warm"], t["warm"], t["bg"])
    return doc(W, H, b, "Yash Gadia, full-stack developer building the future of logistics at SpeedoExpress", css, defs)


# --------------------------------------------------------------------------- link pills
def pill(t, label):
    w, h = int((len(label) + 2) * 8.0 + 34), 34
    b = '<rect x=".5" y=".5" width="%d" height="%d" rx="17" fill="%s" stroke="%s"/>' % (w - 1, h - 1, t["surface"], t["border"])
    b += '<text class="m" x="%d" y="21.5" font-size="13" fill="%s">%s <tspan fill="%s">↗</tspan></text>' % (17, t["text"], esc(label), t["accent"])
    return doc(w, h, b, label)


# --------------------------------------------------------------------------- now strip
NOW = [
    ("BUILDING", "SpeedoExpress", "Web, mobile and ops tooling for a logistics platform."),
    ("SHIPPING", "codepilot", "Provider-agnostic AI coding agent for the terminal."),
    ("EXPLORING", "AI agents + web3", "Blockchain-verified media with attestr."),
]


def now(t):
    H, cw = 112, W / 3
    b = panel(W, H, t)
    for i, (lab, title, det) in enumerate(NOW):
        x = i * cw + 26
        if i:
            b += '<line x1="%s" y1="22" x2="%s" y2="%d" stroke="%s"/>' % (i * cw, i * cw, H - 22, t["border"])
        b += '<text class="m" x="%s" y="34" font-size="10.5" letter-spacing="1.8" fill="%s">%s</text>' % (x, t["accent"], lab)
        b += '<text x="%s" y="58" font-size="16" font-weight="700" fill="%s">%s</text>' % (x, t["text"], esc(title))
        for j, line in enumerate(wrap(det, 29)):
            b += '<text x="%s" y="%d" font-size="12.5" fill="%s">%s</text>' % (x, 78 + j * 16, t["muted"], esc(line))
    return doc(W, H, b, "What I am building, shipping and exploring")


# --------------------------------------------------------------------------- section header
def section(t, label):
    tw = len(label) * 8.8
    b = '<text class="m" x="2" y="18" font-size="11" letter-spacing="2.2" fill="%s">%s</text>' % (t["muted"], esc(label))
    b += '<line x1="%s" y1="14" x2="%d" y2="14" stroke="%s"/>' % (tw + 18, W, t["border"])
    return doc(W, 30, b, label)


# --------------------------------------------------------------------------- stack
STACK = [
    ("LANGUAGES", [("TypeScript", "#3178c6"), ("JavaScript", "#f1e05a"), ("Python", "#3776ab")]),
    ("FRONTEND", [("React", "#61dafb"), ("Next.js", None), ("Three.js", None)]),
    ("MOBILE", [("React Native", "#61dafb"), ("Expo", None)]),
    ("BACKEND", [("Node.js", "#5fa04e"), ("FastAPI", "#05998b")]),
    ("DATA", [("PostgreSQL", "#4169e1"), ("MongoDB", "#47a248")]),
    ("INFRA", [("Docker", "#2496ed"), ("Vercel", None)]),
    ("WEB3", [("Solidity", None), ("Ethereum", "#8a92b2")]),
    ("AI + LLMS", [("Anthropic", "#d97757"), ("OpenAI", "#10a37f"), ("Gemini", "#4285f4")]),
]


def stack(t):
    colw, pad = 322, 26
    xs = [pad, pad + colw + 32]
    blocks = []
    for cat, items in STACK:
        rows, used = [[]], 0
        for name, color in items:
            cw = int(len(name) * 7.0 + 40)
            if used + cw > colw and rows[-1]:
                rows.append([])
                used = 0
            rows[-1].append((name, color or t["text"], cw))
            used += cw + 8
        blocks.append((cat, rows))
    y, body = 24, ""
    for i in range(0, len(blocks), 2):
        pair = blocks[i:i + 2]
        hmax = max(22 + len(rows) * 36 for _, rows in pair)
        for j, (cat, rows) in enumerate(pair):
            x = xs[j]
            body += '<text class="m" x="%d" y="%d" font-size="10.5" letter-spacing="1.8" fill="%s">%s</text>' % (x, y + 6, t["muted"], esc(cat))
            for ri, row in enumerate(rows):
                cx = x
                cy = y + 18 + ri * 36
                for name, color, cw in row:
                    body += '<rect x="%d" y="%d" width="%d" height="28" rx="8" fill="%s" stroke="%s"/>' % (cx, cy, cw, t["surface2"], t["border"])
                    body += '<circle cx="%d" cy="%d" r="4" fill="%s"/>' % (cx + 14, cy + 14, color)
                    body += '<text x="%d" y="%d" font-size="12.5" fill="%s">%s</text>' % (cx + 26, cy + 18.5, t["text"], esc(name))
                    cx += cw + 8
        y += hmax + 12
    H = y - 2
    return doc(W, H, panel(W, H, t) + body, "Tech stack")


# --------------------------------------------------------------------------- project cards
PROJECTS = [
    dict(slug="codepilot", name="codepilot", url="https://github.com/yash113gadia/codepilot", color="#3178c6",
         desc="AI coding agent for the terminal. Works with Anthropic, OpenAI, Google or local Ollama.",
         tags=["typescript", "cli", "ai"]),
    dict(slug="attestr", name="attestr", url="https://github.com/yash113gadia/attestr", color="#f1e05a",
         desc="Decentralized media authenticator: steganographic watermarks verified on Ethereum.",
         tags=["solidity", "web3", "react"]),
    dict(slug="fittrack", name="fittrack", url="https://github.com/yash113gadia/FitTrack", color="#3178c6",
         desc="AI nutrition tracker with barcode scanning, photo analysis and Gemini dietary advice.",
         tags=["react-native", "expo", "ai"]),
    dict(slug="syllabusai", name="syllabusai", url="https://github.com/yash113gadia/SyllabusAI", color="#3178c6",
         desc="Paste a syllabus, get a personalised AI study plan with daily schedules.",
         tags=["typescript", "ai", "edtech"]),
    dict(slug="attendease", name="attendease", url="https://github.com/yash113gadia/AttendEase-Web", color="#3178c6",
         desc="Real-time attendance for colleges. Teachers mark live, students see updates instantly.",
         tags=["react", "node", "postgres"]),
    dict(slug="portfolio", name="portfolio", url="https://yashgadia.vercel.app", color="#3178c6", live=True,
         desc="3D personal site with a custom cursor and scroll-driven animation. React + Three.js.",
         tags=["three.js", "react", "animation"]),
]


def card(t, p):
    w, h = 354, 134
    defs = '<linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s" stop-opacity="0"/></linearGradient>' % (t["accent"], t["accent"])
    b = panel(w, h, t, 12)
    b += '<rect x="14" y=".5" width="150" height="2" rx="1" fill="url(#g)"/>'
    b += '<circle cx="28" cy="32" r="5" fill="%s"/>' % p["color"]
    b += '<text x="42" y="37" font-size="16" font-weight="700" fill="%s">%s</text>' % (t["text"], esc(p["name"]))
    if p.get("live"):
        b += '<circle cx="%d" cy="32" r="3.5" fill="%s"/><text class="m" x="%d" y="36" text-anchor="end" font-size="11" fill="%s">live</text>' % (w - 54, t["good"], w - 20, t["muted"])
    else:
        b += '<text x="%d" y="38" text-anchor="end" font-size="15" fill="%s">↗</text>' % (w - 20, t["muted"])
    lines = wrap(p["desc"], 47)
    assert len(lines) <= 2, (p["slug"], lines)
    for i, line in enumerate(lines):
        b += '<text x="22" y="%d" font-size="12.5" fill="%s">%s</text>' % (64 + i * 18, t["muted"], esc(line))
    x = 22
    for tag in p["tags"]:
        cw = int(len(tag) * 6.6 + 18)
        b += '<rect x="%d" y="98" width="%d" height="22" rx="6" fill="%s"/>' % (x, cw, t["surface2"])
        b += '<text class="m" x="%d" y="113" font-size="10.5" fill="%s">%s</text>' % (x + 9, t["muted"], esc(tag))
        x += cw + 8
    return doc(w, h, b, "%s: %s" % (p["name"], p["desc"]), defs=defs)


# --------------------------------------------------------------------------- footer
def footer(t):
    b = '<text class="m" x="%s" y="20" text-anchor="middle" font-size="10.5" letter-spacing="1" fill="%s">DRAWN FROM SCRATCH  /  SELF-HOSTED SVG  /  REFRESHED DAILY BY GITHUB ACTIONS</text>' % (W / 2, t["faint"])
    return doc(W, 32, b, "Built from scratch, refreshed daily by GitHub Actions")


# --------------------------------------------------------------------------- live data
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}

QUERY = """query($login:String!){user(login:$login){
  contributionsCollection{restrictedContributionsCount contributionCalendar{totalContributions weeks{contributionDays{date contributionCount contributionLevel weekday}}}}
  repositories(ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,first:100){totalCount nodes{stargazerCount languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
}}"""


def fetch(token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json", "User-Agent": "profile-build"},
    )
    with urllib.request.urlopen(req, timeout=40) as r:
        d = json.load(r)
    if d.get("errors") or not (d.get("data") or {}).get("user"):
        raise RuntimeError("GraphQL error: %s" % json.dumps(d.get("errors"))[:300])
    return d["data"]["user"]


def streaks(days):
    counts = [c for _, c in days]
    best = run = 0
    for c in counts:
        run = run + 1 if c > 0 else 0
        best = max(best, run)
    cur, i = 0, len(counts) - 1
    if i >= 0 and counts[i] == 0:  # today may still be empty
        i -= 1
    while i >= 0 and counts[i] > 0:
        cur += 1
        i -= 1
    return cur, best


def activity(t, u):
    cal = u["contributionsCollection"]["contributionCalendar"]
    restricted = u["contributionsCollection"]["restrictedContributionsCount"]
    weeks = cal["weeks"]
    days = [(d["date"], d["contributionCount"]) for wk in weeks for d in wk["contributionDays"]]
    cur, best = streaks(days)
    repos = u["repositories"]
    stars = sum(n["stargazerCount"] for n in repos["nodes"])
    tiles = [
        ("%s" % format(cal["totalContributions"], ","), "CONTRIBUTIONS, 1Y"),
        ("%dd" % cur, "CURRENT STREAK"),
        ("%dd" % best, "LONGEST STREAK"),
        ("%d" % repos["totalCount"], "PUBLIC REPOS"),
        ("%d" % stars, "STARS EARNED"),
    ]
    left, right, top = 52, 24, 146
    n = len(weeks)
    p = (W - left - right) / n
    c = p - 2.6
    H = 282
    b = panel(W, H, t)
    b += '<text x="24" y="32" font-size="15" font-weight="700" fill="%s">Contribution activity</text>' % t["text"]
    tw, gap = (W - 48 - 4 * 10) / 5, 10
    for i, (val, lab) in enumerate(tiles):
        x = 24 + i * (tw + gap)
        b += '<rect x="%s" y="48" width="%s" height="62" rx="10" fill="%s" stroke="%s"/>' % (x, tw, t["surface2"], t["border"])
        b += '<text x="%s" y="80" font-size="24" font-weight="800" fill="%s">%s</text>' % (x + 14, t["text"], esc(val))
        b += '<text class="m" x="%s" y="99" font-size="8.5" letter-spacing="1.1" fill="%s">%s</text>' % (x + 14, t["muted"], lab)
    # month labels
    last_x, prev_month = -99, None
    for wi, wk in enumerate(weeks):
        d0 = wk["contributionDays"][0]["date"]
        month = int(d0[5:7])
        if month != prev_month:
            x = left + wi * p
            if x - last_x >= 30:
                b += '<text class="m" x="%.1f" y="%d" font-size="9.5" fill="%s">%s</text>' % (
                    x, top - 8, t["muted"], dt.date(2000, month, 1).strftime("%b"))
                last_x = x
            prev_month = month
    for r, lab in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        b += '<text class="m" x="24" y="%.1f" font-size="9" fill="%s">%s</text>' % (top + r * p + c - 1, t["muted"], lab)
    css = "@keyframes pop{from{opacity:0;transform:scale(.4)}}.c{transform-box:fill-box;transform-origin:center;animation:pop .45s ease-out backwards}"
    css += "@keyframes now{50%{stroke-opacity:.2}}.today{animation:now 1.8s ease-in-out infinite}"
    for wi, wk in enumerate(weeks):
        for d in wk["contributionDays"]:
            lvl = LEVELS.get(d["contributionLevel"], 0)
            x, y = left + wi * p, top + d["weekday"] * p
            extra = ""
            if d["date"] == days[-1][0]:
                extra = ' stroke="%s" stroke-width="1.5" class="c today"' % t["warm"]
            else:
                extra = ' class="c"'
            b += '<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="2.4" fill="%s"%s style="animation-delay:%.2fs"/>' % (
                x, y, c, c, t["heat"][lvl], extra, wi * 0.018)
    ly = top + 7 * p + 16
    note = ("%s of these are private (counts only)" % format(restricted, ",")) if restricted else "public contributions"
    b += '<text class="m" x="24" y="%.1f" font-size="10" fill="%s">%s</text>' % (ly + 8, t["faint"], esc(note))
    lx = W - 24 - 5 * (c + 3) - 62
    b += '<text class="m" x="%.1f" y="%.1f" text-anchor="end" font-size="9.5" fill="%s">Less</text>' % (lx - 6, ly + 8, t["muted"])
    for i in range(5):
        b += '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="2.4" fill="%s"/>' % (lx + i * (c + 3), ly - 1, c, c, t["heat"][i])
    b += '<text class="m" x="%.1f" y="%.1f" font-size="9.5" fill="%s">More</text>' % (lx + 5 * (c + 3) + 4, ly + 8, t["muted"])
    return doc(W, H, b, "Contribution activity over the last 12 months", css)


def languages(t, u):
    tot, colors = {}, {}
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            name = e["node"]["name"]
            if name in EXCLUDE_LANGS:
                continue
            tot[name] = tot.get(name, 0) + e["size"]
            colors[name] = e["node"]["color"] or t["muted"]
    total = sum(tot.values()) or 1
    ranked = sorted(tot.items(), key=lambda kv: -kv[1])
    top, rest = ranked[:5], sum(v for _, v in ranked[5:])
    segs = [(k, v, colors[k]) for k, v in top]
    if rest / total >= 0.005:
        segs.append(("Other", rest, t["faint"]))
    H = 132
    b = panel(W, H, t)
    b += '<text x="24" y="32" font-size="15" font-weight="700" fill="%s">Most used languages</text>' % t["text"]
    b += '<text class="m" x="%d" y="32" text-anchor="end" font-size="10" fill="%s">public repos, markup excluded</text>' % (W - 24, t["faint"])
    bw, x = W - 48, 24.0
    defs = '<clipPath id="bar"><rect x="24" y="46" width="%d" height="10" rx="5"/></clipPath>' % bw
    b += '<g clip-path="url(#bar)">'
    for k, v, col in segs:
        sw = bw * v / total
        b += '<rect x="%.2f" y="46" width="%.2f" height="10" fill="%s"/>' % (x, max(sw - 2, 1), col)
        x += sw
    b += "</g>"
    for i, (k, v, col) in enumerate(segs):
        cx, cy = 24 + (i % 3) * 232, 84 + (i // 3) * 24
        b += '<circle cx="%d" cy="%d" r="4.5" fill="%s"/>' % (cx + 4, cy - 4, col)
        b += '<text x="%d" y="%d" font-size="12.5" fill="%s">%s</text>' % (cx + 16, cy, t["text"], esc(k))
        b += '<text class="m" x="%d" y="%d" font-size="11" fill="%s">%.1f%%</text>' % (cx + 16 + len(k) * 7.2 + 10, cy, t["muted"], 100 * v / total)
    return doc(W, H, b, "Most used languages across public repositories", defs=defs)


# --------------------------------------------------------------------------- main
def write(theme, name, svg):
    out = ROOT / "assets" / theme / (name + ".svg")
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.exists() or out.read_text(encoding="utf-8") != svg:
        out.write_text(svg, encoding="utf-8")


def main():
    for theme, t in THEMES.items():
        write(theme, "hero", hero(t))
        write(theme, "pill-portfolio", pill(t, "Portfolio"))
        write(theme, "pill-linkedin", pill(t, "LinkedIn"))
        write(theme, "pill-email", pill(t, "Email"))
        write(theme, "now", now(t))
        write(theme, "h-stack", section(t, "STACK"))
        write(theme, "stack", stack(t))
        write(theme, "h-work", section(t, "SELECTED WORK"))
        for p in PROJECTS:
            write(theme, "card-" + p["slug"], card(t, p))
        write(theme, "h-activity", section(t, "ACTIVITY"))
        write(theme, "footer", footer(t))
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        print("no GH_TOKEN: live SVGs skipped")
        return 0
    try:
        u = fetch(token)
    except Exception as e:  # keep the last good SVGs
        print("live data unavailable, keeping previous SVGs:", e)
        return 0
    for theme, t in THEMES.items():
        write(theme, "activity", activity(t, u))
        write(theme, "languages", languages(t, u))
    print("built static + live assets")
    return 0


if __name__ == "__main__":
    sys.exit(main())
