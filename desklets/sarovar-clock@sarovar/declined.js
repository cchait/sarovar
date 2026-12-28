const { GLib, Gio } = imports.gi;
// Meetings you declined, or that were called off. Google keeps those and hides them; so do we. calsync.py writes the list.
const FILE = GLib.build_filenamev([GLib.get_user_cache_dir(), "sarovar", "declined.json"]);
// The same thing listed by two calendars (two holiday calendars, or one meeting in two accounts) is shown once.
// Repeats inside a single calendar are left alone: those were put there on purpose.
var once = function (list, get = (x) => x) {
    let kept = new Map();
    return list.filter(x => {
        let e = get(x), all = e.all_day || e.allDay, name = (e.summary || e.title || "").trim().toLowerCase().replace(/\s+/g, " "); if (all) name = name.replace(/ day$/, "");
        let key = [name, e.start.to_unix(), e.end.to_unix()].join("|"), from = String(e.id).split(":")[0], was = kept.get(key);
        if (was === undefined) { kept.set(key, from); return true; }
        return was === from;
    });
};
var dayLink = (d, account) => d.format("https://calendar.google.com/calendar/r/day/%Y/%-m/%-d") + (account ? "?authuser=" + encodeURIComponent(account) : "");

var Declined = class {
    constructor(changed) {
        this._gone = new Set(); this._kept = new Set(); this._read();
        GLib.mkdir_with_parents(GLib.path_get_dirname(FILE), 0o700);
        try { this._mon = Gio.File.new_for_path(FILE).monitor_file(Gio.FileMonitorFlags.WATCH_MOVES, null); } catch (e) { global.logError(e); return; }      // out of file watches: the list is simply read once
        this._id = this._mon.connect("changed", () => { if (!this._t) this._t = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 150, () => { this._t = 0; this._read(); changed(); return false; }); });
    }
    _read() { try { let d = JSON.parse(imports.byteArray.toString(GLib.file_get_contents(FILE)[1])); this._gone = new Set(d.gone); this._kept = new Set(d.kept); } catch (e) {} }
    has(id) { id = String(id); return this._gone.has(id) || (!this._kept.has(id) && this._gone.has(id.slice(0, id.lastIndexOf(":")))); }      // one date, or its whole series
    destroy() { if (this._mon) { this._mon.disconnect(this._id); this._mon.cancel(); this._mon = null; } if (this._t) { GLib.source_remove(this._t); this._t = 0; } }
};
