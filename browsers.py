#!/usr/bin/python3
"""Sarovar for Firefox and Chrome.   browsers.py apply | remove
Firefox: two style files and one line in user.js, in each profile. Chrome: builds a theme folder that you load once yourself."""
import base64, glob, io, json, os, re, shutil, sys
H = os.path.expanduser('~'); D = os.path.dirname(os.path.realpath(__file__)); SKY = D + '/sky'; TAG = '/* sarovar-theme */'
PREF = 'user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true); // sarovar-theme\n'
DARK = dict(frame='#061314', bar='#0b1b1e', field='#051011', text='#edf2f0', soft='#b0bdbc', line='rgba(182,207,206,.16)', tab='#112a2d', acc='#dca27a', menu='#0b1b1e')
LIGHT = dict(frame='#d9e1e0', bar='#eef3f0', field='#ffffff', text='#102426', soft='#2d3f41', line='rgba(17,45,49,.18)', tab='#ffffff', acc='#a45a34', menu='#f7f9f8')
def pic(n, w):
    try: from PIL import Image
    except ImportError: return open(f'{SKY}/sarovar-{n}.jpg', 'rb').read()
    im = Image.open(f'{SKY}/sarovar-{n}.jpg').convert('RGB'); im.thumbnail((w, w)); b = io.BytesIO(); im.save(b, 'JPEG', quality=84, optimize=True); return b.getvalue()
def ui(c):
    v = {'--lwt-accent-color': 'frame', '--toolbox-bgcolor': 'frame', '--toolbox-bgcolor-inactive': 'frame', '--lwt-text-color': 'soft', '--toolbox-textcolor': 'soft', '--toolbox-textcolor-inactive': 'soft', '--toolbar-bgcolor': 'bar', '--toolbar-background-color': 'bar', '--toolbar-color': 'text', '--toolbar-text-color': 'text',
        '--toolbar-field-background-color': 'field', '--toolbar-field-color': 'text', '--toolbar-field-focus-background-color': 'field', '--toolbar-field-focus-color': 'text', '--toolbar-field-border-color': 'line', '--toolbar-field-focus-border-color': 'acc', '--tab-selected-bgcolor': 'tab', '--tab-selected-textcolor': 'text', '--tab-background-color-selected': 'tab', '--tab-text-color-selected': 'text', '--tabpanel-background-color': 'frame',
        '--arrowpanel-background': 'menu', '--arrowpanel-color': 'text', '--arrowpanel-border-color': 'line', '--panel-background-color': 'menu', '--panel-text-color': 'text', '--sidebar-background-color': 'frame', '--sidebar-text-color': 'text', '--urlbarView-highlight-background': 'tab', '--urlbarView-highlight-color': 'text', '--focus-outline-color': 'acc', '--chrome-content-separator-color': 'line'}
    return ':root {\n' + ''.join(f'  {k}: {c[x]} !important;\n' for k, x in v.items()) + '}\n#navigator-toolbox { background-color: %s !important; color: %s !important; border-bottom-color: %s !important; }\n#nav-bar, #PersonalToolbar { background-color: %s !important; color: %s !important; }\n.tabbrowser-tab[selected] .tab-background { background-color: %s !important; background-image: none !important; box-shadow: inset 0 0 0 1px %s !important; }\n' % (c['frame'], c['soft'], c['line'], c['bar'], c['text'], c['tab'], c['line'])
def page(c, img):
    return ':root { --newtab-background-color: %s !important; --newtab-background-color-secondary: %s !important; --newtab-text-primary-color: %s !important; --newtab-primary-action-background: %s !important; --color-accent-primary: %s !important; --color-accent-primary-hover: %s !important; --color-accent-primary-active: %s !important; --button-background-color-primary: %s !important; --newtab-background-card: %s !important; --background-color-box: %s !important; }\n.top-site-outer .title { text-shadow: 0 0 4px %s, 0 0 8px %s; }\nbody { background: %slinear-gradient(%s, %s), url("data:image/jpeg;base64,%s") center / cover no-repeat fixed !important; }\n' % (c['frame'], c['menu'], c['text'], *[c['acc']] * 5, c['menu'], c['menu'], c['frame'], c['frame'], '', c['frame'] + '59', c['frame'] + '59', base64.b64encode(img).decode())
def both(fn, *a): return '@media not (prefers-color-scheme: light) {\n' + fn(DARK, *a[:1]) + '}\n@media (prefers-color-scheme: light) {\n' + fn(LIGHT, *a[1:]) + '}\n'
def profiles():
    for r in ('/snap/firefox/common/.mozilla/firefox', '/.mozilla/firefox', '/.var/app/org.mozilla.firefox/.mozilla/firefox', '/.config/mozilla/firefox'):
        for p in glob.glob(H + r + '/*/prefs.js'): yield os.path.dirname(p)
def ours(f): return os.path.exists(f) and open(f, errors='replace').read(len(TAG)) == TAG
def safely(path, text):
    """All of it or none of it, also when the power goes; a link stays a link."""
    path = os.path.realpath(path)
    with open(path + '.sarovar-new', 'w', encoding='utf-8', errors='surrogateescape') as f: f.write(text); f.flush(); os.fsync(f.fileno())
    if os.path.exists(path): shutil.copymode(path, path + '.sarovar-new')
    os.replace(path + '.sarovar-new', path)
def firefox(on):
    n = 0; css = None
    for p in profiles():
        for name in ('userChrome.css', 'userContent.css'):
            f = f'{p}/chrome/{name}'
            if not on:
                if ours(f): os.remove(f)
                continue
            if os.path.exists(f) and not ours(f): print('kept your own', name, 'in', os.path.basename(p)); continue
            css = css or {'userChrome.css': TAG + '\n' + both(ui), 'userContent.css': TAG + '\n@-moz-document url("about:newtab"), url("about:home"), url("about:privatebrowsing") {\n' + both(page, pic('moon', 1920), pic('dawn', 1920)) + '}\n'}
            os.makedirs(p + '/chrome', exist_ok=True); open(f, 'w').write(css[name]); n += 1
        u = p + '/user.js'; t = open(u, encoding='utf-8', errors='surrogateescape').read() if os.path.exists(u) else ''; t2 = ''.join(l for l in t.splitlines(True) if 'sarovar-theme' not in l)
        if on: t2 += ('' if not t2 or t2.endswith('\n') else '\n') + PREF
        if t2 and t2 != t: safely(u, t2)
        elif t and not t2: os.remove(u)
        if not on and os.path.isdir(p + '/chrome') and not os.listdir(p + '/chrome'): os.rmdir(p + '/chrome')
    return n
def chrome(name, c, sky):
    O = f'{D}/chrome/{name}'; shutil.rmtree(O, ignore_errors=True); os.makedirs(O); rgb = lambda k: [int(c[k][i:i+2], 16) for i in (1, 3, 5)]
    open(O + '/lake.jpg', 'wb').write(pic(sky, 2560))
    json.dump(dict(manifest_version=3, version='1.0', name='Sarovar' + ('' if name == 'dark' else ' Daylight'), description='Lotus lake', theme=dict(images=dict(theme_ntp_background='lake.jpg'),
        colors=dict(frame=rgb('frame'), frame_inactive=rgb('frame'), frame_incognito=rgb('field'), toolbar=rgb('bar'), tab_text=rgb('text'), tab_background_text=rgb('soft'), bookmark_text=rgb('text'), toolbar_text=rgb('text'), toolbar_button_icon=rgb('soft'), omnibox_background=rgb('field'), omnibox_text=rgb('text'), ntp_background=rgb('frame'), ntp_text=rgb('text'), ntp_link=rgb('acc'), ntp_header=rgb('bar')),
        properties=dict(ntp_background_alignment='center', ntp_background_repeat='no-repeat', ntp_logo_alternate=1))), open(O + '/manifest.json', 'w'), indent=1)
if __name__ == '__main__':
    on = sys.argv[1:2] != ['remove']; n = firefox(on)
    if on: chrome('dark', DARK, 'moon'); chrome('daylight', LIGHT, 'dawn')
    print(f'Firefox: {n} files' if on else 'Firefox: removed')
