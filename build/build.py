"""Builds every picture in the README: plain SVG, animated with CSS only.

GitHub shows README images as <img>, so there is no JavaScript, no hover and no web fonts in here.
Text is shaped and turned into outlines, pictures travel inside the SVG as WebP sprites.

    pip install fonttools brotli uharfbuzz
    python build/build.py
"""
import base64, io, json, math, random, re
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

HERE = Path(__file__).parent
OUT = HERE.parent / "assets"
PAPER, INK, BLUE, NIGHT = "#f5f5f2", "#111111", "#1f3a9e", "#0b0d14"


# ── type ────────────────────────────────────────────────────────────────────────────────────────
class Face:
    def __init__(self, file, **axes):
        font = TTFont(HERE / "fonts" / file)
        if axes:
            font = instantiateVariableFont(font, axes)
        font.flavor = None
        raw = io.BytesIO()
        font.save(raw)
        self.font, self.glyphs, self.order = font, font.getGlyphSet(), font.getGlyphOrder()
        self.upm = font["head"].unitsPerEm
        self.hb = hb.Font(hb.Face(raw.getvalue()))

    def set(self, text, size, x=0.0, y=0.0, anchor="start", track=0.0):
        """-> (list of (path, x, advance) for each glyph, width)"""
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"liga": False})
        k = size / self.upm
        width = sum(p.x_advance * k + track for p in buf.glyph_positions) - track
        x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
        out = []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
            self.glyphs[self.order[info.codepoint]].draw(TransformPen(pen, (k, 0, 0, -k, x + pos.x_offset * k, y)))
            adv = pos.x_advance * k + track
            out.append((pen.getCommands(), x, adv))
            x += adv
        return out, width


SANS = Face("Geist-Variable.woff2", wght=500)
HAND = Face("Caveat-600.woff2")
MANROPE = Face("Manrope.woff2", wght=700)
SERIF = Face("SourceSerif4-300.woff2")
HEDVIG = Face("Hedvig-400.woff2")
ARCHIVO = Face("Archivo-Variable.woff2", wght=800, wdth=116)


def text(face, string, size, x, y, fill, anchor="start", track=0.0, extra=""):
    glyphs, _ = face.set(string, size, x, y, anchor, track)
    return f'<path fill="{fill}" {extra} d="{"".join(g[0] for g in glyphs)}"/>'


def typed(face, lines, size, x, y, fill, start, speed=0.034, lead=1.22):
    """Lines that write themselves: every glyph appears at its own moment. Returns (svg, end time)."""
    out, t = [], start
    for i, line in enumerate(lines):
        for d, _, _ in face.set(line, size, x, y + i * size * lead)[0]:
            if d:
                out.append(f'<path class="ch" style="animation-delay:{t:.2f}s" d="{d}"/>')
            t += speed
    return f'<g fill="{fill}">{"".join(out)}</g>', t


def img(name, x, y, w, h, extra=""):
    data = base64.b64encode((HERE / "img" / name).read_bytes()).decode()
    return f'<image {extra} x="{x}" y="{y}" width="{w}" height="{h}" href="data:image/webp;base64,{data}"/>'


def svg(name, w, h, title, body, css="", defs="", pad=0):
    still = "@media (prefers-reduced-motion:reduce){*{animation-duration:.001s!important;animation-delay:0s!important;animation-iteration-count:1!important}}"
    doc = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-pad} {-pad} {w + 2 * pad} {h + 2 * pad}" width="{w + 2 * pad}" height="{h + 2 * pad}" role="img" aria-label="{title}">'
        f"<title>{title}</title><style>{css}{still}</style><defs>{defs}</defs>{body}</svg>"
    )
    (OUT / name).write_text(doc)
    print(f"{name:28}{len(doc) / 1024:7.0f} KB")


LOGO = '<path fill="{c}" transform="translate({x} {y}) scale({s})" d="M79.73 23.23A40 40 0 1 0 79.73 76.77A10 10 0 0 0 64.86 63.38A20 20 0 1 1 64.86 36.62A10 10 0 0 0 79.73 23.23Z"/>'


# ── hero: he looks at whatever is being said ────────────────────────────────────────────────────
HW, HH, COLS, FRONT, LEFT, RIGHT = 280, 204, 6, 18, 0, 35


def turn(plan, total):
    """plan: [(time, frame to look at)], 24 frames a second between poses -> keyframes over the sprite."""
    keys, now = [(0, FRONT)], FRONT
    for t, goal in plan:
        step = 1 if goal > now else -1
        while now != goal:
            now += step
            t += 1 / 24
            keys.append((t, now))
    return "".join(
        f"{100 * t / total:.2f}%{{transform:translate({-(f % COLS) * HW}px,{-(f // COLS) * HH}px)}}" for t, f in keys
    ) + f"100%{{transform:translate({-(now % COLS) * HW}px,{-(now // COLS) * HH}px)}}"


def pill(x, y, w, h, fill, delay, content, origin, r=None):
    return (
        f'<g class="pop" style="transform-origin:{origin[0]}px {origin[1]}px;animation-delay:{delay}s">'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r or h / 2}" fill="{fill}"/>{content}</g>'
    )


def hero(name, bg, fg, box, boxink, mark, shade):
    W, H = 1000, 600
    fx, fy = 290, 74
    hello, _ = typed(SANS, ["Hello, I'm Carlos."], 50, 308, 407, boxink, 1.0, 0.045)
    one, _ = typed(SANS, ["I'm kind of a", "software engineer."], 36, 48, 224, boxink, 3.35)
    two, t2 = typed(SANS, ["But I also like", "designing cool stuff."], 36, 588, 374, boxink, 5.5)
    bx, by, bw, bh = 556, 322, 404, 126
    note = "".join(g[0] for g in HAND.set("that's me", 58, 716, 158)[0])
    F, front = 18, FRONT
    css = f"""
.ch{{opacity:0;animation:on .01s linear forwards}}@keyframes on{{to{{opacity:1}}}}
.pop{{animation:pop .6s cubic-bezier(.3,1.5,.5,1) both}}@keyframes pop{{from{{transform:scale(0)}}to{{transform:scale(1)}}}}
.bye{{transform-origin:500px 390px;animation:bye .38s cubic-bezier(.6,-.3,.8,.4) 2.6s forwards}}@keyframes bye{{to{{transform:scale(0);opacity:0}}}}
.rise{{animation:rise 1s cubic-bezier(.2,.8,.2,1) both}}@keyframes rise{{from{{transform:translateY(90px);opacity:0}}to{{transform:none;opacity:1}}}}
.spr{{transform:translate({-(front % COLS) * HW}px,{-(front // COLS) * HH}px);animation:intro 9s step-end both,idle 15s step-end 9s infinite}}
@keyframes intro{{{turn([(2.75, LEFT), (4.75, RIGHT), (7.5, FRONT)], 9)}}}
@keyframes idle{{{turn([(3.5, LEFT), (6.6, RIGHT), (10.2, FRONT)], 15)}}}
.ink{{fill:none;stroke:{mark};stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1;stroke-dashoffset:1;opacity:0;animation:ink .8s ease-out forwards}}@keyframes ink{{1%{{opacity:1}}to{{stroke-dashoffset:0;opacity:1}}}}
.wipe{{transform-origin:700px 0;animation:wipe .7s ease-out 8.3s both}}@keyframes wipe{{from{{transform:scaleX(0)}}to{{transform:none}}}}
"""
    defs = (
        f'<clipPath id="panel"><rect width="{W}" height="{H}" rx="28"/></clipPath>'
        f'<clipPath id="head"><rect x="{fx + 70}" y="{fy}" width="{HW}" height="{HH}"/></clipPath>'
        f'<clipPath id="w"><rect class="wipe" x="700" y="90" width="230" height="100"/></clipPath>'
        f'<radialGradient id="glow"><stop offset="0" stop-color="{shade}"/><stop offset="1" stop-color="{shade}" stop-opacity="0"/></radialGradient>'
    )
    body = f"""<g clip-path="url(#panel)"><rect width="{W}" height="{H}" fill="{bg}"/>
<ellipse cx="500" cy="430" rx="430" ry="360" fill="url(#glow)"/>
{LOGO.format(c=fg, x=30, y=26, s=.5)}{text(SANS, "carlosmatac.com", 26, 962, 60, fg, "end")}
<g class="rise">{img("body.webp", fx, fy + 180, 420, 490)}<g clip-path="url(#head)"><g transform="translate({fx + 70} {fy})"><g class="spr">{img("head.webp", 0, 0, HW * 6, HH * 6)}</g></g></g></g>
<g class="bye">{pill(272, 340, 456, 100, box, .5, hello, (500, 390))}</g>
{pill(16, 172, 372, 126, box, 2.95, one, (388, 235), 40)}
{pill(bx, by, bw, bh, box, 5.1, two, (bx, by + 63), 40)}
<path transform="translate(-13 0)" class="ink" pathLength="1" stroke-width="6" style="animation-delay:{t2 + .1:.2f}s;animation-duration:1.1s" d="M612 {by - 10}C760 {by - 26} 930 {by - 16} 972 {by + 6}C1000 {by + 40} 992 {by + 118} 948 {by + bh + 10}C820 {by + bh + 22} 640 {by + bh + 20} 566 {by + bh + 4}C536 {by + 96} 540 {by + 20} 584 {by - 2}C630 {by - 18} 690 {by - 16} 730 {by - 16}"/>
<g transform="translate(-28 0)"><g clip-path="url(#w)"><path fill="{mark}" d="{note}"/></g>
<path class="ink" pathLength="1" stroke-width="6" style="animation-delay:9s;animation-duration:.5s" d="M704 148C680 150 662 156 640 170"/>
<path class="ink" pathLength="1" stroke-width="6" style="animation-delay:9.4s;animation-duration:.3s" d="M656 146L638 171L668 176"/></g>
</g>"""
    svg(name, W, H, "Hello, I'm Carlos. I'm kind of a software engineer. But I also like designing cool stuff.", body, css, defs)


# ── work: one card per project, each moving the way its own site does ───────────────────────────
CW, CH = 600, 440
CARD = f'<clipPath id="card"><rect width="{CW}" height="{CH}" rx="24"/></clipPath>'


def tag(label, fill="#ffffff", ink=INK):
    _, w = SANS.set(label, 25)
    return f'<rect x="22" y="22" width="{w + 44:.0f}" height="50" rx="25" fill="{fill}"/>{text(SANS, label, 25, 44, 56, ink)}'


def card(name, title, body, css="", defs=""):
    svg(name, CW, CH, title, f'<g clip-path="url(#card)">{body}</g>', css, CARD + defs, pad=7)


def algoreto():
    n, period, w = 8, 18, CW / 8
    # Each strip is a revolving door: it closes on one still and opens on the next.
    css = f"""@keyframes door{{0%{{transform:scaleX(0)}}2.2%{{transform:scaleX(1)}}25%{{transform:scaleX(1)}}27.2%,100%{{transform:scaleX(0)}}}}
.d{{animation:door {period}s cubic-bezier(.6,0,.4,1) infinite both}}@media (prefers-reduced-motion:reduce){{.d{{animation:none!important}}}}"""
    defs = "".join(f'<clipPath id="s{i}"><rect x="{i * w}" width="{w + .6}" height="{CH}"/></clipPath>' for i in range(n))
    defs += "".join(img(f"film-{k}.webp", 0, 0, CW, CH, f'id="f{k}"') for k in range(4))
    defs += '<linearGradient id="dk" x2="0" y2="1"><stop offset=".45" stop-color="#020d06" stop-opacity="0"/><stop offset="1" stop-color="#020d06" stop-opacity=".92"/></linearGradient>'
    strips = ""
    for i in range(n):
        for k in range(4):
            delay = k * period / 4 + i * .09 - period - 1.5
            strips += f'<g class="d" style="transform-origin:{(i + .5) * w}px 0;animation-delay:{delay:.2f}s"><g clip-path="url(#s{i})"><use href="#f{k}"/></g></g>'
    a, wa = MANROPE.set("Made to be ", 57, 30, 404, track=-1.5)
    card("work-algoreto.svg", "algoreto: launch videos for startups, and the websites and brands that go with them",
         f'<rect width="{CW}" height="{CH}" fill="#032611"/>{strips}<rect width="{CW}" height="{CH}" fill="url(#dk)"/>'
         f'<path fill="#f7f8f2" d="{"".join(g[0] for g in a)}"/>{text(MANROPE, "noticed.", 57, 30 + wa + 1, 404, "#c3fb2c", track=-1.5)}{tag("algoreto", "#c3fb2c", "#020d06")}', css, defs)


def boil(files, x, y, w, h, fps=6):
    """Line boil: the same drawing, redrawn a few times and shown in turn."""
    n = len(files)
    css = f"@keyframes boil{{0%{{opacity:1}}{100 / n:.3f}%,100%{{opacity:0}}}}.b{{animation:boil {n / fps:.3f}s step-end infinite}}"
    # With reduced motion only the first drawing stays.
    css += "@media (prefers-reduced-motion:reduce){.b{animation:none!important}.b+.b{opacity:0}}"
    return css, "".join(img(f, x, y, w, h, f'class="b" style="animation-delay:{(i - n) / fps:.3f}s"') for i, f in enumerate(files))


def architecture():
    css, house = boil([f"casa-{i}.webp" for i in (1, 2, 3, 4)], -128, 218, 740, 234)
    css += """.l{stroke:#b9ad99;stroke-width:1.5;stroke-dasharray:1;animation:l 9s ease-in-out infinite}@keyframes l{0%{stroke-dashoffset:1}22%,86%{stroke-dashoffset:0}100%{stroke-dashoffset:-1}}
@media (prefers-reduced-motion:reduce){.l{animation:none!important}}"""
    card("work-andres-mata.svg", "Andrés Mata Arquitectura: the website and film of an architecture studio in Granada",
         f'<rect width="{CW}" height="{CH}" fill="#f8f6f1"/><path class="l" pathLength="1" d="M574 0V440"/><path class="l" pathLength="1" style="animation-delay:.5s" d="M0 262H600"/>'
         f'{house}{text(SERIF, "Arquitectura que", 58, 30, 146, "#1a1917", track=-1)}{text(SERIF, "nace del", 58, 30, 208, "#1a1917", track=-1)}{text(SERIF, "lugar.", 58, 252, 208, "#b8441c", track=-1)}'
         f'{tag("Andrés Mata Arquitectura", "#1a1917", "#f8f6f1")}', css)


def diego():
    css, him = boil([f"diego-{i}.webp" for i in (0, 1, 2)], 318, 24, 270, 752)
    words = ["Hola", "Hello", "Ciao", "Hallo", "Bonjour"]
    n = len(words)
    css += f"@keyframes say{{0%{{opacity:1}}{100 / n:.1f}%,100%{{opacity:0}}}}.w{{opacity:0;animation:say {n * 1.3}s step-end infinite}}@media (prefers-reduced-motion:reduce){{.w{{animation:none!important}}.w0{{opacity:1}}}}"
    say = "".join(text(ARCHIVO, w, 34, 32, 196, "#8c857a", extra=f'class="w w{i}" style="animation-delay:{i * 1.3 - n * 1.3:.1f}s"') for i, w in enumerate(words))
    card("work-diego-prados.svg", "Diego Prados: a personal website drawn in pencil",
         f'<rect width="{CW}" height="{CH}" fill="url(#m)"/>{him}{say}{text(ARCHIVO, "Diego", 84, 28, 322, "#1a1917", track=-3)}{text(ARCHIVO, "Prados", 84, 28, 402, "#1a1917", track=-3)}{tag("Diego Prados", "#1a1917", "#f1f0ec")}',
         css, '<linearGradient id="m" x2="1" y2="1"><stop stop-color="#f3f2ef"/><stop offset="1" stop-color="#d6d4cc"/></linearGradient>')


def aksum():
    from PIL import Image

    rnd, cell = random.Random(7), 12
    cols, rows = CW // cell, -(-CH // cell)
    small = Image.open(HERE / "img/port.webp").convert("RGB").resize((cols, rows), Image.BOX)
    still, live = "", [""] * 7
    for r in range(rows):
        t = r / (rows - 1)
        p, q = max(0, (t - .56) / .34), max(0, (t - .72) / .28) ** 1.4
        for c in range(cols):
            a, b = rnd.random(), rnd.random()
            sq = f"M{c * cell} {r * cell}h{cell}v{cell}h-{cell}z"
            if b < q:
                still += f'<path fill="#f3f2ee" d="{sq}"/>'
            elif a < p:
                still += '<path fill="#%02x%02x%02x" d="%s"/>' % (*small.getpixel((c, r)), sq)
            if p > 0 and rnd.random() < .22 * min(1, p * 1.5):
                live[rnd.randrange(7)] += sq
    css = "@keyframes tw{0%,38%{opacity:0}40%,72%{opacity:1}74%,100%{opacity:0}}.t{opacity:0;animation:tw 5.6s step-end infinite}"
    sparks = "".join(f'<path class="t" style="animation-delay:{-i * .8:.1f}s" fill="{"#f3f2ee" if i % 3 else "#1e5a45"}" d="{d}"/>' for i, d in enumerate(live))
    card("work-aksum.svg", "Aksum: an internal knowledge platform, February to September 2026",
         f'{img("port.webp", 0, 0, CW, CH)}<g shape-rendering="crispEdges">{still}{sparks}</g>'
         f'{text(HEDVIG, "What your organisation knows,", 39, 30, 128, "#151513", track=-.8)}{text(HEDVIG, "finally put to work.", 39, 30, 174, "#1e5a45", track=-.8)}{tag("Aksum", "#1e5a45", "#f3f2ee")}', css)


# ── journey ─────────────────────────────────────────────────────────────────────────────────────
def journey():
    W, H, T = 1000, 520, 16
    land = json.loads((HERE / "img/land.json").read_text())
    dots = lambda d: "".join(f"M{x} {y}h0" for x, y in d)
    c = {**land["eu"]["cities"], **land["us"]["cities"]}
    legs = [("stl", "granada", 60), ("granada", "brno", 78), ("brno", "munich", 34), ("munich", "madrid", 50)]
    path, lens = f"M{c['stl'][0]} {c['stl'][1]}", []
    for a, b, bend in legs:
        (x0, y0), (x1, y1) = c[a], c[b]
        d = math.dist(c[a], c[b])
        mx, my = (x0 + x1) / 2 - (y1 - y0) / d * bend, (y0 + y1) / 2 + (x1 - x0) / d * bend
        path += f"Q{mx:.0f} {my:.0f} {x1} {y1}"
        pts = [((1 - t) ** 2 * x0 + 2 * t * (1 - t) * mx + t * t * x1, (1 - t) ** 2 * y0 + 2 * t * (1 - t) * my + t * t * y1) for t in [i / 60 for i in range(61)]]
        lens.append(sum(math.dist(p, q) for p, q in zip(pts, pts[1:])))
    total = sum(lens)
    # travel, then wait a little in every city
    fly = [.20, .15, .09, .14]
    keys, now, done, marks = "0%{offset-distance:0%}", .05, 0, [.05]
    for l, f in zip(lens, fly):
        keys += f"{now * 100:.1f}%{{offset-distance:{done / total * 100:.2f}%}}"
        now += f
        done += l
        keys += f"{now * 100:.1f}%{{offset-distance:{done / total * 100:.2f}%}}"
        marks.append(now)
        now += .06
    keys += "100%{offset-distance:100%}"
    draw = keys.replace("offset-distance:", "stroke-dashoffset:")
    draw = re.sub(r"stroke-dashoffset:([\d.]+)%", lambda m: f"stroke-dashoffset:{1 - float(m[1]) / 100:.4f}", draw)
    info = [("stl", "St. Louis", "an ocean away", 0, -62, "middle"), ("granada", "Granada", "a double degree", 26, 22, "start"),
            ("brno", "Brno", "Erasmus", 16, -40, "start"), ("munich", "Munich", "first job, in C++", 34, 34, "start"), ("madrid", "Madrid", "here, for now", -20, -30, "end")]
    css = f""".go{{offset-path:path("{path}");offset-rotate:0deg;animation:go {T}s ease-in-out infinite both}}@keyframes go{{{keys}}}
.tr{{fill:none;stroke:#7d97ff;stroke-width:5;stroke-linecap:round;stroke-dasharray:1 2;animation:tr {T}s ease-in-out infinite both}}@keyframes tr{{{draw}}}
.r{{fill:none;stroke:#7d97ff;stroke-width:4;opacity:0;animation:r {T}s linear infinite}}
"""
    body = f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="27" fill="{NIGHT}" stroke="#2b3350" stroke-width="2"/><g fill="none" stroke-width="5" stroke-linecap="round"><path stroke="#2b3350" d="{dots(land["us"]["dots"])}{dots(land["eu"]["dots"])}"/></g>'
    body += f'<path d="{path}" fill="none" stroke="#5a6690" stroke-width="3" stroke-dasharray="2 10" stroke-linecap="round"/><path class="tr" pathLength="1" d="{path}"/>'
    for i, (k, city, note, dx, dy, anchor) in enumerate(info):
        x, y = c[k]
        m = marks[i] * 100
        css += f"@keyframes r{i}{{0%,{max(0, m - .1):.1f}%{{transform:scale(.4);opacity:0}}{m:.1f}%{{transform:scale(.4);opacity:1}}{m + 9:.1f}%,100%{{transform:scale(2.6);opacity:0}}}}"
        body += f'<circle class="r" style="transform-origin:{x}px {y}px;animation-name:r{i}" cx="{x}" cy="{y}" r="14"/><circle cx="{x}" cy="{y}" r="8" fill="#fff"/>'
        ty = y + dy
        halo = f'stroke="{NIGHT}" stroke-width="9" stroke-linejoin="round" paint-order="stroke"'
        body += text(SANS, city, 31, x + dx, ty, "#ffffff", anchor, extra=halo) + text(HAND, note, 33, x + dx, ty + 30, "#a9b9ff", anchor, extra=halo)
    body += '<g class="go"><circle r="17" fill="#fff"/><g transform="translate(-13 -13) scale(.26)">' + LOGO.format(c=INK, x=3.85, y=0, s=1) + "</g></g>"
    body += text(SANS, "The long way to Madrid", 34, 34, 62, "#ffffff")
    svg("journey.svg", W, H, "My journey: St. Louis, Granada, Brno, Munich and Madrid", body, css)


# ── buttons ─────────────────────────────────────────────────────────────────────────────────────
def button(name, label, fill, ink):
    _, w = SANS.set(label, 24)
    w = round(w + 56)
    svg(name, w, 56, label, f'<rect x="1" y="1" width="{w - 2}" height="54" rx="27" fill="{fill}" stroke="{ink}" stroke-width="2"/>{text(SANS, label, 24, w / 2, 36.5, ink, "middle")}')


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    hero("hero-light.svg", PAPER, INK, "#ffffff", INK, BLUE, "#e3e3dd")
    hero("hero-dark.svg", BLUE, "#ffffff", "#ffffff", INK, "#ffffff", "#4664d8")
    algoreto(), architecture(), diego(), aksum(), journey()
    for key, label in {"portfolio": "carlosmatac.com", "linkedin": "LinkedIn", "x": "X", "algoreto": "algoreto"}.items():
        first = key == "portfolio"
        button(f"btn-{key}-light.svg", label, INK if first else "#ffffff", "#ffffff" if first else INK)
        button(f"btn-{key}-dark.svg", label, "#ffffff" if first else "#0d1117", INK if first else "#ffffff")
