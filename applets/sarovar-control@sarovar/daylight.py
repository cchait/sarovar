#!/usr/bin/python3
"""daylight.py make        builds Sarovar-Daylight from Sarovar (both themes and icons)
   daylight.py on | off   switches between them; only if Sarovar is the theme in use"""
import colorsys, glob, os, re, shutil, sys
H = os.path.expanduser('~'); A = H + '/.themes/Sarovar'; B = A + '-Daylight'; G4 = H + '/.config/gtk-4.0/gtk.css'
def flip(r, g, b, a=1.0):
    """Teal darks become mist, pale text becomes deep teal, copper and rose deepen until they read on white."""
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255); d = h * 360
    if s < .06 or l > .985 or l < .012:                                   # greys, black, white
        if l < .1 and a < 1: return (18, 48, 45), a * .38                 # shadows stay shadows, only softer
        l = .13 + (1 - l) * .84; h, s = 172 / 360, .30 if l < .5 else .16
    elif 95 <= d <= 235:
        if l < .5: l, s = 1 - l * .68, .30; h = 150 / 360
        else: l, s = max(.12, .13 + (.94 - l) * .52), .46; h = 174 / 360
    else:                                                                 # copper, rose
        if a < .5: l = min(l, .56)                                        # washes behind things
        elif l > .86: l, s = .24, .45
        elif l > .5: l, s = .33, min(.62, s)
    if a < 1 and l > .6 and a > .28: a = min(.97, a + .22)                # pale glass needs more body
    return tuple(round(x * 255) for x in colorsys.hls_to_rgb(h, l, s)), a
def css(t):
    def hx(m):
        s = m[1]; s = ''.join(c * 2 for c in s) if len(s) == 3 else s
        return '#%02x%02x%02x' % flip(*(int(s[i:i + 2], 16) for i in (0, 2, 4)))[0]
    def rg(m):
        v = [x.strip() for x in m[1].split(',')]
        if len(v) not in (3, 4) or not all(re.fullmatch(r'[\d.]+', x) for x in v): return m[0]
        c, a = flip(*(float(x) for x in v[:3]), float(v[3]) if len(v) == 4 else 1.0)
        return 'rgba(%d, %d, %d, %.3g)' % (*c, a) if len(v) == 4 else 'rgb(%d, %d, %d)' % c
    t = re.sub(r'#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b(?![\w-]*\s*[{,][^;)]*$)(?=[^{}]*[;})])', hx, t)
    t = re.sub(r'rgba?\(([^()]*)\)', rg, t)
    return re.sub(r'(?<=[:\s])(white|black)(?=\s*[;)])', lambda m: '#12302d' if m[1] == 'white' else '#ffffff', t)
def make():
    from PIL import Image                                                 # first: without it, keep the daylight theme that is there
    shutil.rmtree(B, ignore_errors=True); shutil.copytree(A, B)
    for f in glob.glob(B + '/assets/*.png') + glob.glob(B + '/gtk-2.0/**/*.png', recursive=True):
        if os.path.basename(f) == 'lock.png': continue
        im = Image.open(f).convert('RGBA'); c = {}
        im.putdata([c.setdefault(p, flip(*p[:3])[0] + (p[3],)) if p[3] else p for p in (im.get_flattened_data() if hasattr(im, 'get_flattened_data') else im.getdata())]); im.save(f)
    for f in glob.glob(B + '/**/*.svg', recursive=True):
        if os.path.basename(f).startswith('touch'): continue
        t = open(f, errors='replace').read(); t = css(t)
        if re.search(r'/sv-(close|\w+-h)(-h)?\.svg$', f): t = re.sub(r'(fill:none;stroke:)#\w+', r'\1#ffffff', t)      # the sign on a filled window button
        open(f, 'w').write(t)
    for f in glob.glob(B + '/gtk-2.0/**/*rc*', recursive=True) + glob.glob(B + '/gtk-2.0/**/*.rc', recursive=True):
        if os.path.isfile(f): t = open(f).read(); open(f, 'w').write(css(t))
    for f in glob.glob(B + '/gtk-*/*.css'):
        t = open(f).read(); i = t.find('.csstage'); i = len(t) if i < 0 else t.rfind('\n', 0, i) + 1       # the lock screen keeps its night lake
        open(f, 'w').write(css(t[:i]) + '\n.nemo-desktop-window, .nemo-desktop.nemo-canvas-item { color: #eef3ec; text-shadow: 0 1px 3px rgba(0,0,0,.8); }\nvte-terminal { color: #eef3ec; }\nmessagedialog .dialog-action-area button:last-child, dialog .dialog-action-area button.suggested-action, dialog .dialog-action-area button.destructive-action, messagedialog .dialog-action-area button.destructive-action, .evolution-alarm-notify-window flowboxchild:nth-child(4) button { color: #ffffff; }\nmessagedialog.csd .dialog-action-area button:last-child { color: #ffffff; }\n' + t[i:])
    f = B + '/cinnamon/cinnamon.css'; t = css(open(f).read()); open(f, 'w').write(t); f = B + '/cinnamon/applets.css'; t = '/* the control panel swaps this in for the applets own styles */'
    D = H + '/.local/share/cinnamon'       # the applets' own styles, repeated in daylight
    for x in sorted(glob.glob(D + '/applets/sarovar-*/stylesheet.css') + glob.glob(D + '/desklets/sarovar-*/stylesheet.css')):
        s = re.sub(r'/\*.*?\*/', '', open(x).read(), flags=re.S); clock = '/desklets/' in x
        for sel, body in re.findall(r'([^{}]+)\{([^{}]*)\}', s):
            if clock and '-card' not in sel and '-join' not in sel: t += '\n' + sel.strip() + ' {' + body + '}'; continue            # that text lies on the wallpaper: unchanged
            t += '\n' + ', '.join(q.strip() for q in sel.split(',')) + ' {' + css(body + ' ') + '}'
    t += '\n.sc-tile:active .sc-title, .sc-tile:active .sc-sub, .sc-tile:active .sc-tile-icon, .sc-tile:active .sc-more, .sc-tile:active .sc-more StIcon, .sc-seg-item:active, .sc-seg-item:active StLabel, .sc-seg-item:active StIcon, .sn-icon, .sn-icon StIcon { color: #ffffff; }'
    t += '\n.sarovar-card .sarovar-connect { color: #12302d; }\n'
    open(f, 'w').write(t)
    p = B + '/index.theme'; t = open(p).read(); open(p, 'w').write(t.replace('Name=Sarovar', 'Name=Sarovar Daylight').replace('=Sarovar\n', '=Sarovar-Daylight\n'))
    if os.path.exists(G4) and 'Sarovar' in open(G4).read(400):
        t = open(G4).read(); dark = t if 'Daylight' not in t[:60] else open(A + '/libadwaita.css').read(); open(A + '/libadwaita.css', 'w').write(dark); open(B + '/libadwaita.css', 'w').write(css(dark).replace('/* Sarovar */', '/* Sarovar Daylight */'))
    icons()
def icons():
    I = H + '/.local/share/icons/Sarovar'; J = I + '-Daylight'
    if os.path.isdir(I):
        shutil.rmtree(J, ignore_errors=True); os.makedirs(J)
        for d in ('scalable', 'small'): os.symlink('../Sarovar/' + d, J + '/' + d)
        t = open(I + '/index.theme').read(); open(J + '/index.theme', 'w').write(t.replace('Name=Sarovar', 'Name=Sarovar Daylight').replace('Papirus-Dark,breeze-dark', 'Papirus-Light,breeze'))
def switch(on):
    from gi.repository import Gio
    src = Gio.SettingsSchemaSource.get_default(); new, old = ('Sarovar-Daylight', 'Sarovar') if on else ('Sarovar', 'Sarovar-Daylight')
    if on and not os.path.isdir(B): make()
    for s, k in (('org.gnome.desktop.interface', 'gtk-theme'), ('org.gnome.desktop.interface', 'icon-theme'), ('org.cinnamon.desktop.interface', 'gtk-theme'), ('org.cinnamon.desktop.interface', 'icon-theme'), ('org.cinnamon.theme', 'name')):
        if src.lookup(s, True):
            g = Gio.Settings.new(s)
            if g.get_string(k) == old: g.set_string(k, new)                # someone else's theme is left alone
    if Gio.Settings.new('org.cinnamon.theme').get_string('name') == new:
        for s in ('org.gnome.desktop.interface', 'org.x.apps.portal'):
            if src.lookup(s, True): Gio.Settings.new(s).set_string('color-scheme', 'prefer-light' if on else 'prefer-dark')
        c = f'{H}/.themes/{new}/libadwaita.css'
        if os.path.exists(c) and os.path.exists(G4) and 'Sarovar' in open(G4).read(400): shutil.copyfile(c, G4)
    Gio.Settings.sync()
if __name__ == '__main__':
    a = sys.argv[1:2]
    if a == ['make']: make()
    elif a == ['icons']: icons()
    elif a in (['on'], ['off']): switch(a == ['on'])
    else: raise SystemExit(__doc__)
