#!/usr/bin/python3
"""fonts.py on | off : good stand-ins for fonts that apps and websites ask for but this computer does not have.
Browsers only accept a stand-in that comes first, so a font that is really installed gets no rule here: run "on" again after installing fonts."""
import glob, os, re, subprocess as sp, sys
H = os.path.expanduser('~'); NAME = '45-sarovar-fonts.conf'
BASE = os.environ.get('XDG_CONFIG_HOME', H + '/.config') + '/fontconfig/conf.d'
GENERIC = {'sans-serif': 'Inter', 'system-ui': 'Inter', 'ui-sans-serif': 'Inter', 'monospace': 'JetBrains Mono', 'ui-monospace': 'JetBrains Mono'}
NAMED = {
    'Inter': 'Segoe UI|Segoe UI Variable|SF Pro Text|SF Pro Display|SF Pro|San Francisco|-apple-system|BlinkMacSystemFont|Roboto|Roboto Flex|Google Sans|Product Sans|Cantarell|Oxygen|Trebuchet MS|Tahoma|Poppins|Montserrat',
    'Noto Sans': 'Open Sans|Droid Sans|Verdana|Lucida Grande|Lucida Sans Unicode|Lucida Sans', 'Liberation Sans': 'Helvetica|Helvetica Neue', 'Liberation Sans Narrow': 'Roboto Condensed|Arial Narrow|Impact',
    'Lato': 'Calibri|Comic Sans MS|Comic Sans', 'Noto Serif': 'Georgia|Cambria|Palatino Linotype|Book Antiqua|Garamond',
    'JetBrains Mono': 'SFMono-Regular|SF Mono|Menlo|Monaco|Consolas|Lucida Console|Cascadia Code|Cascadia Mono|Fira Code|Source Code Pro|Roboto Mono'}
def rules():
    have = {f.strip().lower() for l in sp.run(['fc-list', ':', 'family'], capture_output=True, text=True).stdout.splitlines() for f in l.split(',')}
    row = lambda a, b, bind='': f'  <alias{bind}><family>{a}</family><prefer><family>{b}</family></prefer></alias>'
    out = [row(a, b) for a, b in GENERIC.items() if b.lower() in have]
    out += [row(a, b, ' binding="same"') for b, l in NAMED.items() if b.lower() in have for a in l.split('|') if a.lower() not in have]
    return '<?xml version="1.0"?>\n<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">\n<!-- Sarovar: written by fonts.py; stand-ins for fonts that are not installed -->\n<fontconfig>\n' + '\n'.join(out) + '\n</fontconfig>\n'
def places():      # snap apps keep their own font settings
    return [BASE] + [os.path.dirname(f) + '/conf.d' for f in glob.glob(H + '/snap/*/current/.config/fontconfig/fonts.conf')]
def on():
    t = rules()
    for d in places():
        try: os.makedirs(d, exist_ok=True); open(d + '/' + NAME, 'w').write(t)
        except OSError as e: print('skipped', d, e.strerror)
def off():
    for d in places():
        f = d + '/' + NAME
        if os.path.exists(f): os.remove(f)
        for x in (d, os.path.dirname(d)):
            try: os.rmdir(x)          # only if empty
            except OSError: break
if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['on']: on()
    elif a == ['off']: off()
    elif a == ['print']: print(rules(), end='')
    else: raise SystemExit(__doc__)
