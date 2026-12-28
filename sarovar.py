#!/usr/bin/python3
"""Sarovar theme installer. Everything it changes is recorded first, so `uninstall` can put it back."""
import sys, os, re, json, shutil, subprocess as sp
from gi.repository import GLib
H = os.path.expanduser('~'); HERE = os.path.dirname(os.path.realpath(__file__))
CONF = os.environ.get('XDG_CONFIG_HOME', H + '/.config'); DATA = H + '/.local/share'
STATE = DATA + '/sarovar-theme'; SPICES = CONF + '/cinnamon/spices'
MENU, CLOCK = 'sarovar-menu@sarovar', 'sarovar-clock@sarovar'
CONTROL, MOTION = 'sarovar-control@sarovar', 'sarovar-motion@sarovar'
PROFILE = '5a40a5a0-1070-4a5e-9a0c-5a40fa000001'; TERM = '/org/gnome/terminal/legacy/'
run = lambda *a: sp.run(a, capture_output=True, text=True, check=True).stdout.strip()
has = shutil.which
q = lambda v: GLib.Variant('s', v).print_(False)
arr = lambda v: (GLib.Variant('as', v).print_(False)) if v else '@as []'      # dconf cannot guess the type of an empty list

def gget(schema, key): return GLib.Variant.parse(None, run('gsettings', 'get', schema, key), None, None).unpack()
def fonts(name): return bool(run('fc-list', name, 'file'))

def monitors():
    try:
        import gi; gi.require_version('Gdk', '3.0'); from gi.repository import Gdk
        return Gdk.Display.get_default().get_n_monitors()
    except Exception: return 1

class State:
    def __init__(s):
        s.f = STATE + '/state.json'
        s.d = json.load(open(s.f)) if os.path.exists(s.f) else dict(keys=[], files=[], created=[])
    def save(s):
        os.makedirs(STATE, exist_ok=True); json.dump(s.d, open(s.f + '.new', 'w'), indent=1); os.replace(s.f + '.new', s.f)
    def key(s, k, v):
        if k not in [x[0] for x in s.d['keys']]: s.d['keys'].append([k, run('dconf', 'read', k)]); s.save()
        sp.run(['dconf', 'write', k, v], check=True)
    def file(s, path):                       # call before writing a file that may already exist
        if path in [x[0] for x in s.d['files']]: return
        b = None
        if os.path.exists(path):
            b = f"{STATE}/files/{len(s.d['files'])}"; os.makedirs(STATE + '/files', exist_ok=True); shutil.copy2(path, b)
        s.d['files'].append([path, b]); s.save()

def safely(path, lines):
    """Write all of it or none of it, also when the power goes: these are the user's own files. A link stays a link."""
    path = os.path.realpath(path)
    with open(path + '.sarovar-new', 'w', encoding='utf-8', errors='surrogateescape') as f: f.writelines(lines); f.flush(); os.fsync(f.fileno())
    if os.path.exists(path): shutil.copymode(path, path + '.sarovar-new')
    os.replace(path + '.sarovar-new', path)
raw = lambda p: open(p, encoding='utf-8', errors='surrogateescape')
def add_line(path, line):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    t = raw(path).read() if os.path.exists(path) else ''
    if line not in t: open(path, 'a', encoding='utf-8').write(('\n' if t and not t.endswith('\n') else '') + line + '\n')
def drop_lines(path, mark):
    if not os.path.exists(path): return
    path = os.path.realpath(path); L = raw(path).readlines(); K = [l for l in L if mark not in l]
    if len(K) != len(L):
        if K: safely(path, K)
        else: os.remove(path)

def install(prompt):
    st = State(); again = bool(st.d['keys'])
    # ---- files ----
    for src, dst in ((f'theme/Sarovar', H + '/.themes/Sarovar'), ('theme/Sarovar-Daylight', H + '/.themes/Sarovar-Daylight'), ('sounds', STATE + '/sounds'), (f'applets/{MENU}', f'{DATA}/cinnamon/applets/{MENU}'), (f'desklets/{CLOCK}', f'{DATA}/cinnamon/desklets/{CLOCK}'), (f'applets/{CONTROL}', f'{DATA}/cinnamon/applets/{CONTROL}'), (f'extensions/{MOTION}', f'{DATA}/cinnamon/extensions/{MOTION}')):
        shutil.rmtree(dst, ignore_errors=True); shutil.copytree(f'{HERE}/{src}', dst)
    os.makedirs(STATE, exist_ok=True)
    if os.path.realpath(STATE) != HERE:
        for f in ('sarovar.py', 'sky.py', 'terminal/prompt.sh', 'terminal/greet.py', 'browsers.py', 'fonts.py', 'gestures.py', 'gestures.sh', 'faster-start.sh'): shutil.copy(f'{HERE}/{f}', STATE)
        shutil.copytree(f'{HERE}/terminal/lotus', STATE + '/lotus', dirs_exist_ok=True)
        os.makedirs(STATE + '/sky', exist_ok=True)
        for f in os.listdir(HERE + '/sky'): shutil.copy(f'{HERE}/sky/{f}', STATE + '/sky')
    sp.run([sys.executable, STATE + '/sky.py'], check=True, stdout=sp.DEVNULL)
    au = CONF + '/autostart/sarovar-sky.desktop'; st.file(au); os.makedirs(os.path.dirname(au), exist_ok=True)      # refreshes the wallpaper times at login, then exits
    open(au, 'w').write(f'[Desktop Entry]\nType=Application\nName=Sarovar living wallpaper\nComment=Sets the wallpaper times for today, then exits\nExec=/usr/bin/python3 "{STATE}/sky.py"\n')
    sp.run([sys.executable, HERE + '/icons.py'], check=True, stdout=sp.DEVNULL)
    sp.run([sys.executable, f'{DATA}/cinnamon/applets/{CONTROL}/daylight.py', 'icons'], check=True)
    ge = CONF + '/autostart/sarovar-gestures.desktop'; st.file(ge)      # waits quietly until gestures.sh has been run once
    open(ge, 'w').write(f'[Desktop Entry]\nType=Application\nName=Sarovar touchpad swipes\nComment=Three-finger swipes for workspaces and windows\nExec=/usr/bin/python3 "{STATE}/gestures.py"\n')
    sp.run([sys.executable, STATE + '/fonts.py', 'on'])                       # good stand-ins for fonts websites ask for
    if not os.environ.get('REHEARSAL'): sp.run([sys.executable, STATE + '/browsers.py', 'apply'])
    sp.run([sys.executable, HERE + '/cursors.py'], check=True, stdout=sp.DEVNULL)
    ix = H + '/.icons/default/index.theme'
    if not os.path.exists(ix):      # programs that ignore desktop settings read this file
        st.file(ix); os.makedirs(os.path.dirname(ix), exist_ok=True); open(ix, 'w').write('[Icon Theme]\nName=Default\nInherits=Sarovar-Cursors\n')
    if has('gtk-update-icon-cache'): sp.run(['gtk-update-icon-cache', '-qf', DATA + '/icons/Sarovar'])
    g4 = CONF + '/gtk-4.0/gtk.css'
    if not os.path.exists(g4) or open(g4).read().startswith('/* Sarovar */'):
        st.file(g4); os.makedirs(os.path.dirname(g4), exist_ok=True); shutil.copy(HERE + '/theme/gtk4-libadwaita.css', g4)
    else: print('  note: you already have a custom GTK 4 style, so newer GNOME apps keep it')

    # ---- look ----
    C = '/org/cinnamon/'; D = C + 'desktop/'; G = '/org/gnome/desktop/interface/'
    # GNOME keys first: Cinnamon mirrors its own values there as soon as they change
    st.key(G + 'gtk-theme', q('Sarovar')); st.key(G + 'icon-theme', q('Sarovar')); st.key(G + 'color-scheme', q('prefer-dark'))
    st.key(G + 'cursor-theme', q('Sarovar-Cursors')); st.key(G + 'cursor-size', '28'); st.key(D + 'interface/cursor-theme', q('Sarovar-Cursors')); st.key(D + 'interface/cursor-size', '28')
    st.key('/org/x/apps/portal/color-scheme', q('prefer-dark'))
    st.key(C + 'theme/name', q('Sarovar')); st.key(D + 'interface/gtk-theme', q('Sarovar')); st.key(D + 'interface/icon-theme', q('Sarovar'))
    st.key(C + 'workspace-expo-view-as-grid', 'true')
    if not gget('org.cinnamon.desktop.wm.preferences', 'workspace-names'): st.key(D + 'wm/preferences/workspace-names', arr(['Home', 'Work', 'Calls', 'Quiet']))
    st.key(C + 'sounds/notification-file', q(STATE + '/sounds/notify.oga')); st.key(C + 'sounds/notification-enabled', 'true'); st.key(D + 'sound/volume-sound-file', q(STATE + '/sounds/volume.oga')); st.key(D + 'sound/volume-sound-enabled', 'true')
    N = C + 'settings-daemon/plugins/color/'; st.key(N + 'night-light-schedule-mode', q('manual')); st.key(N + 'night-light-schedule-from', '18.0'); st.key(N + 'night-light-schedule-to', '6.5'); st.key(N + 'night-light-temperature', 'uint32 3700'); st.key(N + 'night-light-enabled', 'true')
    open(STATE + '/sky/evening', 'w').close(); sp.run([sys.executable, STATE + '/sky.py'], stdout=sp.DEVNULL)
    if fonts('URW Gothic'): st.key(D + 'wm/preferences/titlebar-font', q('URW Gothic 12'))
    if fonts('Inter'): st.key(D + 'interface/font-name', q('Inter Medium 11'))
    st.key(D + 'background/picture-uri', q(GLib.filename_to_uri(STATE + '/sky/sarovar-sky.xml', None))); st.key(D + 'background/picture-options', q('zoom'))
    st.key('/org/nemo/preferences/date-font-choice', q('no-mono')); st.key('/org/nemo/window-state/sidebar-width', '192')
    Z = D + 'screensaver/'
    if fonts('URW Gothic'): st.key(Z + 'font-time', q('URW Gothic Book 88')); st.key(Z + 'font-date', q('URW Gothic Book 17'))
    st.key(Z + 'use-custom-format', 'true'); st.key(Z + 'time-format', q('%H:%M' if gget('org.cinnamon.desktop.interface', 'clock-use-24h') else '%-I:%M'))
    st.key(Z + 'date-format', q('%A, %-d %B')); st.key(Z + 'floating-widgets', 'false')
    ext = gget('org.cinnamon', 'enabled-extensions'); keep = [e for e in ext if 'transparent-panels' not in e and 'DesktopCube' not in e]
    if keep != ext: st.key(C + 'enabled-extensions', arr(keep))     # one repaints the bar, the other covers every window with the wallpaper at each workspace switch

    # ---- bar: one left panel holding the applets that were already in use ----
    applets = gget('org.cinnamon', 'enabled-applets')
    if not any(MENU in a for a in applets):
        pid, mon, _ = (gget('org.cinnamon', 'panels-enabled') or ['1:0:bottom'])[0].split(':')
        nid = gget('org.cinnamon', 'next-applet-id')
        rows = []
        for a in applets:                    # the built-in default list has no instance ids yet
            p, z, o, u, *i = a.split(':')
            if not i: i = [str(nid)]; nid += 1
            rows.append((p, z, int(o), u, i[0]))
        rows.sort(key=lambda r: (r[0] != 'panel' + pid, ['left', 'center', 'right'].index(r[1]), r[2]))
        tasks = ('grouped-window-list@', 'window-list@', 'panel-launchers@', 'icing', 'CobiWindowList')
        gone = tasks + ('menu@cinnamon', 'Cinnamenu', 'show-desktop@', 'cornerbar@', 'separator@', 'spacer@', 'windows-quick-list@')
        pinned = None
        for r in rows:
            f = f'{SPICES}/{r[3]}/{r[4]}.json'
            if r[3].startswith('grouped-window-list@') and pinned is None and os.path.exists(f): pinned = json.load(open(f)).get('pinned-apps', {}).get('value')
        if pinned is None: pinned = gget('org.cinnamon', 'favorite-apps')
        right, seen = [], set()
        for p, z, o, u, i in rows:
            if u in seen or any(g in u for g in gone): continue
            seen.add(u); right.append((u, i))
        cal = [x for x in right if x[0] == 'calendar@cinnamon.org']; right = [x for x in right if x not in cal]
        menu_id, list_id, sep_id = nid, nid + 1, nid + 2; nid += 3
        if not cal: cal = [('calendar@cinnamon.org', str(nid))]; nid += 1
        P = 'panel' + pid
        new = [f'{P}:left:0:{MENU}:{menu_id}', f'{P}:left:1:separator@cinnamon.org:{sep_id}', f'{P}:left:2:grouped-window-list@cinnamon.org:{list_id}'] + [f'{P}:right:{n}:{u}:{i}' for n, (u, i) in enumerate(right + cal)]
        A = '/usr/share/cinnamon/applets/'
        def spice(uuid, inst, **vals):
            f = f'{SPICES}/{uuid}/{inst}.json'; st.file(f); os.makedirs(os.path.dirname(f), exist_ok=True)
            d = json.load(open(f if os.path.exists(f) else f'{A}{uuid}/settings-schema.json'))
            for v in d.values():
                if isinstance(v, dict) and 'default' in v: v.setdefault('value', v['default'])
            for k, v in vals.items(): d[k]['value'] = v
            json.dump(d, open(f, 'w'), indent=4)
        spice('grouped-window-list@cinnamon.org', list_id, **{'pinned-apps': pinned})
        spice('calendar@cinnamon.org', cal[0][1], **{'use-custom-format': True, 'custom-format': '%H%n%M' if gget('org.cinnamon.desktop.interface', 'clock-use-24h') else '%I%n%M'})
        st.key(C + 'panel-zone-icon-sizes', q(json.dumps([dict(panelId=int(pid), left=40, center=40, right=22)])))
        st.key(C + 'panel-zone-symbolic-icon-sizes', q(json.dumps([dict(panelId=int(pid), left=22, center=22, right=17)])))
        st.key(C + 'panels-height', arr([f'{pid}:60'])); st.key(C + 'panels-enabled', arr([f'{pid}:{mon}:left']))
        st.key(C + 'next-applet-id', str(nid)); st.key(C + 'enabled-applets', arr(new))
    # ---- control panel: sits just before the clock and folds Wi-Fi, sound and power into one popup ----
    cur = gget('org.cinnamon', 'enabled-applets')
    if not any(CONTROL in a for a in cur):
        n = gget('org.cinnamon', 'next-applet-id'); out, done = [], False
        cal = next((a.split(':') for a in cur if ':calendar@cinnamon.org' in a), None)
        for a in cur:
            p, z, o, *r = a.split(':')
            if cal and (p, z) == (cal[0], cal[1]) and int(o) >= int(cal[2]): a = ':'.join([p, z, str(int(o) + 1), *r])
            out.append(a)
        side = [int(a.split(':')[2]) for a in cur if ':right:' in a]
        out.append(':'.join([cal[0], cal[1], cal[2]] if cal else [cur[0].split(':')[0], 'right', str(max(side or [0]) + 1)]) + f':{CONTROL}:{n}')
        st.key(C + 'next-applet-id', str(n + 1)); st.key(C + 'enabled-applets', arr(out))
    # ---- the menu can now sit on two bars, so its settings are filed by number: carry the old file over ----
    one = f'{SPICES}/{MENU}/{MENU}.json'; first = next((a.split(':')[4] for a in gget('org.cinnamon', 'enabled-applets') if f':{MENU}:' in a), None)
    if first and os.path.exists(one):
        if not os.path.exists(f'{SPICES}/{MENU}/{first}.json'): os.replace(one, f'{SPICES}/{MENU}/{first}.json')
        else: os.remove(one)
    # ---- a second screen gets a bar of its own; offered once, then the switch in the control panel's settings decides ----
    if not st.d.get('second') and monitors() > 1:
        st.d['second'] = True; st.save()
        for k in ('enabled-applets', 'panels-enabled', 'panels-height', 'next-applet-id', 'panel-zone-icon-sizes', 'panel-zone-symbolic-icon-sizes'): st.key(C + k, run('dconf', 'read', C + k) or run('gsettings', 'get', 'org.cinnamon', k))
        sp.run([sys.executable, f'{DATA}/cinnamon/applets/{CONTROL}/secondbar.py', 'on'])
    # ---- Super+L locks the screen; the developer console it opened is still there as Alt+F2, "lg" ----
    KB = 'org.cinnamon.desktop.keybindings'; lg = gget(KB, 'looking-glass-keybinding'); lock = gget(KB + '.media-keys', 'screensaver')
    if '<Super>l' in lg: st.key(D + 'keybindings/looking-glass-keybinding', arr([x for x in lg if x != '<Super>l']) if len(lg) > 1 else '@as []')
    if '<Super>l' not in lock: st.key(D + 'keybindings/media-keys/screensaver', arr(['<Super>l'] + lock))
    ext = gget('org.cinnamon', 'enabled-extensions')
    if MOTION not in ext: st.key(C + 'enabled-extensions', arr(ext + [MOTION]))
    if os.path.exists(HERE + '/apps.py'):
        os.makedirs(STATE, exist_ok=True); shutil.copy(HERE + '/apps.py', STATE + '/apps.py'); sp.run([sys.executable, STATE + '/apps.py', 'apply'])
    desk = gget('org.cinnamon', 'enabled-desklets')
    if not any(CLOCK in d for d in desk):
        x, y = 106, 780
        try:
            import gi; gi.require_version('Gdk', '3.0'); from gi.repository import Gdk
            m = Gdk.Display.get_default().get_primary_monitor() or Gdk.Display.get_default().get_monitor(0); g, s = m.get_geometry(), m.get_scale_factor()
            x, y = (g.x + 106) * s, (g.y + g.height - 292) * s
        except Exception: pass
        n = gget('org.cinnamon', 'next-desklet-id')
        st.key(C + 'next-desklet-id', str(n + 1)); st.key(C + 'enabled-desklets', arr(desk + [f'{CLOCK}:{n}:{x}:{y}']))

    # ---- terminal: a separate "Sarovar" profile, the old ones stay ----
    if has('gnome-terminal'):
        L = TERM + 'profiles:/'; T = f'{L}:{PROFILE}/'
        old = gget('org.gnome.Terminal.ProfilesList', 'list')
        P = {'visible-name': q('Sarovar'), 'use-theme-colors': 'false', 'use-theme-transparency': 'false', 'background-color': q('#071517'), 'foreground-color': q('#EEF3EC'), 'bold-color': q('#FFFFFF'),
             'cursor-colors-set': 'true', 'cursor-background-color': q('#DCA27A'), 'cursor-foreground-color': q('#071517'), 'cursor-shape': q('ibeam'), 'cell-height-scale': '1.15', 'scrollbar-policy': q('never'),
             'use-transparent-background': 'true', 'background-transparency-percent': '9', 'highlight-colors-set': 'true', 'highlight-background-color': q('#7A4A33'), 'highlight-foreground-color': q('#FFFFFF'),
             'default-size-columns': '104', 'default-size-rows': '28',
             'palette': arr('#11272A #E07A86 #8FD3B6 #E8C08F #7FB8C4 #F2AEB5 #A6E3D2 #E4ECE7 #5F857C #F09AA4 #A9E5CB #F3D2AA #9CCFDA #F9C6C6 #C2F0E3 #FFFFFF'.split())}
        if fonts('JetBrains Mono'): P.update({'use-system-font': 'false', 'font': q('JetBrains Mono Medium 12')})
        for k, v in P.items(): st.key(T + k, v)
        if PROFILE not in old: st.key(L + 'list', arr(old + [PROFILE]))
        st.key(L + 'default', q(PROFILE)); st.key(TERM + 'default-show-menubar', 'false')
        add_line(CONF + '/gtk-3.0/gtk.css', 'vte-terminal { padding: 16px 20px; } /* sarovar-theme */')
    if prompt:
        add_line(H + '/.bashrc', '[ -r ~/.local/share/sarovar-theme/prompt.sh ] && SAROVAR_STANDALONE=1 && . ~/.local/share/sarovar-theme/prompt.sh  # sarovar-theme')
    if again:      # a running desktop keeps old applet code and styles until told otherwise
        call = lambda m, *a: sp.run(['gdbus', 'call', '--session', '-d', 'org.Cinnamon', '-o', '/org/Cinnamon', '-m', 'org.Cinnamon.' + m, *a], capture_output=True, timeout=15)
        call('ReloadXlet', MENU, 'APPLET'); call('ReloadXlet', CONTROL, 'APPLET'); call('ReloadXlet', MOTION, 'EXTENSION'); call('ReloadXlet', CLOCK, 'DESKLET'); call('ReloadTheme')
    print('\nSarovar is on.' + (' (updated)' if again else ''))
    print('Undo at any time:  python3 ~/.local/share/sarovar-theme/sarovar.py uninstall')
    print('Open apps pick up the new look when reopened; logging out and in refreshes everything.')

def uninstall():
    st = State()
    if not st.d['keys']: raise SystemExit('Sarovar is not installed for this user.')
    if os.path.exists(STATE + '/apps.py'): sp.run([sys.executable, STATE + '/apps.py', 'remove'])
    if os.path.exists(STATE + '/fonts.py'): sp.run([sys.executable, STATE + '/fonts.py', 'off'])
    if os.path.exists(STATE + '/browsers.py') and not os.environ.get('REHEARSAL'): sp.run([sys.executable, STATE + '/browsers.py', 'remove'])
    sp.run(['pkill', '-u', str(os.getuid()), '-f', re.escape(STATE + '/gestures.py')])
    bar = f'{DATA}/cinnamon/applets/{CONTROL}/secondbar.py'
    if os.path.exists(bar): sp.run([sys.executable, bar, 'off'], stderr=sp.DEVNULL)
    bad = [k for k, v in reversed(st.d['keys']) if sp.run(['dconf', 'write', k, v] if v else ['dconf', 'reset', k]).returncode]      # one stubborn setting must not stop the rest
    for path, b in st.d['files']:
        if b: shutil.copy2(b, path)
        elif os.path.exists(path): os.remove(path)
    drop_lines(H + '/.bashrc', '# sarovar-theme'); drop_lines(CONF + '/gtk-3.0/gtk.css', '/* sarovar-theme */')
    A = DATA + '/applications'
    for f in (os.listdir(A) if os.path.isdir(A) else []):
        p = f'{A}/{f}'
        if f.endswith('.desktop') and os.path.isfile(p) and re.search(r'(?m)^X-Sarovar=1$', open(p, errors='replace').read()): os.remove(p)
    for d in (H + '/.themes/Sarovar', H + '/.themes/Sarovar-Daylight', DATA + '/icons/Sarovar-Daylight', H + '/.icons/Sarovar-Cursors', DATA + '/icons/Sarovar', f'{DATA}/cinnamon/applets/{MENU}', f'{DATA}/cinnamon/desklets/{CLOCK}', f'{DATA}/cinnamon/applets/{CONTROL}', f'{DATA}/cinnamon/extensions/{MOTION}', f'{SPICES}/{CONTROL}', f'{SPICES}/{MENU}', f'{SPICES}/{CLOCK}', STATE): shutil.rmtree(d, ignore_errors=True)
    print('Your previous desktop is back.')
    if bad: print('These settings could not be put back:', *bad, sep='\n  ')
    if os.path.exists('/etc/udev/rules.d/71-sarovar-touchpad.rules'): print('Touchpad swipes are separate. To undo them:  sudo bash gestures.sh remove  (in the folder you installed from)')
    if os.path.isdir('/usr/share/plymouth/themes/sarovar'): print('The startup screen is separate. To undo it:  sudo bash startup-screen.sh remove  (in the folder you installed from)')
    if os.path.isdir('/usr/share/themes/Sarovar-Login'): print('The login screen is separate. To undo it:  sudo bash login-screen.sh remove  (in the folder you installed from)')

if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'install': install('--prompt' in sys.argv)
    elif cmd == 'uninstall': uninstall()
    else: raise SystemExit('usage: sarovar.py install [--prompt] | uninstall')
