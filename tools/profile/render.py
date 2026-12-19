"""Renders the profile README's SVG slices into assets/. Copy lives in content.json.

Adapted from georgekobaidze/georgekobaidze (MIT, Copyright (c) 2026 Giorgi Kobaidze).

Every slice is part of one continuous console frame. Run fetch.py first to refresh
data/*.json; this script only reads those files and draws.

Every slice is W wide, a multiple of 40px tall (so the grid lines up across slices),
and draws the same side rails; only the first slice has the top edge and title bar,
only the last one closes the frame.
"""
import base64, datetime, hashlib, html, io, json, math, pathlib, re, textwrap

from fontTools import subset
from fontTools.ttLib import TTFont

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DATA = HERE / "data"
OUT = ROOT / "assets"
FONT_DIR = HERE / "fonts"
CYAN, MAGENTA, GREEN = "#00d9ff", "#ff2bd6", "#3fb950"
W, M = 880, 16            # slice width, transparent side margin (room for the glow)
FL, FR = M, W - M         # frame left / right
X = 52                    # text left edge
e = html.escape


def visible(markup):
    """The characters a piece of SVG markup actually displays (so the font subset never misses one)."""
    return html.unescape(re.sub(r"<[^>]+>", "", markup))


def faces(text, weights=(400, 700)):
    text += "0123456789"
    out = []
    for w in weights:
        f = TTFont(FONT_DIR / f"jetbrains-mono-latin-{w}-normal.woff2", recalcTimestamp=False)  # fixed timestamp keeps output byte-identical between runs
        o = subset.Options(); o.flavor = "woff2"; o.layout_features = []
        s = subset.Subsetter(o); s.populate(text=text); s.subset(f)
        b = io.BytesIO(); f.flavor = "woff2"; f.save(b)
        out.append(f"@font-face{{font-family:'JBM';font-weight:{w};src:url(data:font/woff2;base64,"
                   f"{base64.b64encode(b.getvalue()).decode()}) format('woff2')}}")
    return "".join(out)


BASE_CSS = f"""text{{font-family:'JBM',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:15px}}
.dim{{fill:#8b949e}}.cy{{fill:{CYAN}}}.fg{{fill:#c9d1d9}}.gr{{fill:{GREEN}}}.wh{{fill:#f0fbff}}
@keyframes fadein{{from{{opacity:0;transform:translateX(-6px)}}to{{opacity:1;transform:none}}}}
@keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}
.ln{{animation:fadein .35s ease-out both}}
.cursor{{animation:blink 1.05s step-end infinite}}
.dot{{animation:pulse 2s ease-in-out infinite}}"""

DEFS = f"""<pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke="{CYAN}" stroke-opacity=".06"/></pattern>
<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>
<filter id="g" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="4"/></filter>"""


def slice_svg(h, body, *, title, desc, text, top=False, bottom=False, css="", defs="", weights=(400, 700)):
    assert h % 40 == 0, h
    y0 = M if top else 0
    y1 = h - M if bottom else h
    rails = f"M{FL} {y0}V{y1}M{FR} {y0}V{y1}"
    if top:
        rails += f"M{FL} {y0}H{FR}"
    if bottom:
        rails += f"M{FL} {y1}H{FR}"
    gy0 = y0 if top else -40
    gy1 = y1 if bottom else h + 40
    glow = f"M{FL} {gy0}V{gy1}M{FR} {gy0}V{gy1}" + (f"M{FL} {y0}H{FR}" if top else "") + (f"M{FL} {y1}H{FR}" if bottom else "")
    corners = ""
    if top:
        corners += f'<path d="M{FL-7} {y0+18}V{y0-7}H{FL+18}"/><path d="M{FR-18} {y0-7}H{FR+7}V{y0+18}"/>'
    if bottom:
        corners += f'<path d="M{FL-7} {y1-18}V{y1+7}H{FL+18}"/><path d="M{FR-18} {y1+7}H{FR+7}V{y1-18}"/>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" role="img" aria-labelledby="t d">
<title id="t">{e(title)}</title>
<desc id="d">{e(desc)}</desc>
<style>
{faces(text + visible(body), weights)}
{BASE_CSS}
{css}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<defs>
{DEFS}
{defs}
</defs>
<path d="{glow}" fill="none" stroke="{CYAN}" stroke-width="3" opacity=".55" filter="url(#glow)"/>
<rect x="{FL}" y="{y0}" width="{FR-FL}" height="{y1-y0}" fill="#03040a"/>
<rect x="{FL}" y="{y0}" width="{FR-FL}" height="{y1-y0}" fill="url(#grid)"/>
{body}
<path d="{rails}" fill="none" stroke="{CYAN}" stroke-width="1.2"/>
<g fill="none" stroke="{CYAN}" stroke-width="2">{corners}</g>
</svg>
'''


def heading(y, name, counter):
    return f'''<text x="{X}" y="{y}" font-weight="700" fill="{CYAN}" filter="url(#g)" opacity=".8" style="font-size:20px">~/</text>
<text x="{X}" y="{y}" font-weight="700" style="font-size:20px"><tspan class="cy">~/</tspan><tspan class="wh">{e(name)}</tspan></text>
<text x="{FR-36}" y="{y}" text-anchor="end" letter-spacing="2" fill="#6e7681" style="font-size:12px">{e(counter)}</text>
<line x1="{X}" y1="{y+14}" x2="{FR-36}" y2="{y+14}" stroke="{CYAN}" stroke-opacity=".4"/>
<line x1="{X}" y1="{y+14}" x2="{X+120}" y2="{y+14}" stroke="{CYAN}" stroke-width="2"/>
<line x1="{X}" y1="{y+14}" x2="{X+120}" y2="{y+14}" stroke="{CYAN}" stroke-width="3" filter="url(#g)"/>'''


def stagger(rows, y0, lh, delay0=0.15, step=0.12):
    """rows: markup strings with {y}, or None for a small spacer. Returns (markup, next_y)."""
    out, y, i = [], y0, 0
    for r in rows:
        if r is None:
            y += 14; continue
        i += 1
        out.append(f'<g class="ln" style="animation-delay:{delay0 + i*step:.2f}s">' + r.replace("{y}", str(y)) + "</g>")
        y += lh
    return "\n".join(out), y


def up40(v):
    return int(math.ceil(v / 40) * 40)



CONTENT = json.load(open(HERE / "content.json"))
AMBER, VIOLET = "#e3b341", "#bc8cff"
TAGC = {"green": GREEN, "magenta": MAGENTA, "cyan": CYAN}


def months_between(a, b):
    """a, b: 'YYYY-MM' or 'YYYY'. Whole months from a to b."""
    ay, am = (a.split("-") + ["1"])[:2]
    by, bm = (b.split("-") + ["1"])[:2]
    return (int(by) - int(ay)) * 12 + int(bm) - int(am)


def span(months):
    y, m = divmod(months, 12)
    return " ".join(p for p in (f"{y}y" if y else "", f"{m}m" if m else "") if p) or "0m"


# ─────────────────────────────── header ───────────────────────────────
def build_header():
    c = CONTENT["header"]
    bar_left, bar_right = c["bar_left"], c["bar_right"]
    name = CONTENT["name"].upper()
    lines = c["lines"]
    nsize = 44
    text = bar_left + bar_right + name + "$ whoami>>" + "".join(lines)
    css = """@keyframes type{from{width:0}}
@keyframes flicker{0%{opacity:0}10%{opacity:1}14%{opacity:.2}22%{opacity:1}30%{opacity:.4}40%,100%{opacity:1}}
@keyframes gm{0%,92%,100%{transform:translate(0,0)}93%{transform:translate(5px,-1px)}95%{transform:translate(-3px,1px)}97%{transform:translate(2px,0)}}
@keyframes gc{0%,92%,100%{transform:translate(0,0)}93%{transform:translate(-5px,1px)}95%{transform:translate(4px,-1px)}97%{transform:translate(-2px,0)}}
.typing{animation:type .7s steps(8) .3s both}
.name{animation:flicker .9s linear 1.1s both}
.gm{animation:gm 6s linear 2s infinite}.gc{animation:gc 6s linear 2s infinite}"""
    defs = f"""<pattern id="scan" width="4" height="3" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#000" fill-opacity=".2"/></pattern>
<filter id="tglow" x="-5%" y="-40%" width="110%" height="180%"><feGaussianBlur stdDeviation="9"/></filter>
<filter id="sglow" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="3"/></filter>
<clipPath id="typeclip"><rect class="typing" x="{X}" y="80" width="140" height="30"/></clipPath>"""
    dotx = FR - 20 - len(bar_right) * 8.2 - 16
    def pack(text, width=80):
        """Wraps a ' · '-separated line at the separators so no row is wider than `width` characters."""
        rows_, cur = [], ""
        for seg in text.split(" · "):
            if cur and len(cur) + 3 + len(seg) > width:
                rows_.append(cur + " ·")
                cur = seg
            else:
                cur = f"{cur} · {seg}" if cur else seg
        return rows_ + [cur]

    rows = []
    for n, l in enumerate(lines):
        last = n == len(lines) - 1
        for k, part in enumerate(pack(l)):
            assert X + (3 + len(part)) * 9 < FR - 36, ("header line too long", part)
            mark = '<tspan class="cy">&gt;&gt;</tspan>' if k == 0 else '<tspan>&#160;&#160;</tspan>'
            body_ = f'<tspan class="cy" font-weight="700">{e(part)}</tspan>' if last else e(part)
            rows.append(f'<text class="fg" x="{X}" y="{{y}}" xml:space="preserve">{mark} {body_}</text>')
    desc_lines, _ = stagger(rows, 218, 24, delay0=1.75, step=0.25)
    cur_y = 218 + 24 * (len(rows) - 1) + 38
    h = up40(cur_y + 24)
    body = f'''<rect x="{FL}" y="{M}" width="{FR-FL}" height="34" fill="{CYAN}" fill-opacity=".08"/>
<line x1="{FL}" y1="{M+34}" x2="{FR}" y2="{M+34}" stroke="{CYAN}" stroke-opacity=".5"/>
<text x="{FL+16}" y="{M+22}" letter-spacing="1" class="cy" style="font-size:12px">{e(bar_left)}</text>
<text x="{FR-20}" y="{M+22}" letter-spacing="1" class="dim" text-anchor="end" style="font-size:12px">{e(bar_right)}</text>
<circle class="dot" cx="{dotx}" cy="{M+18}" r="4" fill="{GREEN}"/>
<circle class="dot" cx="{dotx}" cy="{M+18}" r="4" fill="{GREEN}" filter="url(#sglow)"/>
<g clip-path="url(#typeclip)"><text x="{X}" y="102" class="dim"><tspan class="gr">$</tspan> whoami</text></g>
<g class="name" font-weight="800" letter-spacing="2" style="font-size:{nsize}px">
<text x="{X}" y="172" fill="{CYAN}" opacity=".55" filter="url(#tglow)" style="font-size:{nsize}px">{name}</text>
<g class="gm"><text x="{X+3}" y="172" fill="{MAGENTA}" opacity=".75" style="font-size:{nsize}px">{name}</text></g>
<g class="gc"><text x="{X-3}" y="172" fill="{CYAN}" opacity=".85" style="font-size:{nsize}px">{name}</text></g>
<text x="{X}" y="172" fill="#f0fbff" style="font-size:{nsize}px">{name}</text>
</g>
{desc_lines}
<g class="ln" style="animation-delay:2.8s">
<text x="{X}" y="{cur_y+0}" class="gr">$</text>
<rect class="cursor" x="{X+18}" y="{cur_y-13}" width="10" height="17" fill="{CYAN}"/>
<rect class="cursor" x="{X+18}" y="{cur_y-13}" width="10" height="17" fill="{CYAN}" filter="url(#sglow)"/>
</g>
<rect x="{FL}" y="{M+35}" width="{FR-FL}" height="{h-M-35}" fill="url(#scan)"/>'''
    return slice_svg(h, body, title=CONTENT["name"],
                     desc=f'{CONTENT["name"]}. {c["summary"]}',
                     text=text, top=True, css=css, defs=defs, weights=(400, 700, 800))


# ─────────────────────────────── footer ───────────────────────────────
def build_footer():
    h = 80
    s = CONTENT["short"]
    text = f"$ exit connection to {s} closed. // EOF"
    body = f'''<text x="{X}" y="30" class="dim"><tspan class="gr">$</tspan> exit</text>
<text x="{X}" y="52" class="dim">connection to <tspan class="cy">{e(s)}</tspan> closed. <tspan fill="#484f58">// EOF</tspan></text>'''
    return slice_svg(h, body, title="End of profile", desc="Connection closed.", text=text, bottom=True)


# ──────────────────────────────── links ───────────────────────────────
LINKS = CONTENT["links"]
ICONS = json.load(open(HERE / "icons.json"))
SEG = W // len(LINKS)        # 220 px per button slice
BTN_W, BTN_STEP = 166, 204   # step >= SEG - 52 + BTN_W - ... keeps every button inside its own slice


def icon_markup(key, x, y, size=18):
    if key == "linkedin":   # simple generic "in" glyph (LinkedIn isn't in Simple Icons)
        return (f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="3" fill="{CYAN}"/>'
                f'<text x="{x + size/2}" y="{y + size - 4.5}" text-anchor="middle" font-weight="700" fill="#03040a" style="font-size:12px">in</text>')
    if key == "globe":
        s = size / 24
        return (f'<g transform="translate({x} {y}) scale({s})" fill="none" stroke="{CYAN}" stroke-width="2" stroke-linecap="round">'
                f'<circle cx="12" cy="12" r="10"/><path d="M2 12h20"/><path d="M12 2c3 3 4.5 6.3 4.5 10S15 19 12 22C9 19 7.5 15.7 7.5 12S9 5 12 2z"/></g>')
    if key == "file":
        s = size / 24
        return (f'<g transform="translate({x} {y}) scale({s})" fill="none" stroke="{CYAN}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">'
                f'<path d="M6 2h8l5 5v15H6z"/><path d="M14 2v5h5"/><path d="M9 13h7M9 17h7"/></g>')
    d = ICONS[key]
    return f'<path transform="translate({x} {y}) scale({size/24})" d="{d}" fill="{CYAN}"/>'


def build_links_head():
    h = CONTENT["handle"]
    body = heading(44, "links", "// 01") + f'''
<g class="ln" style="animation-delay:.15s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> ping {e(h)} --all-channels</text></g>'''
    return slice_svg(120, body, title="Links", desc="Where to find me", text=f"~/links// 01$ ping {h} --all-channels")


def build_link_button(k):
    L = LINKS[k]
    key, label, handle = L["key"], L["label"], L["sub"]
    h = 80
    x0 = SEG * k                       # this slice's position inside the full-width row
    lx = X + k * BTN_STEP - x0
    assert lx >= 0 and lx + BTN_W <= SEG, (k, lx)
    first, last = k == 0, k == len(LINKS) - 1
    bg0 = FL - x0 if first else 0
    bg1 = FR - x0 if last else SEG
    rails = (f"M{FL - x0} 0V{h}" if first else "") + (f"M{FR - x0} 0V{h}" if last else "")
    glow = (f"M{FL - x0} -40V{h+40}" if first else "") + (f"M{FR - x0} -40V{h+40}" if last else "")
    by, bh, cut = 12, 56, 12
    box = f"M{lx} {by}H{lx+BTN_W-cut}L{lx+BTN_W} {by+cut}V{by+bh}H{lx}Z"
    text = label + handle + "in"
    body = f'''<g class="ln" style="animation-delay:{.25 + k*.08:.2f}s">
<path d="{box}" fill="{CYAN}" fill-opacity=".05"/>
<path d="{box}" fill="none" stroke="{CYAN}" stroke-opacity=".55"/>
<path d="M{lx+BTN_W-cut} {by}L{lx+BTN_W} {by+cut}" stroke="{CYAN}" stroke-width="2"/>
<g filter="url(#g)" opacity=".5">{icon_markup(key, lx+12, by+11)}</g>
{icon_markup(key, lx+12, by+11)}
<text x="{lx+38}" y="{by+25}" font-weight="700" class="cy" style="font-size:13px">{e(label)}</text>
<text x="{lx+12}" y="{by+46}" class="dim" style="font-size:10px">{e(handle)}</text>
</g>'''
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{SEG}" height="{h}" viewBox="0 0 {SEG} {h}" role="img" aria-labelledby="t d">
<title id="t">{e(label)}</title>
<desc id="d">{e(label)}</desc>
<style>
{faces(text + visible(body))}
{BASE_CSS}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<defs>
<pattern id="grid" x="{(-x0) % 40}" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke="{CYAN}" stroke-opacity=".06"/></pattern>
<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>
<filter id="g" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="4"/></filter>
</defs>
{f'<path d="{glow}" fill="none" stroke="{CYAN}" stroke-width="3" opacity=".55" filter="url(#glow)"/>' if glow else ""}
<rect x="{bg0}" y="0" width="{bg1-bg0}" height="{h}" fill="#03040a"/>
<rect x="{bg0}" y="0" width="{bg1-bg0}" height="{h}" fill="url(#grid)"/>
{body}
{f'<path d="{rails}" fill="none" stroke="{CYAN}" stroke-width="1.2"/>' if rails else ""}
</svg>
'''


# ──────────────────────────────── now ─────────────────────────────────
def fmt(n):
    return "—" if n is None else f"{n:,}"


def active_days(calendar):
    return sum(1 for _, n in calendar if n > 0)


def now_alt(d, calendar):
    since = datetime.date.fromisoformat(d["created_at"][:10])
    return ("Right now: " + "; ".join(CONTENT["now"]) + ". "
            f'GitHub: {d["contributions_year"]:,} contributions in {d["year"]}, {active_days(calendar)} active days in the last year, '
            f'longest streak {d["streak_longest"]} days, member since {since:%B %Y}.')


def build_now(d, calendar):
    since = datetime.date.fromisoformat(d["created_at"][:10])
    parts = [heading(44, "now", "// 02"),
             f'<g class="ln" style="animation-delay:.15s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> cat ~/now.log</text></g>']
    ry, rh, lw, gap = 118, 150, 260, 16
    kv = [("this year", fmt(d["contributions_year"])), ("active days", str(active_days(calendar))),
          ("longest streak", f"{d['streak_longest']}d"), ("member since", f"{since:%b %Y}")]
    rows = "\n".join(
        f'<text x="{X+16}" y="{ry+56+i*26}" xml:space="preserve"><tspan class="cy">{e(k)}</tspan><tspan class="dim">{"." * (16 - len(k))}</tspan> <tspan class="fg">{e(v)}</tspan></text>'
        for i, (k, v) in enumerate(kv))
    parts.append(f'''<g class="ln" style="animation-delay:.25s">
<rect x="{X}" y="{ry}" width="{lw}" height="{rh}" fill="{CYAN}" fill-opacity=".035" stroke="{CYAN}" stroke-opacity=".35"/>
<path d="M{X} {ry+12}V{ry}H{X+12}" fill="none" stroke="{CYAN}" stroke-width="2"/>
<text x="{X+16}" y="{ry+24}" letter-spacing="1.5" class="dim" style="font-size:10.5px">GITHUB</text>
{rows}
</g>''')
    lx = X + lw + gap
    lwid = (FR - 36) - lx
    longest = max(len(t) for t in CONTENT["now"])
    assert 16 + (3 + longest) * 7.8 < lwid - 48, ("Right now line too long", longest)  # keeps ~48px spare for wider fallback fonts
    now = "\n".join(f'<text x="{lx+16}" y="{ry+52+i*26}" class="fg" style="font-size:13px"><tspan class="gr">&gt;&gt;</tspan> {e(s)}</text>' for i, s in enumerate(CONTENT["now"]))
    assert len(CONTENT["now"]) <= 3
    parts.append(f'''<g class="ln" style="animation-delay:.4s">
<rect x="{lx}" y="{ry}" width="{lwid}" height="{rh}" fill="{CYAN}" fill-opacity=".035" stroke="{CYAN}" stroke-opacity=".35"/>
<path d="M{lx} {ry+12}V{ry}H{lx+12}" fill="none" stroke="{CYAN}" stroke-width="2"/>
<text x="{lx+16}" y="{ry+24}" letter-spacing="1.5" class="dim" style="font-size:10.5px">RIGHT NOW</text>
{now}
<text x="{lx+16}" y="{ry+138}" class="dim" style="font-size:12px">plan &gt; build &gt; evaluate &gt; ship<tspan class="cursor cy"> ▌</tspan></text>
</g>''')
    fy = ry + rh + 30
    parts.append(f'<text x="{FR-36}" y="{fy}" text-anchor="end" fill="#484f58" style="font-size:11px">// last sync {d["updated"]}</text>')
    h = up40(fy + 16)
    text = re.sub(r"<[^>]+>", "", "".join(parts)) + "0123456789,—%.+()d$>▌"
    return slice_svg(h, "\n".join(parts), title="Now", desc=now_alt(d, calendar), text=html.unescape(text))


# ─────────────────────────────── build ────────────────────────────────
def build_build():
    items = CONTENT["build"]
    parts = [heading(44, "build", "// 03"),
             f'<g class="ln" style="animation-delay:.15s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> ls ~/build</text></g>']
    x0, w, rh, gap, y = X, (FR - 36) - X, 84, 12, 118
    tcol = 262                    # title column width
    cut = 14
    for i, it in enumerate(items):
        tl = textwrap.wrap(it["title"], 26)
        dl = textwrap.wrap(it["desc"], 60)
        assert len(tl) <= 2 and len(dl) <= 3, (it["title"], tl, dl)
        tstart = y + (rh - len(tl) * 20) / 2 + 15
        dstart = y + (rh - len(dl) * 20) / 2 + 15
        box = f"M{x0} {y}H{x0+w-cut}L{x0+w} {y+cut}V{y+rh}H{x0}Z"
        tx = "".join(f'<text x="{x0+18}" y="{tstart+k*20:.0f}" font-weight="700" class="cy" style="font-size:14px">{e(l)}</text>' for k, l in enumerate(tl))
        dx = "".join(f'<text x="{x0+18+tcol}" y="{dstart+k*20:.0f}" class="fg" style="font-size:13px">{e(l)}</text>' for k, l in enumerate(dl))
        parts.append(f'''<g class="ln" style="animation-delay:{.25 + i*.1:.2f}s">
<path d="{box}" fill="{CYAN}" fill-opacity=".035"/>
<path d="{box}" fill="none" stroke="{CYAN}" stroke-opacity=".4"/>
<path d="M{x0+w-cut} {y}L{x0+w} {y+cut}" stroke="{CYAN}" stroke-width="2"/>
<line x1="{x0+tcol}" y1="{y+14}" x2="{x0+tcol}" y2="{y+rh-14}" stroke="{CYAN}" stroke-opacity=".25"/>
{tx}{dx}
</g>''')
        y += rh + gap
    h = up40(y + 8)
    text = re.sub(r"<[^>]+>", "", "".join(parts))
    desc = "What I build: " + " ".join(f'{it["title"]}: {it["desc"]}' for it in items)
    return slice_svg(h, "\n".join(parts), title="What I build", desc=desc, text=html.unescape(text))


# ────────────────────────────── projects ──────────────────────────────
CARD_H = 200


def build_projects_head():
    h = 120
    body = heading(44, "projects", "// 05") + f'''
<g class="ln" style="animation-delay:.2s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> ls -l ~/projects</text></g>'''
    return slice_svg(h, body, title="Projects", desc="Projects", text="~/projects// 05$ ls -l")


def build_card(p, side, delay):
    x0 = 52 if side == "L" else 10          # card box, 378 wide, 20px gutter between the two cards
    cw, y0, ch = 378, 12, 176
    pad = 18
    tx = x0 + pad
    cut = 16
    tagc = TAGC[p["tagc"]]
    box = f"M{x0} {y0}H{x0+cw-cut}L{x0+cw} {y0+cut}V{y0+ch}H{x0+cut}L{x0} {y0+ch-cut}Z"
    lines = textwrap.wrap(p["desc"], 43)
    assert len(lines) <= 3, (p["slug"], lines)
    assert len(p["stack"]) <= 46, p["stack"]
    tag_w = len(p["tag"]) * 7.6 + 16
    title_w = len(p["name"]) * 10.2
    assert title_w + 40 < cw - 2 * pad, p["name"]
    desc = "\n".join(f'<text x="{tx}" y="{100 + i*20}" class="fg" style="font-size:13px">{e(l)}</text>' for i, l in enumerate(lines))
    body = f'''<g class="ln" style="animation-delay:{delay:.2f}s">
<path d="{box}" fill="{CYAN}" fill-opacity=".035"/>
<path d="{box}" fill="none" stroke="{CYAN}" stroke-opacity=".4"/>
<path d="M{x0+cw-cut} {y0}L{x0+cw} {y0+cut}" stroke="{CYAN}" stroke-width="2"/>
<text x="{tx}" y="{y0+34}" font-weight="700" fill="{CYAN}" filter="url(#g)" opacity=".6" style="font-size:17px">{e(p["name"])}</text>
<text x="{tx}" y="{y0+34}" font-weight="700" class="cy" style="font-size:17px">{e(p["name"])}</text>
<path d="M{tx+title_w+11} {y0+31}l8-8M{tx+title_w+13} {y0+23}h6v6" fill="none" stroke="{CYAN}" stroke-width="1.6"/>
<rect x="{tx}" y="{y0+46}" width="{tag_w}" height="18" fill="none" stroke="{tagc}" stroke-opacity=".8"/>
<text x="{tx+8}" y="{y0+59}" letter-spacing="1" fill="{tagc}" style="font-size:11px">{e(p["tag"])}</text>
{desc}
<text x="{tx}" y="{y0+158}" class="dim" style="font-size:12px">{e(p["stack"])}</text>
</g>'''
    text = p["name"] + p["tag"] + p["desc"] + p["stack"]
    return half_slice(CARD_H, side, body, title=p["name"],
                      desc=f'{p["name"]}: {p["desc"]} {p["tag"].capitalize()}. {p["stack"].replace(" · ", ", ")}.', text=text)


# ─────────────────────────────── stack ────────────────────────────────
def build_stack():
    STACK = CONTENT["stack"]
    parts = [heading(44, "stack", "// 06"),
             f'<g class="ln" style="animation-delay:.15s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> scan --loadout --top-level</text></g>']
    y, rowh = 126, 40
    cw = 0.6 * 13          # char advance at 13px
    xmax = FR - 36
    for r, (cat, items) in enumerate(STACK):
        parts.append(f'<g class="ln" style="animation-delay:{.25 + r*.1:.2f}s">')
        parts.append(f'<text x="{X}" y="{y+20}" class="dim" style="font-size:13px">{e(cat)}</text>')
        parts.append(f'<text x="{X+112}" y="{y+20}" class="cy" style="font-size:13px">›</text>')
        x0 = X + 132
        x = x0
        for it in items:
            w = len(it) * cw + 26
            if x + w > xmax:           # wrap onto the next line inside the same row
                x = x0
                y += rowh - 6
            parts.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="30" fill="{CYAN}" fill-opacity=".06" stroke="{CYAN}" stroke-opacity=".55"/>')
            parts.append(f'<path d="M{x:.1f} {y+8}V{y}H{x+8:.1f}" fill="none" stroke="{CYAN}" stroke-width="2"/>')
            parts.append(f'<text x="{x+13:.1f}" y="{y+20}" font-weight="700" class="cy" style="font-size:13px">{e(it)}</text>')
            x += w + 10
        parts.append("</g>")
        y += rowh + 4
    h = up40(y + 10)
    text = "~/stack// 06$ scan --loadout --top-level›" + "".join(c + "".join(i) for c, i in STACK)
    desc = "Tech stack. " + " ".join(f"{c}: {', '.join(i)}." for c, i in STACK)
    return slice_svg(h, "\n".join(parts), title="Tech stack", desc=desc, text=text)


# ─────────────────────────────── career ───────────────────────────────
def build_career(today):
    now_ym = f"{today.year}-{today.month:02d}"
    descs = []
    y0 = 134
    parts = [heading(44, "career", "// 07"),
             f'<g class="ln" style="animation-delay:.15s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> git log --oneline --career</text></g>']
    for i, c in enumerate(CONTENT["career"]):
        y = y0 + i * 40
        end = c["end"] or now_ym
        dur = span(months_between(c["start"], end))
        a = c["start"] if "-" in c["start"] else c["start"]
        b = "now" if c["end"] is None else c["end"]
        cur = c["end"] is None
        dotc = GREEN if cur else (AMBER if c.get("edu") else CYAN)
        line = f'<line x1="{X+4}" y1="{y+14}" x2="{X+4}" y2="{y+40-6}" stroke="{CYAN}" stroke-opacity=".35"/>' if i < len(CONTENT["career"]) - 1 else ""
        parts.append(f'''<g class="ln" style="animation-delay:{.25 + i*.1:.2f}s">
{line}
<circle cx="{X+4}" cy="{y+6}" r="4.5" fill="{dotc}"{' class="dot"' if cur else ''}/>
<text x="{X+24}" y="{y+11}" class="dim" style="font-size:13px">{e(a)} → {e(b)}</text>
<text x="{X+170}" y="{y+11}" class="fg" style="font-size:14px">{e(c["title"])} <tspan class="dim">@</tspan> <tspan class="cy" font-weight="700">{e(c["org"])}</tspan></text>
<text x="{FR-36}" y="{y+11}" text-anchor="end" class="dim" style="font-size:13px">{dur}</text>
</g>''')
        descs.append(f'{c["title"]} at {c["org"]}, {c["start"]} to {"present" if cur else c["end"]} ({dur})')
        assert X + 170 + (len(c["title"]) + len(c["org"]) + 3) * 8.4 < FR - 36 - 40, c["org"]
    h = up40(y0 + len(CONTENT["career"]) * 40 + 10)
    text = re.sub(r"<[^>]+>", "", "".join(parts)) + "0123456789→"
    return slice_svg(h, "\n".join(parts), title="Career",
                     desc="Career: " + "; ".join(descs) + ".", text=html.unescape(text))

HW = W // 2   # half-slice width (440, a multiple of 40 so the grid stays aligned)


def half_slice(h, side, body, *, title, desc, text, weights=(400, 700)):
    """Left or right half of a full-width row; only its outer side has a rail."""
    assert h % 40 == 0
    rx = FL if side == "L" else HW - M
    bx0, bx1 = (FL, HW) if side == "L" else (0, HW - M)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{HW}" height="{h}" viewBox="0 0 {HW} {h}" role="img" aria-labelledby="t d">
<title id="t">{e(title)}</title>
<desc id="d">{e(desc)}</desc>
<style>
{faces(text + visible(body), weights)}
{BASE_CSS}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<defs>
{DEFS}
</defs>
<path d="M{rx} -40V{h+40}" fill="none" stroke="{CYAN}" stroke-width="3" opacity=".55" filter="url(#glow)"/>
<rect x="{bx0}" y="0" width="{bx1-bx0}" height="{h}" fill="#03040a"/>
<rect x="{bx0}" y="0" width="{bx1-bx0}" height="{h}" fill="url(#grid)"/>
{body}
<path d="M{rx} 0V{h}" fill="none" stroke="{CYAN}" stroke-width="1.2"/>
</svg>
'''


# ─────────────────────────── contribution city ────────────────────────

CITY_TW, CITY_TH = 25, 12.5                  # iso tile width / height
CITY_OX, CITY_OY = 152.5, 262                # grid origin inside the 880-wide slice
CITY_HMAX = 118                              # tallest building, px
ROOFS = ["#0c2d6b", "#1554c0", "#2f81f7", "#1fd5ff"]   # navy → electric blue, matching the neon console
WIN_ON, WIN_ON_SIDE, WIN_OFF = "#7df9ff", "#4cc9f0", "#111827"


def _p(x, y):
    return f"{x:.1f},{y:.1f}"


def _rng(seed):
    """Tiny deterministic PRNG, so the same data always draws the same windows."""
    state = int(hashlib.sha256(seed.encode()).hexdigest()[:16], 16)
    while True:
        state = (state * 6364136223846793005 + 1442695040888963407) % 2**64
        yield (state >> 11) / 2**53


def _levels(counts):
    """GitHub-style quartile thresholds over the non-zero days."""
    nz = sorted(c for c in counts if c > 0)
    if not nz:
        return [1, 1, 1]
    q = lambda f: nz[min(len(nz) - 1, int(len(nz) * f))]
    return [q(.25), q(.5), q(.75)]


def build_city(calendar, updated):
    days = [(datetime.date.fromisoformat(d), n) for d, n in calendar]
    counts = [n for _, n in days]
    total, peak = sum(counts), max(counts) if counts else 0
    lv = _levels(counts)
    rnd = _rng(f"{updated}-{total}")
    start = days[0][0]

    cells = []
    for d, n in days:
        idx = (d - start).days
        cells.append((idx // 7, (d.weekday() + 1) % 7, n))      # week column, Sunday = 0
    cells.sort(key=lambda c: (c[0] + c[1], c[0]))                 # back to front

    shapes, flick = [], 0
    for w, dow, n in cells:
        cx = CITY_OX + (w - dow) * CITY_TW / 2
        cy = CITY_OY + (w + dow) * CITY_TH / 2
        L, R = (cx - CITY_TW / 2, cy), (cx + CITY_TW / 2, cy)
        T, B = (cx, cy - CITY_TH / 2), (cx, cy + CITY_TH / 2)
        if n == 0:
            shapes.append(f'<path d="M{_p(*T)}L{_p(*R)}L{_p(*B)}L{_p(*L)}Z" fill="#161b22" stroke="#0d1117" stroke-width=".6"/>')
            continue
        h = 8 + (CITY_HMAX - 8) * math.sqrt(n / peak)
        level = sum(n > t for t in lv)
        Tu, Ru, Bu, Lu = [(x, y - h) for x, y in (T, R, B, L)]
        shapes.append(f'<path d="M{_p(*L)}L{_p(*B)}L{_p(*Bu)}L{_p(*Lu)}Z" fill="#1a2440"/>'
                      f'<path d="M{_p(*B)}L{_p(*R)}L{_p(*Ru)}L{_p(*Bu)}Z" fill="#111831"/>'
                      f'<path d="M{_p(*Tu)}L{_p(*Ru)}L{_p(*Bu)}L{_p(*Lu)}Z" fill="{ROOFS[level]}"/>')
        on, side, off, fl = [], [], [], []
        for face, (a, b) in (("l", (L, B)), ("r", (B, R))):
            for r in range(int((h - 6) // 7)):
                v0 = 5 + r * 7
                for u0 in (.18, .58):
                    lit = next(rnd) < .55
                    if not lit and next(rnd) < .5:
                        continue
                    pts = [(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u - v)
                           for u, v in ((u0, v0), (u0 + .26, v0), (u0 + .26, v0 + 3.2), (u0, v0 + 3.2))]
                    seg = "M" + "L".join(_p(*q) for q in pts) + "Z"
                    if not lit:
                        off.append(seg)
                    elif next(rnd) < .03:
                        fl.append((seg, face))
                    else:
                        (on if face == "l" else side).append(seg)
        if off:
            shapes.append(f'<path d="{"".join(off)}" fill="{WIN_OFF}"/>')
        if on:
            shapes.append(f'<path d="{"".join(on)}" fill="{WIN_ON}"/>')
        if side:
            shapes.append(f'<path d="{"".join(side)}" fill="{WIN_ON_SIDE}"/>')
        for seg, face in fl:
            flick += 1
            shapes.append(f'<path class="f{flick % 3}" d="{seg}" fill="{WIN_ON if face == "l" else WIN_ON_SIDE}"/>')

    # night sky in the empty top-right corner: stars, moon, a plane crossing
    stars = []
    for i in range(160):
        # two patches of empty sky: top-right (most of it) and the strip above the low left skyline
        if next(rnd) < .62:
            x, y = 470 + next(rnd) * 360, 108 + next(rnd) * 177
        else:
            x, y = 60 + next(rnd) * 410, 108 + next(rnd) * 97
        if (x - (FR - 80)) ** 2 + (y - 160) ** 2 < 52 ** 2:   # keep the moon (and its glow) clear
            continue
        cls = f' class="s{i % 3}"' if i % 3 == 0 else ""
        stars.append(f'<circle{cls} cx="{x:.1f}" cy="{y:.1f}" r="{(.6, .8, 1.1)[i % 3]}" fill="#c9d1d9" opacity="{.35 + next(rnd) * .5:.2f}"/>')
    busiest_d, busiest_n = max(days, key=lambda t: t[1]) if days else (None, 0)
    info = [f'<tspan class="cy" font-weight="700">{total:,}</tspan> contributions · last 365 days',
            f'busiest day <tspan class="fg">{busiest_d:%b} {busiest_d.day}</tspan> · {busiest_n}' if busiest_n else "",
            f'{sum(1 for n in counts if n)} active days']
    info_svg = "".join(f'<text x="{FR-36}" y="{300 + i*20}" text-anchor="end" class="dim" style="font-size:12px">{t}</text>'
                       for i, t in enumerate(info) if t)
    legend = "".join(f'<rect x="{X + 52 + i*16}" y="{642}" width="11" height="11" fill="{c}"/>'
                     for i, c in enumerate(["#161b22"] + ROOFS))
    body = heading(44, "contribution-city", "// 04") + f'''
<g class="ln" style="animation-delay:.15s"><text x="{X}" y="96" class="dim"><tspan class="gr">$</tspan> render-city --last 365d <tspan fill="#484f58"># one building per day</tspan></text></g>
<g>{"".join(stars)}</g>
<circle cx="{FR-80}" cy="{160}" r="40" fill="url(#moonglow)"/>
<circle cx="{FR-80}" cy="{160}" r="14" fill="#e6edf3"/>
<circle cx="{FR-74}" cy="{155}" r="12.5" fill="#03040a"/>
<g class="plane"><g transform="translate(0 128) scale(2.6)"><rect x="0" y="0" width="14" height="2" rx="1" fill="#6e7681"/><circle class="bl" cx="0" cy="1" r="1.2" fill="#ff7b72"/><circle class="bl" cx="14" cy="1" r="1.2" fill="#f0f6fc" style="animation-delay:.7s"/></g></g>
{info_svg}
{"".join(shapes)}
<text x="{X}" y="{652}" class="dim" style="font-size:11px">quiet</text>{legend}<text x="{X + 52 + 5*16 + 6}" y="{652}" class="dim" style="font-size:11px">skyscraper</text>'''
    css = f"""@keyframes tw{{0%,100%{{opacity:.9}}50%{{opacity:.15}}}}
@keyframes fl{{0%,40%,100%{{opacity:1}}45%,60%{{opacity:.1}}}}
@keyframes blink{{0%,90%,100%{{opacity:0}}93%{{opacity:1}}}}
@keyframes fly{{from{{transform:translate({FL - 60}px,0)}}to{{transform:translate({FR + 60}px,-30px)}}}}
.s0{{animation:tw 3s infinite}}
.f0{{animation:fl 5s infinite}}.f1{{animation:fl 7s infinite 2s}}.f2{{animation:fl 9s infinite 4s}}
.plane{{animation:fly 26s linear infinite}}.bl{{animation:blink 1.4s infinite}}"""
    defs = '<radialGradient id="moonglow"><stop offset="0" stop-color="#f0f6fc" stop-opacity=".22"/><stop offset="1" stop-color="#f0f6fc" stop-opacity="0"/></radialGradient>'
    desc = (f"Contribution city: an isometric night skyline with one building per day of the last year, "
            f"taller and brighter for busier days. {total:,} contributions"
            + (f", busiest day {busiest_d:%B} {busiest_d.day} with {busiest_n}" if busiest_n else "") + ".")
    return slice_svg(680, body, title="Contribution city", desc=desc,
                     text="~/contribution-city// 04$ render-city --last 365d # one building per dayquietskyscraper",
                     css=css, defs=defs)




def write(rel, svg):
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg)


def main():
    global OUT
    import argparse
    ap = argparse.ArgumentParser(description="Render the profile SVGs from data/*.json and content.json.")
    ap.add_argument("--data", type=pathlib.Path, default=DATA, help="folder with stats.json and calendar.json")
    ap.add_argument("--out", type=pathlib.Path, default=OUT, help="folder to write the SVGs into")
    args = ap.parse_args()
    OUT = args.out
    stats = json.load(open(args.data / "stats.json"))
    calendar = json.load(open(args.data / "calendar.json"))
    today = datetime.date.fromisoformat(stats["updated"])
    write("header.svg", build_header())
    write("links.svg", build_links_head())
    for k, L in enumerate(LINKS):
        write(f"links/{L['key']}.svg", build_link_button(k))
    write("now.svg", build_now(stats, calendar))
    write("build.svg", build_build())
    write("contribution-city.svg", build_city(calendar, stats["updated"]))
    write("projects.svg", build_projects_head())
    for i, p in enumerate(CONTENT["projects"]):
        write(f"card-{p['slug']}.svg", build_card(p, "L" if i % 2 == 0 else "R", 0.3 + i * 0.12))
    write("stack.svg", build_stack())
    write("career.svg", build_career(today))
    write("footer.svg", build_footer())
    print("rendered", len(list(OUT.rglob("*.svg"))), "SVGs into", OUT)


if __name__ == "__main__":
    main()
