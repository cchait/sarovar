#!/usr/bin/python3
"""Side bar on the second screen: `on` adds it, `off` takes it away. Lotus menu, that screen's windows and a clock."""
import sys, os, json, time, fcntl, subprocess as sp
from gi.repository import GLib
HERE = os.path.dirname(os.path.realpath(__file__)); TAG = os.path.basename(HERE).split('@')[1]
MENU, LIST, CAL = f'sarovar-menu@{TAG}', 'grouped-window-list@cinnamon.org', 'calendar@cinnamon.org'
SPICES = os.environ.get('XDG_CONFIG_HOME', os.path.expanduser('~/.config')) + '/cinnamon/spices'; C = '/org/cinnamon/'
def get(k): return GLib.Variant.parse(None, sp.run(['gsettings', 'get', 'org.cinnamon', k], capture_output=True, text=True, check=True).stdout.strip(), None, None).unpack()
def put(k, v): sp.run(['dconf', 'write', C + k, v], check=True)
arr = lambda v: GLib.Variant('as', v).print_(True); text = lambda v: GLib.Variant('s', v).print_(False)
split = lambda a: a.split(':')

def main(on):
    panels, applets = get('panels-enabled'), get('enabled-applets')
    first = next((split(a)[0][5:] for a in applets if f':{MENU}:' in a), None)
    if first is None: raise SystemExit('The Sarovar side bar is not in use.')
    mine = [split(a)[0][5:] for a in applets if f':{MENU}:' in a and split(a)[0][5:] != first]
    zones = ('panel-zone-icon-sizes', 'panel-zone-symbolic-icon-sizes'); sizes = {z: json.loads(get(z)) for z in zones}
    if on:
        if mine or any(split(p)[1] == '1' for p in panels): return     # there already, or that screen has a bar of its own
        side = next(split(p)[2] for p in panels if split(p)[0] == first); height = next((split(h)[1] for h in get('panels-height') if split(h)[0] == first), '60')
        new = str(max(int(split(p)[0]) for p in panels) + 1); n = get('next-applet-id')
        def copy(uuid, inst):                                           # start from the main bar's choices
            src = next((f'{SPICES}/{uuid}/{split(a)[4]}.json' for a in applets if a.startswith(f'panel{first}:') and f':{uuid}:' in a), '')
            if os.path.exists(src): open(f'{SPICES}/{uuid}/{inst}.json', 'w').write(open(src).read())
        copy(MENU, n); copy(LIST, n + 2); copy(CAL, n + 3)
        for z in zones:
            row = next((dict(r) for r in sizes[z] if str(r['panelId']) == first), None)
            if row: row['panelId'] = int(new); put(z, text(json.dumps([r for r in sizes[z] if str(r['panelId']) != new] + [row])))
        put('next-applet-id', str(n + 4)); put('panels-height', arr([h for h in get('panels-height') if split(h)[0] != new] + [f'{new}:{height}']))
        P = f'panel{new}'
        put('panels-enabled', arr(panels + [f'{new}:1:{side}'])); time.sleep(1.2)       # let the bar settle first, so its contents get the right size
        put('enabled-applets', arr(get('enabled-applets') + [f'{P}:left:0:{MENU}:{n}', f'{P}:left:1:separator@cinnamon.org:{n+1}', f'{P}:left:2:{LIST}:{n+2}', f'{P}:right:0:{CAL}:{n+3}']))
    else:
        for p in mine:
            gone = [split(a) for a in applets if split(a)[0] == 'panel' + p]
            applets = [a for a in applets if split(a)[0] != 'panel' + p]
            put('panels-enabled', arr([x for x in get('panels-enabled') if split(x)[0] != p])); put('enabled-applets', arr(applets))
            put('panels-height', arr([h for h in get('panels-height') if split(h)[0] != p]))
            for z in zones: sizes[z] = [r for r in sizes[z] if str(r['panelId']) != p]; put(z, text(json.dumps(sizes[z])))
            for a in gone:
                f = f'{SPICES}/{a[3]}/{a[4]}.json'
                if a[3] in (MENU, LIST, CAL) and os.path.exists(f): os.remove(f)
if __name__ == '__main__':
    if sys.argv[1:] not in (['on'], ['off']): raise SystemExit(__doc__)
    lock = open(os.path.realpath(__file__)); fcntl.flock(lock, fcntl.LOCK_EX)      # a quick on-off-on waits its turn
    main(sys.argv[1] == 'on')
