#!/usr/bin/python3
"""Print the details of one calendar event as JSON, or with --links the meeting links of several. Reads the desktop's own calendar store; no network access of its own."""
import sys, json, re, html, signal
import gi
signal.alarm(30)            # never wait for a stuck calendar service for good
gi.require_version('EDataServer', '1.2'); gi.require_version('ECal', '2.0'); gi.require_version('ICalGLib', '3.0')
from gi.repository import EDataServer, ECal, ICalGLib

def plain(s):
    s = re.sub(r'(?i)<br\s*/?>|</p>|</li>', '\n', s or ''); s = html.unescape(re.sub(r'<[^>]+>', '', s))
    s = re.sub(r'-::~:~::[\s\S]*?(-::~:~::[^\n]*-|$)', '', s)      # Google's auto-added meeting block
    return re.sub(r'\n{3,}', '\n\n', s).strip()

REG, CLIENTS = None, {}
def owner(source):
    """The Google account an event belongs to, but only when there are several to choose between."""
    def google(s):
        while s:
            if s.has_extension(EDataServer.SOURCE_EXTENSION_COLLECTION):
                c = s.get_extension(EDataServer.SOURCE_EXTENSION_COLLECTION); return c.get_identity() or '' if c.get_backend_name() == 'google' else ''
            s = REG.ref_source(s.get_parent()) if s.get_parent() else None
        return ''
    every = {google(s) for s in REG.list_sources(EDataServer.SOURCE_EXTENSION_COLLECTION)} - {''}
    return google(source) if len(every) > 1 else ''
def info(ident):
    global REG
    src, _, rest = ident.partition(':')
    REG = REG or EDataServer.SourceRegistry.new_sync(None); source = REG.ref_source(src)
    if not source: return None
    if src not in CLIENTS: CLIENTS[src] = ECal.Client.connect_sync(source, ECal.ClientSourceType.EVENTS, 10, None)
    client = CLIENTS[src]
    comp = None
    tries = [(rest, None)]
    if ':' in rest: tries.insert(0, tuple(rest.rsplit(':', 1)))
    for uid, rid in tries:
        for r in ((rid, None) if rid else (None,)):
            try:
                res = client.get_object_sync(uid, r, None)
                comp = res[1] if isinstance(res, tuple) else res
            except Exception: comp = None
            if comp: break
        if comp: break
    if not comp: return None
    desc_raw, loc = comp.get_description() or '', comp.get_location() or ''
    props, people = {}, 0
    p = comp.get_first_property(ICalGLib.PropertyKind.ANY_PROPERTY)
    while p:
        n = (p.get_property_name() or '').upper()
        if n == 'ATTENDEE': people += 1
        elif n.startswith('X-GOOGLE-CONFERENCE') or n == 'URL': props[n] = p.get_value_as_string()
        p = comp.get_next_property(ICalGLib.PropertyKind.ANY_PROPERTY)
    m = re.search(r'https://(?:meet\.google\.com/[\w-]+|[\w.-]*zoom\.us/[^\s"<>]+|teams\.(?:microsoft|live)\.com/[^\s"<>]+)', ' '.join([props.get('X-GOOGLE-CONFERENCE', ''), loc, html.unescape(desc_raw)]))
    return dict(location=plain(loc), description=plain(desc_raw)[:900], people=people, join=m[0] if m else '', calendar=source.get_display_name(), account=owner(source))
if sys.argv[1] == '--links':
    out = {}
    for i in sys.argv[2:]:
        try: d = info(i) or {}
        except Exception: d = {}
        out[i] = dict(join=d.get('join', ''), account=d.get('account', ''))
    print(json.dumps(out))
else:
    d = info(sys.argv[1])
    if not d: raise SystemExit(1)
    print(json.dumps(d))
