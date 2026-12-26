"""Draws the arcade profile. Python standard library only.

python arcade/build.py          rebuild every picture
python arcade/build.py live     only the pictures that show live GitHub numbers
"""
import base64, html, json, os, random, re, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'assets')
USER = 'MrMazen101'
# One colour in fixed shades
BG, PANEL, LINE = '#06101e', '#0b1c33', '#1b4068'
MAIN, SOFT, DEEP = '#38bdf2', '#9fe0fb', '#1f7fb8'
TEXT, DIM = '#eefaff', '#9dbdd6'
MONO = "Consolas,Menlo,'DejaVu Sans Mono','Liberation Mono',monospace"

# 5x7 pixel letters, one row per number, highest bit on the left
GLYPHS = {}
for line in '''A 14 17 17 31 17 17 17|B 30 17 17 30 17 17 30|C 14 17 16 16 16 17 14|D 30 17 17 17 17 17 30|E 31 16 16 30 16 16 31
F 31 16 16 30 16 16 16|G 14 17 16 23 17 17 15|H 17 17 17 31 17 17 17|I 14 4 4 4 4 4 14|J 7 2 2 2 2 18 12|K 17 18 20 24 20 18 17
L 16 16 16 16 16 16 31|M 17 27 21 21 17 17 17|N 17 25 21 19 17 17 17|O 14 17 17 17 17 17 14|P 30 17 17 30 16 16 16|Q 14 17 17 17 21 18 13
R 30 17 17 30 20 18 17|S 15 16 16 14 1 1 30|T 31 4 4 4 4 4 4|U 17 17 17 17 17 17 14|V 17 17 17 17 17 10 4|W 17 17 17 21 21 27 17
X 17 17 10 4 10 17 17|Y 17 17 10 4 4 4 4|Z 31 1 2 4 8 16 31|0 14 17 17 17 17 17 14|1 4 12 4 4 4 4 14|2 14 17 1 6 8 16 31
3 31 2 4 2 1 17 14|4 2 6 10 18 31 2 2|5 31 16 30 1 1 17 14|6 6 8 16 30 17 17 14|7 31 1 2 4 8 8 8|8 14 17 17 14 17 17 14|9 14 17 17 15 1 2 12
. 0 0 0 0 0 12 12|, 0 0 0 0 12 4 8|: 0 12 12 0 12 12 0|- 0 0 0 31 0 0 0|+ 0 4 4 31 4 4 0|! 4 4 4 4 4 0 4|? 14 17 1 2 4 0 4
/ 1 1 2 4 8 16 16|% 24 25 2 4 8 19 3|# 10 10 31 10 31 10 10|> 8 4 2 1 2 4 8|< 2 4 8 16 8 4 2|@ 14 17 23 21 23 16 14|& 12 18 20 8 21 18 13|= 0 0 31 0 31 0 0|_ 0 0 0 0 0 0 31'''.replace('\n', '|').split('|'):
    k, *rows = line.split()
    GLYPHS[k] = [int(r) for r in rows]


def width(text, size):
    return (len(text) * 6 - 1) * size


def px(text, x, y, size, fill, anchor='start', extra='', gap=0):
    """Pixel text as one path. (x, y) is the top left, top middle or top right."""
    x -= {'start': 0, 'middle': width(text, size) / 2, 'end': width(text, size)}[anchor]
    d = []
    for i, ch in enumerate(text.upper()):
        for r, bits in enumerate(GLYPHS.get(ch, [0] * 7)):
            c = 0
            while c < 5:
                n = 0
                while c + n < 5 and bits >> (4 - c - n) & 1 and (not gap or n < 1):
                    n += 1
                if n:
                    a, b = x + (i * 6 + c) * size, y + r * size
                    d.append(f'M{a:g} {b:g}h{n * size - gap:g}v{size - gap:g}h-{n * size - gap:g}z')
                c += max(n, 1)
    return f'<path d="{"".join(d)}" fill="{fill}" {"" if gap else "shape-rendering=" + chr(34) + "crispEdges" + chr(34)} {extra}/>'


def t(text, x, y, size=20, fill=TEXT, anchor='start', extra=''):
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{html.escape(text)}</text>'


def cells(grid, x, y, s):
    """Rows of colours (None = empty) drawn as one path per colour."""
    by = {}
    for r, row in enumerate(grid):
        c = 0
        while c < len(row):
            n = 1
            while c + n < len(row) and row[c + n] == row[c]:
                n += 1
            if row[c]:
                by.setdefault(row[c], []).append(f'M{x + c * s:g} {y + r * s:g}h{n * s:g}v{s:g}h-{n * s:g}z')
            c += n
    return ''.join(f'<path fill="{k}" d="{"".join(v)}"/>' for k, v in by.items())


def sprite(art, colours, x, y, s):
    return '<g shape-rendering="crispEdges">' + cells([[colours.get(c) for c in row] for row in art.split('/')], x, y, s) + '</g>'


TANK = '......cc....../......cc....../......cc....../....pppppp..../.gg.pwwwwp.gg./.ggppwwwwppgg./.ggpppppppppg./.gg.pppppp.gg./.gg........gg.'
TANK = TANK.replace('.ggpppppppppg.', '.ggppppppppgg.')
TANK_C = {'c': TEXT, 'p': MAIN, 'w': TEXT, 'g': DEEP}
COIN = '..yyyy../.yywwyy./yywyywyy/yywyyoyy/yywyyoyy/yyyooyyy/.yyyyyy./..oooo..'
COIN_C = {'y': MAIN, 'w': TEXT, 'o': DEEP}


TINT = '<filter id="tint" color-interpolation-filters="sRGB"><feColorMatrix type="saturate" values="0"/><feComponentTransfer><feFuncR type="table" tableValues=".02 .08 .22 .62 .93"/><feFuncG type="table" tableValues=".06 .27 .66 .88 .98"/><feFuncB type="table" tableValues=".12 .46 .9 .98 1"/></feComponentTransfer></filter>'


def svg(name, w, h, body, css='', label='', frame=MAIN, defs=''):
    s = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" font-family="{MONO}"><title>{html.escape(label)}</title><style>.blink{{animation:blink 1.2s steps(1) infinite}}@keyframes blink{{50%{{opacity:0}}}}{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style><defs><pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><path d="M0 0H4" stroke="#000" stroke-opacity=".17" stroke-width="2"/></pattern><clipPath id="box"><rect width="{w}" height="{h}" rx="16"/></clipPath>{defs}</defs><g clip-path="url(#box)"><rect width="{w}" height="{h}" fill="{BG}"/>{body}<rect width="{w}" height="{h}" fill="url(#scan)" pointer-events="none"/></g><rect x="2" y="2" width="{w - 4}" height="{h - 4}" rx="15" fill="none" stroke="{frame}" stroke-width="3"/></svg>'''
    with open(os.path.join(OUT, name), 'w', encoding='utf8', newline='\n') as f:
        f.write(s)
    print(name, len(s) // 1024, 'KB')


def stars(w, h, n, seed):
    r = random.Random(seed)
    out = []
    for i in range(n):
        s = r.choice((2, 2, 3))
        tw = f'style="animation:tw {r.uniform(1.6, 4):.1f}s {r.uniform(0, 3):.1f}s infinite"' if i % 3 == 0 else ''
        out.append(f'<rect x="{r.randrange(w)}" y="{r.randrange(h)}" width="{s}" height="{s}" fill="{r.choice(("#fff", MAIN, MAIN, MAIN))}" opacity="{r.uniform(.35, .9):.2f}" {tw}/>')
    return ''.join(out)


TW = '@keyframes tw{50%{opacity:.1}}'


def header(d):
    W, H, F = 900, 470, 340
    face = json.load(open(os.path.join(HERE, 'face.json')))
    s, fx, fy, pw, ph = 3, 44, 78, 288, 360
    b = [stars(W, F, 70, 7)]
    # neon floor
    b.append(f'<rect y="{F}" width="{W}" height="{H - F}" fill="#081a30"/><g stroke="{DEEP}" stroke-width="2" opacity=".75">')
    b += [f'<path d="M{450 + i * 34} {F}L{450 + i * 190} {H}"/>' for i in range(-14, 15)]
    b.append('</g><g fill="' + DEEP + '">' + ''.join(f'<rect class="fl" y="{F}" width="{W}" height="2.5" style="animation-delay:-{i * .5}s"/>' for i in range(8)))
    b.append(f'</g><rect y="{F - 2}" width="{W}" height="4" fill="{MAIN}"/>')
    # score line
    b.append(px('1UP', 44, 24, 3, MAIN, extra='class="blink"') + px(f'{d["total"]:06d}', 112, 24, 3, TEXT))
    b.append(px('PLAYER SELECT', 450, 24, 3, MAIN, 'middle') + px('CREDIT 01', 856, 24, 3, TEXT, 'end'))
    # portrait
    b.append(f'<rect x="{fx - 8}" y="{fy - 8}" width="{pw + 16}" height="{ph + 16}" fill="{BG}" stroke="{MAIN}" stroke-width="4"/><rect x="{fx}" y="{fy}" width="{pw}" height="{ph}" fill="#0d2c4d"/>')
    b.append(f'<g class="face"><g shape-rendering="crispEdges">{cells(face, fx, fy, s)}</g></g><rect x="{fx}" y="{fy}" width="{pw}" height="{ph}" fill="url(#led)"/><rect class="beam" x="{fx}" y="{fy}" width="{pw}" height="5" fill="{MAIN}" opacity="0"/>')
    for ax, ay, dx, dy in ((fx - 14, fy - 14, 1, 1), (fx + pw + 14, fy - 14, -1, 1), (fx - 14, fy + ph + 14, 1, -1), (fx + pw + 14, fy + ph + 14, -1, -1)):
        b.append(f'<path class="sel" d="M{ax + 34 * dx} {ay}H{ax}V{ay + 34 * dy}" fill="none" stroke="{MAIN}" stroke-width="6"/>')
    # face detection overlay
    at = lambda X, Y: (fx + pw - (X - 90) * .36, fy + Y * .36)
    pts = [at(*q) for q in ((372, 462), (547, 462), (450, 560), (388, 655), (518, 650), (440, 787))]
    (x1, y0), (x0, y1) = at(222, 45), at(757, 800)
    mesh = ''.join(f'M{pts[i][0]:.0f} {pts[i][1]:.0f}L{pts[j][0]:.0f} {pts[j][1]:.0f}' for i, j in ((0, 1), (0, 2), (1, 2), (2, 3), (2, 4), (3, 4), (3, 5), (4, 5)))
    b.append(f'<g class="cv" opacity="0"><path d="{mesh}" stroke="{TEXT}" stroke-width="1.5" opacity=".7"/>' + ''.join(f'<rect x="{X - 4:.0f}" y="{Y - 4:.0f}" width="8" height="8" fill="{TEXT}"/>' for X, Y in pts))
    b.append(f'<rect x="{x0:.0f}" y="{y0:.0f}" width="{x1 - x0:.0f}" height="{y1 - y0:.0f}" fill="none" stroke="{TEXT}" stroke-width="3"/><rect x="{fx}" y="{fy + ph - 30}" width="{pw}" height="30" fill="{TEXT}"/>' + px('PLAYER DETECTED', fx + pw / 2, fy + ph - 23, 2.3, BG, 'middle') + '</g>')
    # name
    x = 392
    b.append(px('PLAYER 1', x, 88, 3, MAIN))
    b.append(px('MAZEN', x + 5, 129, 15.6, '#0f3f66', gap=2.4) + px('MAZEN', x, 124, 15.6, 'url(#neon)', gap=2.4))
    b.append(px('YEHIA ZAKI', x, 252, 4.4, TEXT))
    b.append(f'<rect x="{x}" y="300" width="464" height="76" fill="{BG}" stroke="{MAIN}" stroke-width="3"/>')
    b.append(px('AI & MACHINE LEARNING ENGINEER', x + 232, 313, 2.45, MAIN, 'middle') + px('VISION - NLP - DATA - MLOPS', x + 232, 346, 2.4, MAIN, 'middle'))
    b.append(f'<g class="blink"><rect x="{x + 92}" y="404" width="280" height="42" fill="{BG}" rx="4"/>{px("PRESS START", x + 232, 414, 3.4, MAIN, "middle")}</g>')
    css = TW + '''.fl{animation:fl 4s cubic-bezier(.6,0,.95,.6) infinite}@keyframes fl{from{transform:translateY(0)}to{transform:translateY(130px)}}
.face{animation:in 1.6s steps(30) 1,gl 8s steps(1) 2s infinite}@keyframes in{from{clip-path:inset(0 0 100% 0)}to{clip-path:inset(0 0 0 0)}}
@keyframes gl{0%{transform:none}96%{transform:translate(6px,0)}97%{transform:translate(-5px,0)}98%{transform:translate(3px,0)}99%{transform:none}}
.beam{animation:beam 1.6s linear 1}@keyframes beam{from{opacity:1;transform:translateY(0)}to{opacity:1;transform:translateY(355px)}}
.cv{animation:cv 7s steps(1) 1.8s infinite}@keyframes cv{0%{opacity:1}3%{opacity:0}6%{opacity:1}50%,to{opacity:0}}
.sel{animation:sel 1s steps(2) infinite}@keyframes sel{to{opacity:.25}}'''
    defs = f'<pattern id="led" width="{s}" height="{s}" patternUnits="userSpaceOnUse" x="{fx}" y="{fy}"><path d="M0 {s}H{s}V0" fill="none" stroke="{BG}" stroke-opacity=".3" stroke-width=".8"/></pattern><linearGradient id="neon" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{TEXT}"/><stop offset=".5" stop-color="{SOFT}"/><stop offset="1" stop-color="{MAIN}"/></linearGradient>'
    svg('header.svg', W, H, ''.join(b), css, 'Mazen Yehia Zaki, Machine Learning Engineer', MAIN, defs)


def bar(title, w, colour, right=''):
    return f'<rect width="{w}" height="62" fill="{PANEL}"/><rect y="60" width="{w}" height="3" fill="{colour}"/>' + px(title, 32, 20, 3.4, colour) + (px(right, w - 32, 23, 2.6, DIM, 'end') if right else '')


def brain():
    """A small neural network that runs four examples taken from real projects."""
    W, H, T, P = 900, 452, 12, 3
    jobs = [('CELL IMAGES', 'FIND CELLS'), ('NEWS TEXT', 'SORT TOPICS'), ('CARD PAYMENTS', 'CATCH FRAUD'), ('PLANT SENSORS', 'SPOT ATTACKS')]
    xs, ns = (262, 356, 450, 544, 638), (4, 6, 7, 6, 4)
    pos = [[(x, 214 + (i - (n - 1) / 2) * (66 if n == 4 else 38)) for i in range(n)] for x, n in zip(xs, ns)]
    r = random.Random(12)
    wire = lambda pairs: ''.join(f'M{a[0]:g} {a[1]:g}L{c[0]:g} {c[1]:g}' for a, c in pairs)
    node = lambda q, z, c: f'<rect x="{q[0] - z / 2:g}" y="{q[1] - z / 2:g}" width="{z}" height="{z}" fill="{c}"/>'
    pc = lambda v: f'{100 * v / T:.2f}%'
    b = [f'<path d="{wire([(a, c) for k in range(4) for a in pos[k] for c in pos[k + 1]])}" stroke="{LINE}" stroke-width="1.3"/>']
    css = ['.go{stroke-dasharray:9 7;animation:go .5s linear infinite}@keyframes go{to{stroke-dashoffset:-16}}']

    def lit(name, start, end, body, on):
        css.append(f'.{name}{{animation:{name} {T}s steps(1) infinite}}@keyframes {name}{{0%{{opacity:0}}{pc(start)}{{opacity:1}}{pc(end)},to{{opacity:0}}}}')
        return f'<g class="{name}" opacity="{int(on)}">{body}</g>'

    top = []
    for p, (q, a) in enumerate(jobs):
        on = [[p]] + [sorted(r.sample(range(n), 3)) for n in ns[1:4]] + [[p]]
        t0, t1 = p * P + .1, (p + 1) * P - .1
        yi, yo = pos[0][p][1], pos[4][p][1]
        b.append(px(q, 240, yi - 8, 2.4, DIM, 'end') + px(a, 662, yo - 8, 2.4, DIM))
        for k in range(4):
            pairs = [(pos[k][i], pos[k + 1][j]) for i in on[k] for j in on[k + 1]]
            b.append(lit(f'e{p}{k}', t0 + k * .35, t1, f'<path class="go" d="{wire(pairs)}" stroke="{MAIN}" stroke-width="3"/>', p == 0))
        for k in range(5):
            body = ''.join(node(pos[k][i], 24, MAIN) + node(pos[k][i], 14, TEXT) for i in on[k])
            if k == 0:
                body += px(q, 240, yi - 8, 2.4, TEXT, 'end')
            if k == 4:
                w = width(a, 2.4)
                body += f'<rect x="654" y="{yo - 16:g}" width="{w + 16:g}" height="33" fill="{MAIN}"/>' + px(a, 662, yo - 8, 2.4, BG)
            top.append(lit(f'n{p}{k}', t0 + max(k * .35 - .05, 0), t1, body, p == 0))
    b += [node(q, 24, DEEP) + node(q, 14, BG) for col in pos for q in col] + top
    # the way a model travels from data to production
    steps = ('DATA', 'TRAIN', 'TEST', 'DEPLOY', 'RETRAIN')
    b.append(f'<path d="M32 395H868" stroke="{LINE}" stroke-width="4"/>')
    for i, n in enumerate(steps):
        x = 32 + i * 171.5
        b.append(f'<rect x="{x:g}" y="374" width="150" height="42" fill="{PANEL}" stroke="{DEEP}" stroke-width="3"/>' + px(n, x + 75, 387, 2.5, DIM, 'middle'))
        b.append(lit(f'p{i}', i * T / 5, (i + 1) * T / 5, f'<rect x="{x:g}" y="374" width="150" height="42" fill="{MAIN}"/>' + px(n, x + 75, 387, 2.5, BG, 'middle'), i == 0))
    svg('brain.svg', W, H, bar('AI CORE', W, MAIN, 'NEURAL NETWORK ONLINE') + ''.join(b), ''.join(css), 'A neural network running examples from my projects')


def sheet(d):
    W = 900
    rows = [('CLASS', 'AI and Machine Learning Engineer', MAIN), ('GUILD', 'Elevvo, ML engineering intern', TEXT), None,
            ('MAIN SKILLS', 'computer vision, NLP, tabular ML', MAIN), ('DATA', 'cleaning, dashboards, SHAP, LIME', MAIN), ('MLOPS', 'FastAPI, Docker, MLflow, retraining', MAIN), ('WEAPONS', 'Python, C++, C#, JavaScript', MAIN), None,
            ('SIDE QUESTS', 'Unity games, augmented reality, drones', MAIN), ('SAVE FILES', f'{d["repos"]} public repos', MAIN), ('LAST 12 MONTHS', f'{d["total"]} contributions', MAIN)]
    b, y = [bar('CHARACTER SHEET', W, MAIN, 'MAZEN@ARCADE')], 104
    n = 0
    for r in rows:
        if r is None:
            y += 14
            continue
        k, v, c = r
        a, z = 32 + 26 + width(k, 2.4) + 14, W - 32 - len(v) * 12.1 - 14
        b.append(f'<g class="row" style="animation-delay:{n * .13:.2f}s">' + px('>', 32, y - 15, 2.4, MAIN) + px(k, 58, y - 15, 2.4, MAIN) + f'<path d="M{a:g} {y - 3}H{z:g}" stroke="#2c5a86" stroke-width="3" stroke-dasharray="3 8"/>' + t(v, W - 32, y, 22, TEXT, 'end', 'font-weight="700"') + '</g>')
        y += 36
        n += 1
    svg('sheet.svg', W, y + 2, ''.join(b), '.row{animation:row .4s steps(4) both}@keyframes row{from{opacity:0;transform:translateX(-30px)}}', 'Character sheet', MAIN)


def scores():
    W = 900
    rows = [('1ST', 'MNIST DIGITS', '96.7%', 'of new handwritten digits read correctly', MAIN), ('2ND', 'CARD FRAUD', '97%', 'of its alarms are real fraud, catching 74% of all fraud', MAIN),
            ('3RD', 'BLOOD CELLS', '0.88', 'mAP@50 finding white blood cells with YOLOv8', MAIN), ('4TH', 'BIKE TRIPS', '183K', 'trips cleaned, analysed and put in a dashboard', MAIN)]
    b, y = [bar('HIGH SCORES', W, MAIN, 'MEASURED RESULTS')], 90
    for i, (p, n, v, s, c) in enumerate(rows):
        b.append(f'<g class="hs" style="animation-delay:{i * .5}s">' + px(p, 32, y, 3.4, c) + px(n, 130, y, 3.4, TEXT) + px(v, W - 32, y - 2, 5, c, 'end') + '</g>' + t(s, 130, y + 50, 20, DIM))
        y += 82
    svg('scores.svg', W, y + 2, ''.join(b), '.hs{animation:hs 4s steps(1) infinite}@keyframes hs{0%{opacity:1}4%{opacity:.35}8%{opacity:1}}', 'High scores', MAIN)


def game(d):
    """The contribution graph as an arcade stage: the tank clears one week per shot."""
    W, H, S, X, Y = 900, 372, 16, 26, 108
    weeks = d['weeks']
    X = (W - len(weeks) * S) / 2
    col = {1: DEEP, 2: MAIN, 3: SOFT, 4: TEXT}
    hit = [i for i, w in enumerate(weeks) if any(l for l, _ in w if l)]
    step = min(.8, 26 / max(len(hit), 1))
    T = 1.5 + step * len(hit) + 4
    pc = lambda s: f'{100 * s / T:.2f}%'
    css, b, path, score = [TW], [stars(W, 300, 40, 3)], [], []
    ty = H - 62
    cx0 = X + hit[0] * S + 7 if hit else 450
    path.append(f'0%{{transform:translateX({cx0:g}px)}}')
    run = 0
    for n, i in enumerate(hit):
        a = 1.5 + n * step
        cx = X + i * S + 7
        path.append(f'{pc(a - step * .35)},{pc(a + step * .3)}{{transform:translateX({cx:g}px)}}')
        low = max(r for r, (l, _) in enumerate(weeks[i]) if l)
        css.append(f'@keyframes s{n}{{0%,{pc(a)}{{opacity:0;transform:scaleY(0)}}{pc(a + .01)}{{opacity:1;transform:scaleY(1)}}{pc(a + .22)}{{opacity:1;transform:scaleY(1)}}{pc(a + .3)},to{{opacity:0;transform:scaleY(1)}}}}@keyframes k{n}{{0%,{pc(a + .1)}{{opacity:1;transform:scale(1)}}{pc(a + .18)}{{opacity:1;transform:scale(1.5)}}{pc(a + .34)},{pc(T - .6)}{{opacity:0;transform:scale(.2)}}to{{opacity:1;transform:scale(1)}}}}')
        b.append(f'<rect x="{cx - 2:g}" y="{Y - 8}" width="4" height="{ty - Y + 4}" fill="{TEXT}" opacity="0" style="transform-origin:{cx:g}px {ty}px;animation:s{n} {T:g}s linear infinite"/>')
        score.append((0 if n == 0 else 1.5 + (n - 1) * step + .2, a + .2, run))
        run += sum(c for _, c in weeks[i])
    path.append(f'to{{transform:translateX({cx0:g}px)}}')
    css.append('@keyframes mv{' + ''.join(path) + '}')
    for i, w in enumerate(weeks):
        body = ''
        for r, (l, _) in enumerate(w):
            x, y = X + i * S, Y + r * S
            if l:
                body += f'<path d="M{x + 2:g} {y}h10v3h2v7h-2v4h-3v-3h-4v3h-3v-4h-2v-7h2z" fill="{col[l]}"/><path d="M{x + 4:g} {y + 4}h2v3h-2zM{x + 8:g} {y + 4}h2v3h-2z" fill="{BG}"/>'
            elif l == 0:
                b.append(f'<rect x="{x + 5:g}" y="{y + 5}" width="3" height="3" fill="#1d3f63"/>')
        if body:
            b.append(f'<g shape-rendering="crispEdges" style="transform-origin:{X + i * S + 7:g}px {Y + 56}px;animation:k{hit.index(i)} {T:g}s linear infinite">{body}</g>')
    # score that counts real contributions
    end = 1.5 + (len(hit) - 1) * step + .2
    for n, (a, z, v) in enumerate(score):
        css.append(f'@keyframes c{n}{{0%{{opacity:{int(n == 0)}}}{"" if n == 0 else pc(a) + "{opacity:1}"}{pc(z)},to{{opacity:0}}}}')
        b.append(px(f'{v:04d}', 142, 76, 2.8, TEXT, extra=f'opacity="0" style="animation:c{n} {T:g}s steps(1) infinite"'))
    css.append(f'.end{{animation:end {T:g}s steps(1) infinite}}@keyframes end{{0%{{opacity:0}}{pc(end)}{{opacity:1}}to{{opacity:1}}}}.clr{{animation:clr {T:g}s steps(1) infinite}}@keyframes clr{{0%{{opacity:0}}{pc(end + .5)}{{opacity:1}}{pc(T - .7)},to{{opacity:0}}}}')
    b.append(px('SCORE', 32, 76, 2.8, MAIN) + px(f'{run:04d}', 142, 76, 2.8, TEXT, extra='class="end"'))
    b.append(px('1 HIT = 1 WEEK CLEARED', W - 32, 77, 2.4, DIM, 'end'))
    b.append(f'<g class="clr" opacity="0"><rect x="230" y="{Y + 8}" width="440" height="92" fill="{BG}" stroke="{MAIN}" stroke-width="3"/>' + px('STAGE CLEAR!', 450, Y + 24, 4.4, MAIN, 'middle') + px(f'{run} CONTRIBUTIONS', 450, Y + 69, 2.8, TEXT, 'middle') + '</g>')
    b.append(f'<rect y="{H - 24}" width="{W}" height="3" fill="{MAIN}"/>')
    b.append(f'<g style="transform:translateX({cx0:g}px);animation:mv {T:g}s linear infinite">' + sprite(TANK, TANK_C, -21, ty, 3) + '</g>')
    svg('game.svg', W, H, bar('STAGE 1: MY CONTRIBUTIONS', W, MAIN, 'LAST 12 MONTHS') + ''.join(b), ''.join(css), f'{run} contributions in the last 12 months, drawn as an arcade game', MAIN)


GAMES = [('fraud', 'CARD FRAUD', 'Catches 74% of fraud. 97% of', 'its alarms are real.', 'MACHINE LEARNING', MAIN),
         ('churn', 'BANK CHURN API', 'FastAPI, MLflow and Docker,', 'with safe retraining.', 'MLOPS', MAIN),
         ('blood', 'BLOOD CELLS', 'YOLOv8 and ResNet18 on', 'microscope images.', 'COMPUTER VISION', MAIN),
         ('news', 'NEWS TOPICS', 'RNN and LSTM in PyTorch', 'against word counts.', 'NLP', MAIN),
         ('segments', 'CUSTOMER GROUPS', 'PCA and a Gaussian', 'mixture model.', 'DATA SCIENCE', MAIN),
         ('tank', 'NEON TANK ARENA', 'An arcade shooter in C++', 'and OpenGL.', 'GAME DEV', MAIN)]


def cards():
    for i, (k, n, a, b2, tag, c) in enumerate(GAMES):
        im = base64.b64encode(open(os.path.join(HERE, 'shots', k + '.jpg'), 'rb').read()).decode()
        b = f'<rect width="440" height="428" fill="{PANEL}"/>' + ''.join(f'<rect x="{150 + j * 24}" y="10" width="12" height="16" fill="{LINE}"/>' for j in range(6))
        b += f'<rect x="20" y="36" width="400" height="233" fill="{BG}"/><image filter="url(#tint)" x="24" y="40" width="392" height="225" preserveAspectRatio="xMidYMid slice" href="data:image/jpeg;base64,{im}"/><rect class="sh" x="24" y="40" width="392" height="26" fill="{c}" opacity="0"/><rect x="22" y="38" width="396" height="229" fill="none" stroke="{c}" stroke-width="4"/>'
        w = width(tag, 2) + 20
        b += f'<rect x="{416 - w:g}" y="243" width="{w:g}" height="24" fill="{c}"/>' + px(tag, 426 - w, 248, 2, BG)
        b += px(n, 24, 288, 3.4, TEXT) + t(a, 24, 340, 21, DIM) + t(b2, 24, 366, 21, DIM)
        b += f'<g class="blink" style="animation-delay:{i * .2:.1f}s">' + px('> PLAY', 24, 390, 3, c) + '</g>' + px(f'GAME {i + 1:02d}', 416, 392, 2.4, '#7fa5c4', 'end')
        svg(f'game-{k}.svg', 440, 428, b, f'.sh{{animation:sh 4s {i * .4:.1f}s linear infinite}}@keyframes sh{{0%{{opacity:.35;transform:translateY(0)}}45%{{opacity:.2;transform:translateY(199px)}}46%,to{{opacity:0;transform:translateY(199px)}}}}', n.title(), c, TINT)


def strips():
    b = stars(900, 84, 26, 5) + f'<g class="l">{px(">>>", 60, 28, 4.2, MAIN)}</g><g class="r">{px("<<<", 840, 28, 4.2, MAIN, "end")}</g>' + px('SELECT YOUR GAME', 450, 26, 5, MAIN, 'middle')
    svg('select.svg', 900, 84, b, TW + '.l{animation:l 1s steps(3) infinite}@keyframes l{to{transform:translateX(24px)}}.r{animation:r 1s steps(3) infinite}@keyframes r{to{transform:translateX(-24px)}}', 'Select your game', MAIN)
    for k, n, c, dark in (('linkedin', 'LINKEDIN', MAIN, DEEP), ('email', 'EMAIL', MAIN, DEEP), ('discord', 'DISCORD', MAIN, DEEP), ('projects', 'PROJECTS', MAIN, DEEP)):
        b = f'<rect width="220" height="150" fill="{PANEL}"/><ellipse cx="110" cy="78" rx="58" ry="28" fill="#05030f"/><ellipse cx="110" cy="70" rx="52" ry="25" fill="{dark}"/><g class="push"><rect x="58" y="46" width="104" height="22" fill="{dark}"/><ellipse cx="110" cy="46" rx="52" ry="25" fill="{c}"/><ellipse cx="96" cy="39" rx="24" ry="8" fill="#fff" opacity=".45"/></g>' + px(n, 110, 104 if k == 'discord' else 116, 3, TEXT, 'middle') + (px('MR_MAZENN1', 110, 129, 1.8, DIM, 'middle') if k == 'discord' else '')
        svg(f'btn-{k}.svg', 220, 150, b, '.push{animation:p 3s infinite}@keyframes p{0%,80%,to{transform:none}88%{transform:translateY(13px)}}', n.title(), c)
    b = stars(900, 210, 50, 11) + px('CONTINUE?', 420, 44, 7, TEXT, 'middle')
    css = TW + '.coin{animation:co 1.6s cubic-bezier(.3,0,.7,1) infinite}@keyframes co{0%,to{transform:none}50%{transform:translateY(-16px)}}'
    for i in range(10):
        a, z = i * 10, i * 10 + 10
        css += f'@keyframes n{i}{{0%{{opacity:{int(i == 0)}}}' + (f'{a}%{{opacity:1}}' if i else '') + (f'{z}%,to{{opacity:0}}' if i < 9 else 'to{opacity:1}') + '}'
        b += px(str(9 - i), 690, 34, 10, TEXT, 'middle', f'opacity="{int(i == 0)}" style="animation:n{i} 10s steps(1) infinite"')
    b += f'<g class="coin">{sprite(COIN, COIN_C, 150, 140, 5)}</g>' + px('INSERT COIN TO SEE ALL PROJECTS', 218, 148, 3, MAIN, extra='class="blink"')
    svg('continue.svg', 900, 210, b, css, 'Continue? See all projects', MAIN)


def skills():
    s = open(os.path.join(HERE, 'skills-source.svg'), encoding='utf8').read()
    s = s.replace('fill="#141321"', f'fill="{BG}"').replace('#2c2844', LINE).replace('#d5d3e6', TEXT).replace('Game Development, Desktop &amp; Robotics', 'Game dev &amp; robotics')
    s = re.sub(r'<text x="48" y="58"[^>]*>[^<]*</text><path[^>]*/>', '', s)
    s = re.sub(r'<text x="(\d+)" y="(\d+)" font-size="21"[^>]*>([^<]*)</text>', lambda m: px(html.unescape(m[3]), int(m[1]), int(m[2]) - 18, 2.8, MAIN), s)
    s = re.sub(r'fill="#(?:a9fef7|f8d847|fe428e|b7a6ff)"', f'fill="{SOFT}"', s)
    # icons: the panel and the lettering stay outside the filter
    s = re.sub(r'(<rect width="1000" height="870"[^>]*/>)(.*)</svg>\s*$', lambda m: m[1] + '<defs>' + TINT + '</defs><g filter="url(#tint)">' + re.sub(r'<text[^>]*>[^<]*</text>|<path d="M[^"]*" fill="' + MAIN + '"[^>]*/>', '', m[2]) + '</g>' + ''.join(re.findall(r'<text[^>]*>[^<]*</text>|<path d="M[^"]*" fill="' + MAIN + '"[^>]*/>', m[2])) + '</svg>', s, flags=re.S)
    head = bar('POWER-UPS', 1000, MAIN, 'COLLECTED SO FAR')
    s = re.sub(r'(<rect width="1000" height="870"[^>]*/>)', lambda m: m[1] + '<clipPath id="k"><rect width="1000" height="870" rx="18"/></clipPath><g clip-path="url(#k)">' + head + '</g>', s, count=1)
    s = s[:s.rindex('</svg>')] + f'<rect x="2" y="2" width="996" height="866" rx="16" fill="none" stroke="{MAIN}" stroke-width="3"/></svg>'
    open(os.path.join(OUT, 'skills.svg'), 'w', encoding='utf8', newline='\n').write(s)
    print('skills.svg', len(s) // 1024, 'KB')


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'profile-arcade'}), timeout=40).read().decode()


def live():
    page = get(f'https://github.com/users/{USER}/contributions')
    tips = {k: int(n.replace(',', '')) if n != 'No' else 0 for k, n in re.findall(r'for="(contribution-day-component-\d+-\d+)"[^>]*>\s*(No|[\d,]+) contribution', page)}
    weeks = {}
    for tag in re.findall(r'<td[^>]*data-date[^>]*>', page):
        g = lambda a: re.search(a + r'="([^"]*)"', tag)[1]
        r, c = map(int, g('id').rsplit('-', 2)[1:])
        weeks.setdefault(c, [(None, 0)] * 7)[r] = (int(g('data-level')), tips.get(g('id'), 0))
    total = int(re.search(r'([\d,]+)\s+contributions?\s+in', page)[1].replace(',', ''))
    if len(weeks) < 50 or not total:
        sys.exit('GitHub sent an unexpected page, so the old pictures stay')
    repos = [r for r in json.loads(get(f'https://api.github.com/users/{USER}/repos?per_page=100')) if not r['fork']]
    return dict(weeks=[weeks[c] for c in sorted(weeks)], total=total, repos=len(repos))


if __name__ == '__main__':
    d = live()
    print('contributions', d['total'], 'counted', sum(c for w in d['weeks'] for _, c in w), 'repos', d['repos'])
    header(d), sheet(d), game(d)
    if 'live' not in sys.argv:
        brain(), scores(), cards(), strips(), skills()
