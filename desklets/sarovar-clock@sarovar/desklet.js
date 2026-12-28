const { St, GLib, Gio, Clutter, Pango, CinnamonDesktop } = imports.gi;
const Desklet = imports.ui.desklet;
const AppletManager = imports.ui.appletManager;
const Util = imports.misc.util;
const PopupMenu = imports.ui.popupMenu;
const Main = imports.ui.main;
const { Declined, once, dayLink } = require("./declined");
const GOA = "org.gnome.OnlineAccounts", GOA_PATH = "/org/gnome/OnlineAccounts";

const MAX_EVENTS = 4;

class SarovarClock extends Desklet.Desklet {
    constructor(metadata, id) {
        super(metadata, id);
        this._path = metadata.path;
        this._box = new St.BoxLayout({ vertical: true });
        this._time = new St.Label({ style_class: "sarovar-clock-time" });
        this._date = new St.Label({ style_class: "sarovar-clock-date" });
        this._agenda = new St.BoxLayout({ vertical: true, style_class: "sarovar-agenda" });
        this._box.add(this._time); this._box.add(this._date); this._box.add(this._agenda);
        this.setContent(this._box);
        this._ids = [];
        this._no = new Declined(() => { if (!this._gone) this._collect(); });
        this._em = null; this._emId = 0; this._events = []; this._google = null; this._shown = "";

        this._iface = new Gio.Settings({ schema_id: "org.cinnamon.desktop.interface" });
        this._clock = new CinnamonDesktop.WallClock();
        this._watch(this._clock, "notify::clock", () => this._update());
        this._watch(this._iface, "changed::clock-use-24h", () => { this._shown = ""; this._update(); });
        this._menu.addAction("Calendar accounts…", () => this._openAccounts());

        this._goaSub = Gio.DBus.session.signal_subscribe(GOA, null, null, null, null, Gio.DBusSignalFlags.NONE, () => this._checkGoogle());
        this._checkGoogle();
        this._retry = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 2, () => {
            this._attach();
            if (this._em) { this._retry = 0; return false; }
            return true;
        });
        this._update();
    }

    _watch(obj, sig, fn) { this._ids.push([obj, obj.connect(sig, fn)]); }
    _openAccounts() { Util.spawnCommandLine("gnome-online-accounts-gtk"); }

    _checkGoogle() {
        Gio.DBus.session.call(GOA, GOA_PATH, "org.freedesktop.DBus.ObjectManager", "GetManagedObjects", null, null, Gio.DBusCallFlags.NONE, 5000, null, (c, res) => {
            if (this._gone) return;
            try {
                let [objs] = c.call_finish(res).recursiveUnpack();
                this._google = Object.values(objs).some(o => {
                    let a = o["org.gnome.OnlineAccounts.Account"];
                    return a && a.ProviderType === "google" && !a.CalendarDisabled;
                });
            } catch (e) { this._google = null; }   // no accounts service: show the clock alone
            this._render();
        });
    }

    // The panel calendar already talks to the calendar service; share its data instead of polling twice.
    _attach() {
        let a = AppletManager.getRunningInstancesForUuid("calendar@cinnamon.org")[0];
        let em = a ? a.events_manager : null;
        if (em === this._em) return;
        if (this._em && this._emId) { try { this._em.disconnect(this._emId); } catch (e) {} }
        this._em = em; this._emId = 0;
        if (em) { this._emId = em.connect("events-updated", () => this._collect()); this._collect(); }
    }

    _collect() {
        let em = this._em, now = GLib.DateTime.new_now_local();
        if (!em) return;
        let m = em.current_month_year;   // ignore updates while another month is being browsed
        if (m && (m.get_month() !== now.get_month() || m.get_year() !== now.get_year())) return;
        let seen = {}, out = [];
        for (let d = 0; d < 2; d++) {
            let day = now.add_days(d), key = GLib.DateTime.new_local(day.get_year(), day.get_month(), day.get_day_of_month(), 0, 0, 0).to_unix();
            let list = em.events_by_date[key];
            if (!list) continue;
            for (let ev of list.get_event_list()) {
                if (seen[ev.id] || this._no.has(ev.id)) continue;
                seen[ev.id] = 1;
                out.push({ day: d, allDay: ev.all_day, start: ev.start, end: ev.end, title: ev.summary, color: ev.color, id: ev.id });
            }
        }
        this._events = once(out);
        this._render();
    }

    _render() {
        let now = GLib.DateTime.new_now_local(), h24 = this._iface.get_boolean("clock-use-24h"), rows = [];
        let live = this._events.filter(e => e.day > 0 || e.allDay || e.end.compare(now) > 0)
            .sort((a, b) => a.day - b.day || (b.allDay ? 1 : 0) - (a.allDay ? 1 : 0) || a.start.compare(b.start)).slice(0, MAX_EVENTS);
        for (let e of live) {
            let t = e.allDay ? "All day" : e.start.compare(now) <= 0 && e.day === 0 ? "Now" : e.start.format(h24 ? "%H:%M" : "%-I:%M %p");
            rows.push([e.day ? `Tomorrow ${e.allDay ? "" : t}`.trim() : t, e.title || "Untitled", /^#[0-9a-fA-F]{6}/.test(e.color || "") ? e.color.slice(0, 7) : "#dca27a", e]);
        }
        let hint = !rows.length && this._google === false, sig = JSON.stringify([rows.map(r => [r[0], r[1], r[2], r[3].id, r[3].start.to_unix(), r[3].end.to_unix()]), hint, this._google]);
        if (sig === this._shown) return;
        this._shown = sig;
        this._agenda.destroy_all_children();
        for (let [when, title, color, ev] of rows) {
            let r = new St.BoxLayout({ style_class: "sarovar-event" });
            r.add(new St.Bin({ style: `background-color: ${color}; border-radius: 4px; width: 7px; height: 7px;` }), { y_align: St.Align.MIDDLE, y_fill: false });
            r.add(new St.Label({ text: when, style_class: "sarovar-event-time" }), { y_align: St.Align.MIDDLE, y_fill: false });
            let l = new St.Label({ text: title, style_class: "sarovar-event-title" });
            l.clutter_text.ellipsize = Pango.EllipsizeMode.END;
            r.add(l, { y_align: St.Align.MIDDLE, y_fill: false });
            let b = new St.Button({ style_class: "sarovar-event-button", reactive: true, track_hover: true, x_align: St.Align.START });
            b.set_child(r);
            b.connect("clicked", () => this._showEvent(ev));
            this._agenda.add(b, { x_fill: false, x_align: St.Align.START });
        }
        if (hint) {
            let b = new St.Button({ label: "Connect Google Calendar", style_class: "sarovar-connect", reactive: true, track_hover: true, x_align: St.Align.START });
            b.connect("clicked", () => this._openAccounts());
            this._agenda.add(b, { x_fill: false, x_align: St.Align.START });
        } else if (!rows.length && this._google) this._agenda.add(new St.Label({ text: "Nothing else today or tomorrow", style_class: "sarovar-event-time" }));
        // grow upwards, so the block keeps its place above the bottom edge
        let n = this._agenda.get_n_children();
        this.actor.translation_y = n > 1 ? -(n - 1) * 29 * global.ui_scale : 0;
    }

    // ---- event details ----
    _showEvent(ev) {
        if (this._card) { let same = this._cardId === ev.id; this._closeCard(); if (same) return; }
        let card = new PopupMenu.PopupMenu(this._box, St.Side.LEFT);
        this._cards = this._cards || new PopupMenu.PopupMenuManager(this);
        this._cards.addMenu(card);
        Main.uiGroup.add_actor(card.actor);
        card.actor.hide();
        card.actor.add_style_class_name("sarovar-card");
        this._card = card; this._cardId = ev.id;
        let box = new St.BoxLayout({ vertical: true, style_class: "sarovar-card-box" });
        card.box.add(box);
        const line = (text, cls, max) => {
            let l = new St.Label({ text, style_class: cls });
            l.clutter_text.line_wrap = true;
            l.clutter_text.line_wrap_mode = Pango.WrapMode.WORD_CHAR;
            l.clutter_text.ellipsize = Pango.EllipsizeMode.NONE;
            box.add(l);
            return l;
        };
        let t = this._iface.get_boolean("clock-use-24h") ? "%H:%M" : "%-I:%M %p", day = ev.start.format("%A, %-d %B");
        line(ev.title || "Untitled", "sarovar-card-title");
        line(ev.allDay ? `${day}  ·  All day` : `${day}  ·  ${ev.start.format(t)} – ${ev.end.format(t)}`, "sarovar-card-time");
        let more = line("Loading details…", "sarovar-card-meta");
        let foot = new St.BoxLayout({ style_class: "sarovar-card-foot" });
        const button = (label, cls, url) => {
            let b = new St.Button({ label, style_class: cls, reactive: true, track_hover: true, can_focus: true });
            b.connect("clicked", () => { this._closeCard(); Gio.AppInfo.launch_default_for_uri(typeof url === "function" ? url() : url, null); });
            return b;
        };
        let account = "";
        foot.add(button("Open in Google Calendar", "sarovar-connect", () => dayLink(ev.start, account)));
        box.add(foot);
        card.connect("open-state-changed", (m, open) => { if (!open && this._card === card) this._closeCard(); });
        card.open(true);

        let proc;
        try {
            proc = Gio.Subprocess.new(["/usr/bin/python3", this._path + "/eventinfo.py", ev.id], Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE);
        } catch (e) { more.hide(); return; }
        proc.communicate_utf8_async(null, null, (p, res) => {
            let d = null;
            try { d = JSON.parse(p.communicate_utf8_finish(res)[1]); } catch (e) {}
            if (this._card !== card) return;
            if (!d) { more.set_text("More details aren’t available here"); return; }
            account = d.account || "";
            let meta = [d.calendar, d.people > 1 ? `${d.people} people` : ""].filter(s => s).join("  ·  ");
            if (meta) more.set_text(meta); else more.hide();
            box.remove_actor(foot);
            if (d.location && !d.location.startsWith("http")) line(d.location, "sarovar-card-text");
            if (d.description) line(d.description.length > 420 ? d.description.slice(0, 420).trimEnd() + "…" : d.description, "sarovar-card-text");
            box.add(foot);
            if (/^https:\/\//.test(d.join)) foot.insert_child_at_index(button("Join meeting", "sarovar-join", d.join), 0);
        });
    }

    _closeCard() {
        let c = this._card;
        if (!c) return;
        this._card = null; this._cardId = null;
        c.close(false);
        this._cards.removeMenu(c);
        GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE, () => { try { c.destroy(); } catch (e) {} return false; });
    }

    on_desklet_clicked(event) {
        let a = AppletManager.getRunningInstancesForUuid("calendar@cinnamon.org")[0];
        if (a && this._google !== false) a.menu.toggle();
    }

    _update() {
        let now = GLib.DateTime.new_now_local();
        this._time.set_text(now.format(this._iface.get_boolean("clock-use-24h") ? "%H:%M" : "%-I:%M"));
        this._date.set_text(now.format("%A, %-d %B") + (this._focus ? `  ·  Focus, ${this._focus} min left` : ""));
        this._attach();
        let day = now.get_day_of_month();
        if (this._day !== day) { this._day = day; if (this._em) this._collect(); }
        this._render();
    }

    setFocus(n) { this._focus = n; this._update(); }

    on_desklet_removed() {
        this._gone = true;
        this._no.destroy();
        this._closeCard();
        if (this._goaSub) { Gio.DBus.session.signal_unsubscribe(this._goaSub); this._goaSub = 0; }
        for (let [o, i] of this._ids) o.disconnect(i);
        this._ids = [];
        if (this._retry) { GLib.source_remove(this._retry); this._retry = 0; }
        if (this._em && this._emId) { try { this._em.disconnect(this._emId); } catch (e) {} }
        this._em = null;
    }
}
function main(metadata, id) { return new SarovarClock(metadata, id); }
