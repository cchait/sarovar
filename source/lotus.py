#!/usr/bin/python3
"""Draws the terminal's lotus lake, one picture for each part of the day. Run only when changing the art: lotus.py OUTDIR
NAME.ans is the sharp one (octants: eight dots to a character); NAME-plain.ans uses half-blocks, for terminals without them."""
import sys, math, random, unicodedata, cairo
C, R = 44, 18; W, H = 44.0, 45.0             # characters across and down; the same in drawing units (a character is 1 x 2.5 with this theme's line spacing)
BG = (7, 33, 32); CX, LINE = W/2, 31.25
LOOK = dict(  # disc, glow, petal tip, petal base, water light, stars
    dawn=((255, 206, 178), (222, 138, 128), (255, 222, 218), (196, 96, 122), (232, 160, 140), 6),
    day=((255, 240, 206), (120, 190, 176), (255, 232, 232), (212, 112, 138), (150, 214, 196), 0),
    dusk=((250, 170, 112), (206, 104, 82), (255, 208, 196), (176, 74, 102), (236, 150, 104), 5),
    night=((226, 230, 214), (84, 140, 136), (250, 214, 222), (154, 78, 112), (150, 200, 190), 14))
q = lambda c, a=1: (*(v/255 for v in c), a)
def draw(look):
    disc, glow, tip, base, water, _ = LOOK[look]; PW, PH = C*24, R*48        # every dot is 12 x 12 samples
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, PW, PH); g = cairo.Context(s); g.scale(PW/W, PH/H); g.set_source_rgb(*q(BG)[:3]); g.paint()
    g.save(); g.rectangle(0, 0, W, LINE); g.clip(); y0 = 10.4
    r = cairo.RadialGradient(CX, y0, 6, CX, y0, 13); r.add_color_stop_rgba(0, *q(glow, .5)); r.add_color_stop_rgba(.5, *q(glow, .15)); r.add_color_stop_rgba(1, *q(glow, 0)); g.set_source(r); g.paint()
    g.arc(CX, y0, 8.6, 0, 7); g.set_source_rgba(*q(disc, .94)); g.fill(); g.restore()
    def flower(alpha, squash):
        for a, L, w in [(80, 18.5, 2.6), (63, 18.2, 3.2), (46, 17.8, 3.7), (30, 17.8, 4.0), (15, 18.0, 4.1), (0, 18.6, 4.2)]:
            for sg in ((-1, 1) if a else (1,)):
                g.save(); g.translate(CX, LINE); g.scale(1, squash); g.rotate(math.radians(a*sg))
                g.move_to(0, 0); g.curve_to(-w*1.15, -L*.30, -w*1.05, -L*.70, 0, -L); g.curve_to(w*1.05, -L*.70, w*1.15, -L*.30, 0, 0)
                f = cairo.LinearGradient(0, 0, 0, -L); f.add_color_stop_rgba(0, *q([v*.72 for v in base], alpha)); f.add_color_stop_rgba(.35, *q(base, alpha)); f.add_color_stop_rgba(1, *q(tip, alpha)); g.set_source(f); g.fill_preserve(); g.clip_preserve()      # the outline stays inside, so no dark rim outside
                e = cairo.LinearGradient(0, 0, 0, -L); e.add_color_stop_rgba(0, *q([v*.42 for v in base], alpha)); e.add_color_stop_rgba(.6, *q([v*.5 for v in base], alpha)); e.add_color_stop_rgba(.95, *q([(u+v)/2 for u, v in zip(base, tip)], alpha)); g.set_source(e); g.set_line_width(1.15); g.stroke(); g.restore()
    flower(1, 1)
    g.save(); g.rectangle(0, LINE, W, H); g.clip(); g.push_group(); flower(1, -.62); p = g.pop_group()
    f = cairo.LinearGradient(0, LINE, 0, H); f.add_color_stop_rgba(0, 0, 0, 0, .46); f.add_color_stop_rgba(1, 0, 0, 0, .06); g.set_source(p); g.mask(f)
    for y, half, a in [(31.25, 21.5, .9), (33.75, 17, .42), (36.25, 13, .36), (38.75, 9.5, .28), (41.25, 6, .22), (43.75, 3, .16)]:
        f = cairo.LinearGradient(CX-half, 0, CX+half, 0); f.add_color_stop_rgba(0, *q(water, 0)); f.add_color_stop_rgba(.5, *q(water, a)); f.add_color_stop_rgba(1, *q(water, 0)); g.set_source(f); g.rectangle(CX-half, y, half*2, .625); g.fill()
    g.restore(); s.flush(); d, st = s.get_data(), s.get_stride()
    def dot(x, y, w, h): return tuple(sum(d[j*st + i*4 + ch] for j in range(y+1, y+h, 3) for i in range(x+1, x+w, 3)) / (len(range(1, h, 3)) * len(range(1, w, 3))) for ch in (2, 1, 0))
    return [[[dot(c*24 + (k % 2)*12, r*48 + (k//2)*12, 12, 12) for k in range(8)] for c in range(C)] for r in range(R)]
def glyphs():
    """Which character fills which of the eight dots. Shapes that had a character already kept their old one."""
    m = {0: ' ', 255: '█', 0x0F: '▀', 0xF0: '▄', 0x55: '▌', 0xAA: '▐', 0x03: '\U0001FB82', 0xC0: '▂', 0x3F: '\U0001FB85', 0xFC: '▆'}
    for name, bits in {'▘': 0x05, '▝': 0x0A, '▖': 0x50, '▗': 0xA0, '▚': 0xA5, '▞': 0x5A, '▛': 0x5F, '▜': 0xAF, '▙': 0xF5, '▟': 0xFA}.items(): m[bits] = name
    for o in range(0x1CD00, 0x1CDE6): m[sum(1 << (int(x)-1) for x in unicodedata.name(chr(o)).split('-')[1])] = chr(o)
    return m
near = lambda c: max(abs(a-b) for a, b in zip(c, BG)) < 7
mean = lambda l: tuple(sum(v)/len(l) for v in zip(*l))
dist = lambda a, b: sum((p-q)**2 for p, q in zip(a, b))
F = lambda c: '%d;%d;%d' % tuple(round(v) for v in c)
def two(dots, allowed):
    """The best pair of colours and shape for one character."""
    best = None
    for bits in allowed:
        a = [d for k, d in enumerate(dots) if bits >> k & 1]; b = [d for k, d in enumerate(dots) if not bits >> k & 1]
        A, B = mean(a) if a else None, mean(b) if b else None
        if B and near(B): B = BG
        e = sum(dist(x, A) for x in a) + sum(dist(x, B) for x in b)
        if best is None or e < best[0] - 1e-6: best = (e, bits, A, B)
    return best[1:]
def text(p, stars, shapes):
    rng = random.Random(7); sky = {(rng.randrange(1, 9), x): rng.choice('··∙+') for x in rng.sample([*range(1, 9), *range(35, 43)], stars)}; out = []
    order = sorted(shapes, key=lambda b: (bin(b).count('1') > 4, b))
    for r, row in enumerate(p):
        s, last = '', None
        for c, dots in enumerate(row):
            if all(near(d) for d in dots): code, ch = ('0;38;2;150;176;168', sky[r, c]) if (r, c) in sky else ('0', ' ')
            else:
                bits, A, B = two(dots, order)
                if A is not None and near(A) and 255 ^ bits in shapes: bits, A, B = 255 ^ bits, B, BG
                code = f'0;38;2;{F(A or B)}' + ('' if B is None or B == BG else f';48;2;{F(B)}'); ch = shapes[bits]
                if A is None: code = f'0;48;2;{F(B)}'
            s += ('' if code == last else f'\x1b[{code}m') + ch; last = code
        out.append(s + '\x1b[0m')
    return '\n'.join(out) + '\n'
sharp = glyphs(); assert len(sharp) >= 240, len(sharp)
for k in LOOK:
    p = draw(k)
    open(f'{sys.argv[1]}/{k}.ans', 'w', encoding='utf-8').write(text(p, LOOK[k][5], sharp)); open(f'{sys.argv[1]}/{k}-plain.ans', 'w', encoding='utf-8').write(text(p, LOOK[k][5], {0: ' ', 0x0F: '▀', 0xF0: '▄', 255: '█'}))
