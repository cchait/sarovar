#!/usr/bin/python3
"""Asks every online calendar for news now, instead of once an hour. Changes nothing itself.
Prints a fingerprint of what is stored, early and again when slow ones have answered; a new fingerprint means something changed."""
import hashlib, json, os, time
import gi
gi.require_version('EDataServer', '1.2'); gi.require_version('ECal', '2.0'); gi.require_version('ICalGLib', '3.0')
from gi.repository import ECal, EDataServer as E, GLib, ICalGLib
def me(s, c):
    """The addresses that mean "you" in this calendar."""
    out = set()
    try: v = c.get_backend_property_sync('cal-email-address', None); out.add(v if isinstance(v, str) else v[-1])
    except (GLib.Error, TypeError, IndexError): pass
    if s.has_extension(E.SOURCE_EXTENSION_AUTHENTICATION): out.add(s.get_extension(E.SOURCE_EXTENSION_AUTHENTICATION).get_user())
    return {x.lower() for x in out if x and '@' in x}
def off(comp, who):
    """Called off by the organiser, or declined by you: Google keeps these and hides them."""
    if comp.get_status() == ICalGLib.PropertyStatus.CANCELLED: return True
    p = comp.get_first_property(ICalGLib.PropertyKind.ATTENDEE_PROPERTY)
    while p:
        if (p.get_attendee() or '').lower().removeprefix('mailto:') in who and (p.get_parameter_as_string('PARTSTAT') or '').upper() == 'DECLINED': return True
        p = comp.get_next_property(ICalGLib.PropertyKind.ATTENDEE_PROPERTY)
    return False
def ident(u, comp):
    """The same name Cinnamon gives an event."""
    i = ECal.Component.new_from_icalcomponent(comp.clone()).get_id(); return ':'.join(x for x in (u, i.get_uid(), i.get_rid()) if x)
FILE = os.path.join(GLib.get_user_cache_dir(), 'sarovar', 'declined.json')
def known():
    try: d = json.load(open(FILE)); return set(d['gone']), set(d['kept'])
    except (OSError, ValueError, KeyError, TypeError): return set(), set()
def save(gone, kept):
    """Only event names (ids), no titles. "kept" are single dates still on in a series that is otherwise declined."""
    new = json.dumps(dict(gone=sorted(gone), kept=sorted(kept)))
    try:
        if open(FILE).read() == new: return
    except OSError: pass
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    with open(os.open(FILE + '.new', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w') as f: f.write(new)
    os.replace(FILE + '.new', FILE)
import signal; signal.alarm(45)            # a stalled network must not hold up the next try
reg = E.SourceRegistry.new_sync(None); live = []; mine = {}; away = set()
for s in sorted(reg.list_enabled(E.SOURCE_EXTENSION_CALENDAR), key=lambda x: x.get_uid()):
    if not s.get_extension(E.SOURCE_EXTENSION_CALENDAR).get_selected(): continue
    try:
        c = ECal.Client.connect_sync(s, ECal.ClientSourceType.EVENTS, 3, None); live.append((s.get_uid(), c)); mine[s.get_uid()] = me(s, c)
        if c.check_refresh_supported(): c.refresh_sync(None)
    except GLib.Error:                      # offline or signed out: try again next time
        if s.get_uid() not in mine: away.add(s.get_uid())
def stamp():
    h = hashlib.sha1(); gone, kept = set(), set(); whole = bool(live)      # of the events themselves, so an edit, a new one and a deleted one all show
    for u, c in live:
        h.update(u.encode())
        try: all_ = c.get_object_list_sync('#t', None)[1]
        except GLib.Error: whole = False; continue
        for x in sorted(e.as_ical_string() for e in all_): h.update(x.encode())
        dates = []
        for e in all_:
            i = ident(u, e)
            if off(e, mine[u]): gone.add(i)
            elif e.get_first_property(ICalGLib.PropertyKind.RECURRENCEID_PROPERTY): dates.append(i)
        kept.update(i for i in dates if i.rsplit(':', 1)[0] in gone)
    if whole:
        old = known(); save(gone | {i for i in old[0] if i.split(':')[0] in away}, kept | {i for i in old[1] if i.split(':')[0] in away})
    return h.hexdigest()[:16]
for wait in (1.6, 5.4):
    time.sleep(wait); print(stamp(), flush=True)
