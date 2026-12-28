#!/usr/bin/python3
"""Draws the Sarovar pointer set: deep teal enamel with a copper edge. Writes Xcursor files directly."""
import cairo, math, os, struct, shutil, sys
D = os.path.expanduser('~') + '/.icons/Sarovar-Cursors'
SIZES = (24, 28, 32, 40, 48, 64, 96); G = 32          # drawings use a 32-unit grid; 24 nominal = 32px canvas
CREAM, COP, ROSE, JADE = (1, .89, .81), (.863, .635, .478), (.95, .62, .67), (.56, .83, .71)
pi = math.pi
def grad(stops, y0=2, y1=28, x0=4, x1=20):
    g = cairo.LinearGradient(x0, y0, x1, y1)
    for o, c in stops: g.add_color_stop_rgba(o, *c, 1)
    return g
BODY = lambda: grad(((0, (.115, .40, .375)), (.55, (.055, .235, .225)), (1, (.025, .125, .12))))
EDGE = lambda: grad(((0, (1, .93, .87)), (.5, (.93, .74, .60)), (1, (.80, .52, .36))))
def poly(c, pts):
    c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.close_path()
def solid(c, draw, body=None, edge=None, w=1.5, r=1.5):
    """draw(c) adds one or more closed subpaths; they are merged, rounded by r, edged and filled."""
    c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.push_group(); c.translate(.5, 1.0)                              # soft shadow
    for k, a in ((3.4, .10), (2.2, .14), (1.0, .20)):
        c.new_path(); draw(c); c.set_source_rgba(0, .05, .05, a); c.set_line_width(2*(r+w)-1+k); c.stroke_preserve(); c.fill()
    c.pop_group_to_source(); c.paint()
    for src, lw in ((edge or EDGE(), 2*(r+w)), (body or BODY(), 2*r)):
        c.push_group(); c.new_path(); draw(c); c.set_source(src); c.set_line_width(max(lw, .01)); c.stroke_preserve(); c.fill(); c.pop_group_to_source(); c.paint()
def line(c, segs, color=CREAM, w=1.7, halo=1.5):
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    for col, lw in (((.02, .11, .105, .95), w + 2*halo), ((*color, 1), w)):
        c.new_path()
        for s in segs: c.move_to(*s[0]); [c.line_to(*p) for p in s[1:]]
        c.set_source_rgba(*col); c.set_line_width(lw); c.stroke()
A = [(6.6, 5.6), (6.6, 22.0), (11.3, 17.5), (18.0, 17.2)]
arrow = lambda c: solid(c, lambda c: poly(c, A), r=1.3)
def rr(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x+w-r, y+r, r, -pi/2, 0); c.arc(x+w-r, y+h-r, r, 0, pi/2); c.arc(x+r, y+h-r, r, pi/2, pi); c.arc(x+r, y+r, r, pi, 1.5*pi); c.close_path()
def hand(tops, thumb):
    def d(c):
        for i, t in enumerate(tops): rr(c, 9.6 + i*3.7, t, 2.5, 21 - t, 1.25)
        rr(c, 9.6, 15, 13.6, 10.6, 4.2); poly(c, thumb)
    def f(c, fr=0):
        solid(c, d, r=.55, w=1.4)
        c.set_source_rgba(*COP, .55); c.set_line_width(.7); c.set_line_cap(cairo.LINE_CAP_ROUND)
        for i in (1, 2, 3): x = 9.6 + i*3.7 - .6; c.move_to(x, max(tops[i-1], tops[i]) + 3); c.line_to(x, 17.6); c.stroke()
    return f
point = hand((4.6, 11, 11.7, 12.8), [(10.4, 21.5), (6.2, 16.2), (7.4, 15.2), (11, 17.6)])
opened = hand((7.4, 5.6, 6.4, 8.6), [(10.4, 21.5), (5.2, 15.6), (6.5, 14.5), (11, 17.6)])
closed = hand((11.4, 10.8, 11, 11.8), [(10.4, 21.5), (7.8, 17.6), (8.6, 16.4), (11, 17.6)])
def head(cx, cy, a, s=4.3):
    p = [(0, -s), (s*.92, s*.42), (-s*.92, s*.42)]; ca, sa = math.cos(a), math.sin(a)
    return [(cx + x*ca - y*sa, cy + x*sa + y*ca) for x, y in p]
def arrows(angles, reach=8.7, bar=None):
    def d(c):
        for a in angles:
            x, y = 16 + math.sin(a)*reach, 16 - math.cos(a)*reach; poly(c, head(x, y, a, 3.3))
            px, py = math.cos(a)*.75, math.sin(a)*.75; g = 2.6 if bar else 0; bx, by = 16 + math.sin(a)*g, 16 - math.cos(a)*g
            poly(c, [(bx-px, by-py), (bx+px, by+py), (x+px, y+py), (x-px, y-py)])
        if bar is not None:
            ca, sa = math.cos(bar), math.sin(bar); poly(c, [(16+ca*x-sa*y, 16+sa*x+ca*y) for x, y in ((-.3, -9), (.3, -9), (.3, 9), (-.3, 9))])
    return lambda c, fr=0: solid(c, d, r=.7, w=1.3, body=grad(((0, (.115, .40, .375)), (1, (.03, .15, .145))), 5, 27), edge=grad(((0, (1, .93, .87)), (1, (.84, .57, .41))), 5, 27))
def ring(c, x, y, r, fr, w):
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.arc(x, y, r, 0, 2*pi); c.set_source_rgba(.02, .11, .105, .88); c.set_line_width(w + 2.6); c.stroke()
    c.arc(x, y, r, 0, 2*pi); c.set_source_rgba(*COP, .28); c.set_line_width(w); c.stroke()
    a = fr*2*pi; n = 26
    for i in range(n):
        t0 = a - (n-i)/n*pi*1.35; k = i/(n-1); c.set_line_cap(cairo.LINE_CAP_ROUND if i == n-1 else cairo.LINE_CAP_BUTT)
        c.arc(x, y, r, t0, t0 + pi*1.35/n + .03); c.set_source_rgba(*(COP[j] + (CREAM[j]-COP[j])*k for j in range(3)), k); c.set_line_width(w); c.stroke()
def lotus(c, x, y, s):
    for a, L in ((-62, .8), (62, .8), (-32, .93), (32, .93), (0, 1)):
        c.save(); c.translate(x, y); c.rotate(math.radians(a)); c.scale(s*L, s*L)
        c.move_to(0, 0); c.curve_to(.30, -.3, .26, -.72, 0, -1); c.curve_to(-.26, -.72, -.30, -.3, 0, 0)
        g = cairo.LinearGradient(0, 0, 0, -1); g.add_color_stop_rgb(0, .35, .30, .33); g.add_color_stop_rgb(1, 1, .83, .81); c.set_source(g); c.fill_preserve(); c.restore()
        c.set_source_rgba(*CREAM, .7); c.set_line_width(.35); c.stroke()
def wait(c, fr=0):
    c.arc(16, 16, 9.4, 0, 2*pi); c.set_source_rgba(.03, .15, .145, .82); c.fill(); lotus(c, 16, 20, 8.2); ring(c, 16, 16, 10, fr, 1.9)
def badge(kind):
    def f(c, fr=0):
        arrow(c); x, y = 22.6, 22.6
        if kind == 'busy': ring(c, x, y+.6, 4.6, fr, 1.6); return
        col = dict(no=ROSE, copy=JADE).get(kind, COP)
        c.arc(x, y, 6.4, 0, 2*pi); c.set_source_rgba(.02, .11, .105, .9); c.fill(); c.arc(x, y, 5.5, 0, 2*pi); c.set_source_rgb(*col); c.fill()
        c.set_source_rgb(.03, .15, .14); c.set_line_width(1.5); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
        S = dict(copy=[[(x-2.7, y), (x+2.7, y)], [(x, y-2.7), (x, y+2.7)]], no=[[(x-2.2, y-2.2), (x+2.2, y+2.2)], [(x-2.2, y+2.2), (x+2.2, y-2.2)]],
                 menu=[[(x-2.5, y+d), (x+2.5, y+d)] for d in (-2.1, 0, 2.1)], link=[[(x-2.2, y+2.2), (x+2.2, y-2.2)], [(x-1.4, y-2.3), (x+2.3, y-2.3), (x+2.3, y+1.4)]])
        if kind == 'help':
            c.new_path(); c.arc(x, y-1.3, 1.9, pi, 2.35*pi); c.line_to(x, y+1); c.stroke(); c.arc(x, y+3.1, .85, 0, 2*pi); c.fill()
        else:
            if kind == 'menu': c.set_line_width(1.1)
            for s in S[kind]: c.move_to(*s[0]); [c.line_to(*p) for p in s[1:]]; c.stroke()
    return f
def forbid(c, fr=0):
    for col, w in (((.02, .11, .105, .92), 5.4), ((*ROSE, 1), 2.6)):
        c.set_source_rgba(*col); c.set_line_width(w); c.new_path(); c.arc(16, 16, 9, 0, 2*pi); c.stroke(); k = 6.2; c.move_to(16-k, 16-k); c.line_to(16+k, 16+k); c.stroke()
ibeam = lambda c, fr=0: line(c, [[(16, 7.2), (16, 24.8)], [(12.8, 5.6), (14.6, 5.8), (16, 7.2), (17.4, 5.8), (19.2, 5.6)], [(12.8, 26.4), (14.6, 26.2), (16, 24.8), (17.4, 26.2), (19.2, 26.4)]], w=1.5, halo=1.25)
def vtext(c, fr=0): c.translate(16, 16); c.rotate(pi/2); c.translate(-16, -16); ibeam(c)
def cross(c, fr=0): line(c, [[(16, 5.5), (16, 13)], [(16, 19), (16, 26.5)], [(5.5, 16), (13, 16)], [(19, 16), (26.5, 16)]], w=1.5, halo=1.2); c.arc(16, 16, 1, 0, 2*pi); c.set_source_rgb(*COP); c.fill()
cell = lambda c, fr=0: solid(c, lambda c: (poly(c, [(14.6, 7), (17.4, 7), (17.4, 25), (14.6, 25)]), poly(c, [(7, 14.6), (25, 14.6), (25, 17.4), (7, 17.4)])), r=.4, w=1.4)
def zoom(plus):
    def f(c, fr=0):
        line(c, [[(19.2, 19.2), (25.5, 25.5)]], COP, 2.8, 1.3); c.arc(13.6, 13.6, 7.6, 0, 2*pi); c.set_source_rgba(.03, .15, .145, .78); c.fill()
        for col, w in (((.02, .11, .105, .95), 4.4), ((*CREAM, 1), 1.8)): c.new_path(); c.arc(13.6, 13.6, 7.6, 0, 2*pi); c.set_source_rgba(*col); c.set_line_width(w); c.stroke()
        c.set_source_rgb(*CREAM); c.set_line_width(1.6); c.move_to(10.4, 13.6); c.line_to(16.8, 13.6); c.stroke()
        if plus: c.move_to(13.6, 10.4); c.line_to(13.6, 16.8); c.stroke()
    return f
def xcur(c, fr=0): line(c, [[(9, 9), (23, 23)], [(23, 9), (9, 23)]], COP, 2.6, 1.5)
N, E_, NE, NW = 0, pi/2, pi/4, -pi/4; two = lambda a: arrows((a, a+pi)); T, M = (5.2, 4.2), (16, 16)
SET = {'default': (lambda c, fr=0: arrow(c), T), 'pointer': (point, (10.9, 4)), 'text': (ibeam, M), 'vertical-text': (vtext, M), 'wait': (wait, M, 36), 'progress': (badge('busy'), T, 36),
 'crosshair': (cross, M), 'cell': (cell, M), 'grab': (opened, M), 'grabbing': (closed, M), 'not-allowed': (forbid, M), 'no-drop': (badge('no'), T), 'copy': (badge('copy'), T), 'alias': (badge('link'), T),
 'context-menu': (badge('menu'), T), 'help': (badge('help'), T), 'zoom-in': (zoom(1), (13.6, 13.6)), 'zoom-out': (zoom(0), (13.6, 13.6)), 'X_cursor': (xcur, M),
 'all-scroll': (arrows((0, pi/2, pi, 1.5*pi)), M), 'all-resize': (arrows((0, pi/2, pi, 1.5*pi)), M), 'col-resize': (arrows((E_, -E_), 9, 0.0001), M), 'row-resize': (arrows((N, pi), 9, pi/2), M),
 'ns-resize': (two(N), M), 'ew-resize': (two(E_), M), 'nesw-resize': (two(NE), M), 'nwse-resize': (two(NW), M)}
for n, a in dict(n=N, s=N, e=E_, w=E_, ne=NE, sw=NE, nw=NW, se=NW).items(): SET[n+'-resize'] = (two(a), M)
LINKS = '''left_ptr arrow top_left_arrow move dnd-move:default hand1 openhand:grab closedhand dnd-none fleur_grab:grabbing hand2 hand pointing_hand:pointer xterm ibeam:text watch:wait left_ptr_watch half-busy:progress
cross tcross cross_reverse diamond_cross:crosshair plus:cell question_arrow whats_this left_ptr_help:help dnd-ask:context-menu dnd-copy:copy dnd-link link:alias dnd-no-drop:no-drop crossed_circle forbidden circle:not-allowed fleur size_all:all-resize
sb_v_double_arrow v_double_arrow double_arrow size_ver:ns-resize sb_h_double_arrow h_double_arrow size_hor:ew-resize fd_double_arrow size_bdiag:nesw-resize bd_double_arrow size_fdiag:nwse-resize split_h:col-resize split_v:row-resize
top_side:n-resize bottom_side:s-resize left_side:w-resize right_side:e-resize top_left_corner:nw-resize top_right_corner:ne-resize bottom_left_corner:sw-resize bottom_right_corner:se-resize
08e8e1c95fe2fc01f976f1e063a24ccd 3ecb610c1bf2410f44200f48c40d3599 00000000000000020006000e7e9ffc3f:progress e29285e634086352946a0e7090d73106 9d800788f1b08800ae810202380a0822:pointer d9ce0ab605698f320427677b458ad60b 5c6cd98b3f3ebcb1f9c7f1c204630408:help
1081e37283d90000800003c07f3ef6bf 6407b0e94181790501fd1e167b474872 b66166c04f8c3109214a4fbd64a50fc8:copy 640fb0e74195791501fd1ed57b41487f 3085a0e285430894940527032f8b26df a2a266d0498c3104214a47bd64ab0fc8:alias
03b6e0fcb3499374a867c041f52298f0:not-allowed 4498f0e0c1937ffe01fd06f973665830 9081237383d90e509aa00f00170e968f fcf21c00b30f7e3f83fe0dfd12e71cff:all-resize 00008160000006810000408080010102:ns-resize 028006030e0e7ebffc7f7070c0600140:ew-resize
fcf1c3c7cd4491d801f1e1c78f100000:nesw-resize c7088f0f3e6c8088236ef8e1e3e70000:nwse-resize 14fef782d02440884392942c11205230:col-resize 2870a09082c103050810ffdffffe0204:row-resize'''
def surface(fn, size, fr):
    px = round(size*G/24); s = cairo.ImageSurface(cairo.FORMAT_ARGB32, px, px); c = cairo.Context(s); c.scale(px/G, px/G); fn(c, fr); s.flush(); return px, s
def write(name, fn, hot, frames=1):
    imgs = []
    for z in SIZES:
        for f in range(frames):
            px, s = surface(fn, z, f/frames); k = px/G
            imgs.append((z, struct.pack('<9I', 36, 0xfffd0002, z, 1, px, px, min(px-1, round(hot[0]*k)), min(px-1, round(hot[1]*k)), 33 if frames > 1 else 0) + bytes(s.get_data())))
    pos = 16 + 12*len(imgs); toc = b''
    for z, b in imgs: toc += struct.pack('<3I', 0xfffd0002, z, pos); pos += len(b)
    open(f'{D}/cursors/{name}', 'wb').write(b'Xcur' + struct.pack('<3I', 16, 0x10000, len(imgs)) + toc + b''.join(b for _, b in imgs))
def main():
    shutil.rmtree(D, ignore_errors=True); os.makedirs(D + '/cursors')
    open(D + '/index.theme', 'w').write('[Icon Theme]\nName=Sarovar\nComment=Deep teal enamel with a copper edge\nInherits=Adwaita\n')
    for n, v in SET.items(): write(n, *v)
    names = []
    for w in LINKS.split():
        w, _, t = w.partition(':'); names.append(w)
        if t:
            for n in names: os.symlink(t, f'{D}/cursors/{n}')
            names = []
    print(len(SET), 'pointers', len(os.listdir(D + '/cursors')), 'names')
def sheet(path):
    cols = 9; rows = -(-len(SET)//cols); s = cairo.ImageSurface(cairo.FORMAT_ARGB32, cols*106, rows*106*2+60); c = cairo.Context(s)
    for b, col in enumerate(((.03, .16, .155), (.97, .97, .96))):
        c.set_source_rgb(*col); c.rectangle(0, b*(rows*106+30), cols*106, rows*106+30); c.fill()
        for i, v in enumerate(SET.values()):
            x, y = i % cols*106, i//cols*106 + b*(rows*106+30); _, im = surface(v[0], 48, .3); c.set_source_surface(im, x+4, y+18); c.paint(); _, im = surface(v[0], 28, .3); c.set_source_surface(im, x+66, y+32); c.paint()
    s.write_to_png(path)
if __name__ == '__main__': sheet(sys.argv[2]) if sys.argv[1:2] == ['sheet'] else main()
