#!/usr/bin/python3
"""Three-finger swipes on the touchpad: left/right change workspace, up shows all workspaces, down shows all windows.
Reads the touchpad only (never the keyboard), and only after gestures.sh has allowed it.   gestures.py --test FILE replays recorded events."""
import fcntl, os, re, struct, sys, time
SLOT, X, Y, TRACK = 0x2f, 0x35, 0x36, 0x39
EV = struct.Struct('llHHi')
JS = dict(left='Main.wm.actionMoveWorkspaceRight()', right='Main.wm.actionMoveWorkspaceLeft()', up='Main.overview.visible ? Main.overview.hide() : Main.expo.visible || Main.expo.show()', down='Main.expo.visible ? Main.expo.hide() : Main.overview.visible || Main.overview.show()')
class Swipes:
    """Feed it raw events; it calls fire(direction) once per three-finger swipe."""
    def __init__(s, w, h, fire, slot=lambda: 0): s.now = slot; s.w, s.h, s.fire, s.slot, s.f, s.start, s.done = w, h, fire, 0, {}, None, False
    def event(s, typ, code, val):
        if typ == 0 and code == 3:                      # the system dropped events: a lifted finger may have been missed, so forget them all
            s.f.clear(); s.start = None; s.done = True; s.slot = s.now(); return
        if typ == 3:
            if code == SLOT: s.slot = val
            elif code == TRACK:
                if val < 0: s.f.pop(s.slot, None)
                else: s.f[s.slot] = [None, None]
                s.start = None                          # the number of fingers changed: measure afresh
                if not s.f: s.done = False              # a new swipe needs every finger lifted first
                if len(s.f) > 3: s.done = True
            elif code in (X, Y): s.f.setdefault(s.slot, [None, None])[code - X] = val
        elif typ == 0 and len(s.f) == 3 and not s.done:
            p = list(s.f.values())
            if any(v is None for q in p for v in q): return
            if s.start is None: s.start = {k: list(v) for k, v in s.f.items()}; return
            d = [((s.f[k][0] - v[0]) / s.w, (s.f[k][1] - v[1]) / s.h) for k, v in s.start.items() if k in s.f]
            if len(d) < 3: s.start = None; return
            dx, dy = (sum(q[i] for q in d) / 3 for i in (0, 1))
            if max(abs(dx), abs(dy) * .8) < .13: return
            side = abs(dx) > abs(dy)
            if not all((q[0] * dx > 0) if side else (q[1] * dy > 0) for q in d): return     # a pinch, not a swipe
            s.done = True; s.fire(('right' if dx > 0 else 'left') if side else ('down' if dy > 0 else 'up'))
def touchpad():
    for b in open('/proc/bus/input/devices').read().split('\n\n'):
        n = re.search(r'Name="([^"]*)"', b); e = re.search(r'\b(event\d+)\b', b)
        if n and e and re.search('touchpad|trackpad', n[1], re.I): yield '/dev/input/' + e[1]
def main():
    from gi.repository import Gio, GLib
    lock = open(os.path.join(GLib.get_user_runtime_dir(), 'sarovar-gestures.lock'), 'w')
    try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: raise SystemExit('already running')      # two would move two workspaces at a time
    def connect():
        """The touchpad and its size, or why not."""
        path = next(touchpad(), None)
        if not path: return 'no touchpad here'
        try: fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
        except PermissionError: return 'not allowed to read the touchpad yet: sudo bash ' + os.path.dirname(os.path.realpath(__file__)) + '/gestures.sh'
        except OSError as e: return str(e)
        try:
            span = []
            for a in (X, Y): _, lo, hi, *_r = struct.unpack('6i', fcntl.ioctl(fd, 0x80184540 + a, bytes(24))); span.append(max(1, hi - lo))
            return fd, span
        except OSError as e: os.close(fd); return str(e)
    bus = Gio.bus_get_sync(Gio.BusType.SESSION)
    call = lambda *a: bus.call_sync(*a, None, Gio.DBusCallFlags.NO_AUTO_START, 1500, None)
    def fire(way):
        try:
            if call('org.cinnamon.ScreenSaver', '/org/cinnamon/ScreenSaver', 'org.cinnamon.ScreenSaver', 'GetActive', None).unpack()[0]: return
        except GLib.Error: pass
        try: call('org.Cinnamon', '/org/Cinnamon', 'org.Cinnamon', 'Eval', GLib.Variant('(s)', (JS[way] + '; 1',)))
        except GLib.Error as e: print(e.message, file=sys.stderr)
    tries, seen = 0, False
    while True:                                         # early at login, or after sleep, the touchpad can be missing for a while
        got = connect()
        if isinstance(got, str):
            tries += 1
            if not seen and tries > 12: raise SystemExit(got)
            time.sleep(5); continue
        fd, span = got; tries, seen = 0, True; s = Swipes(*span, fire, lambda: struct.unpack('6i', fcntl.ioctl(fd, 0x80184540 + SLOT, bytes(24)))[0]); s.slot = s.now(); loop = GLib.MainLoop()
        def read(*_):
            try: b = os.read(fd, EV.size * 64)
            except BlockingIOError: return True
            except OSError: b = b''
            if not b: loop.quit(); return False         # the touchpad went away
            for i in range(0, len(b) - EV.size + 1, EV.size): s.event(*EV.unpack_from(b, i)[2:])
            return True
        GLib.io_add_watch(fd, GLib.PRIORITY_DEFAULT, GLib.IOCondition.IN | GLib.IOCondition.HUP | GLib.IOCondition.ERR, read); loop.run(); os.close(fd); time.sleep(1)
if __name__ == '__main__': main()
