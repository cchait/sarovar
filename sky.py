#!/usr/bin/python3
"""Living wallpaper: writes the day's timetable for the four Sarovar pictures.
Cinnamon's own wallpaper service does the fading. Runs at login so the times follow the seasons.
  sky.py [--place LAT LON]   (the place is remembered)     sky.py --show"""
import datetime as dt, json, math, os, re, sys
D = os.path.dirname(os.path.realpath(__file__)); PIC = os.environ.get('SAROVAR_SKY') or D + '/sky'
CFG, OUT = PIC + '/place.json', PIC + '/sarovar-sky.xml'
WIDE = {'Asia/Kolkata': (21.1, 79.1), 'Asia/Calcutta': (21.1, 79.1)}       # one zone for a wide country: use its middle, not its named city
def place():
    try: la, lo = json.load(open(CFG)); return float(la), float(lo)
    except (OSError, ValueError, TypeError): pass          # none chosen, or unreadable: work it out
    z = os.path.realpath('/etc/localtime').split('zoneinfo/')[-1]
    if z in WIDE: return WIDE[z]
    for f in ('zone1970.tab', 'zone.tab'):
        try: rows = open('/usr/share/zoneinfo/' + f).read().splitlines()
        except OSError: continue
        for l in rows:
            c = l.split('\t')
            if len(c) > 2 and c[2] == z:
                def deg(s): n = s[1:]; k = 2 if len(n) in (4, 6) else 3; return (-1 if s[0] == '-' else 1) * (int(n[:k]) + int(n[k:k+2]) / 60)
                return tuple(map(deg, re.match(r'([+-]\d+)([+-]\d+)', c[1]).groups()))
    off = dt.datetime.now().astimezone().utcoffset().total_seconds() / 3600
    return (30.0, off * 15)
def sun(day, lat, lon):
    """Sunrise and sunset in local clock minutes, good to a couple of minutes."""
    g = 2 * math.pi / 365 * (day.timetuple().tm_yday - .5)
    eq = 229.18 * (.000075 + .001868 * math.cos(g) - .032077 * math.sin(g) - .014615 * math.cos(2*g) - .040849 * math.sin(2*g))
    dec = .006918 - .399912 * math.cos(g) + .070257 * math.sin(g) - .006758 * math.cos(2*g) + .000907 * math.sin(2*g) - .002697 * math.cos(3*g) + .00148 * math.sin(3*g)
    la = math.radians(max(-64, min(64, lat)))           # near the poles: pretend there is still a sunrise
    c = (math.cos(math.radians(90.833)) - math.sin(la) * math.sin(dec)) / (math.cos(la) * math.cos(dec))
    ha = math.degrees(math.acos(max(-.985, min(.985, c))))
    off = dt.datetime.combine(day, dt.time(12)).astimezone().utcoffset().total_seconds() / 60
    noon = 720 - 4 * lon - eq + off
    return noon - 4 * ha, noon + 4 * ha
def plan(day, lat, lon):
    r, s = sun(day, lat, lon); u = min(1, (s - r) / 540)   # shorter fades on short days
    P = [('fade', r - 70, r - 10, 'moon', 'dawn'), ('fade', r + 25, r + 25 + 95*u, 'dawn', 'day'), ('fade', s - 95*u, s - 15, 'day', 'dusk'), ('fade', s + 15, s + 80, 'dusk', 'moon')]
    out, t, cur = [], 0.0, 'moon'
    for _, a, b, f, g in P:
        a, b = max(t + 1, a), min(1438, b)
        if b <= a + 1: b = a + 1
        out += [(t, a, f, None), (a, b, f, g)]; t, cur = b, g
    out.append((t, 1440.0, cur, None)); return r, s, out
def warm(r, s):
    """Night light follows the same sun as the pictures. Only its hours are set here; the on/off switch and the strength stay yours."""
    try:
        from gi.repository import Gio
        src = Gio.SettingsSchemaSource.get_default().lookup('org.cinnamon.settings-daemon.plugins.color', True)
        if not src: return
        g = Gio.Settings.new(src.get_id())
        if g.get_string('night-light-schedule-mode') != 'manual': return          # someone chose another schedule
        g.set_double('night-light-schedule-from', round((s % 1440) / 60, 2)); g.set_double('night-light-schedule-to', round((r % 1440) / 60, 2)); Gio.Settings.sync()
    except Exception as e: print('evening warmth skipped:', e, file=sys.stderr)
def main(a):
    if a[:1] == ['--place']:
        la, lo = float(a[1]), float(a[2])
        if not (-90 <= la <= 90 and -180 <= lo <= 180): raise SystemExit('latitude is -90..90, longitude is -180..180')
        json.dump([la, lo], open(CFG, 'w'))
    day = dt.date.today(); r, s, seq = plan(day, *place()); hm = lambda m: f'{int(m)//60:02d}:{int(m)%60:02d}'
    f = lambda n: f'{PIC}/sarovar-{n}.jpg'.replace('&', '&amp;').replace('<', '&lt;')
    x = f'<background>\n  <starttime><year>{day.year}</year><month>{day.month}</month><day>{day.day}</day><hour>0</hour><minute>0</minute><second>0</second></starttime>\n'
    for p, q, c, to in seq:
        d = (q - p) * 60
        x += f'  <static><duration>{d:.1f}</duration><file>{f(c)}</file></static>\n' if not to else f'  <transition type="overlay"><duration>{d:.1f}</duration><from>{f(c)}</from><to>{f(to)}</to></transition>\n'
    x += '</background>\n'
    if not os.path.exists(OUT) or open(OUT).read() != x: open(OUT + '.new', 'w').write(x); os.replace(OUT + '.new', OUT)
    if os.path.exists(PIC + '/evening'): warm(r, s)
    print(f'sunrise {hm(r)}, sunset {hm(s)}'); [print(f'{hm(p)}-{hm(q)}  {c}' + (f' -> {to}' if to else '')) for p, q, c, to in seq]
if __name__ == '__main__': main(sys.argv[1:])
