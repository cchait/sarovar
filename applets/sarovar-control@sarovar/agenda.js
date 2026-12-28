const { St, Clutter, GLib, Gio, Pango } = imports.gi;
const Main = imports.ui.main;
const { Declined, once, dayLink } = require("./declined");

// The calendar pop-up's left side: what is coming up over two weeks, or the chosen day, with a way into calls.
const DAYS = 14, MOST = 9, SOON = 15 * 60;
const midnight = (d) => GLib.DateTime.new_local(d.get_year(), d.get_month(), d.get_day_of_month(), 0, 0, 0);


class Agenda {
    constructor(applet, path, h24) {
        this.applet = applet; this.path = path; this.h24 = h24; this.links = new Map(); this.sigs = []; this.items = [];
        let old = this.old = applet.event_list.actor, em = this.em = applet.events_manager;
        this.actor = new St.BoxLayout({ vertical: true, style_class: "sa-main" });
        this.title = new St.Label({ style_class: "sa-title" }); this.actor.add(this.title);
        this.scroll = new St.ScrollView({ style_class: "sa-scroll", hscrollbar_policy: St.PolicyType.NEVER, vscrollbar_policy: St.PolicyType.AUTOMATIC });
        this.list = new St.BoxLayout({ vertical: true, style_class: "sa-list" }); this.scroll.add_actor(this.list); this.actor.add(this.scroll, { expand: true, x_fill: true, y_fill: true });
        this.no = new Declined(() => { if (!this.dead) { this._keep(); this.draw(); this._dots(); } });
        old.get_parent().insert_child_at_index(this.actor, 0);
        const quiet = () => { if (old.visible) old.visible = false; this.actor.visible = em.is_active(); };
        this._on(old, "notify::visible", quiet); quiet();
        this._on(em, "events-updated", () => { if (!this.soon) this.soon = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 60, () => { this.soon = 0; if (!this.dead) { this._keep(); this.draw(); } return false; }); });      // they arrive in bursts of a hundred
        this._on(em, "has-calendars-changed", () => { quiet(); this.draw(); });
        this._on(applet._calendar, "selected-date-changed", () => this.draw());
        this._on(applet.menu, "open-state-changed", (m, open) => { if (open) { quiet(); this.draw(); this._tick(); } });
        this.actor.connect("destroy", () => { this.dead = true; this._free(); });       // the calendar applet went away and took us with it
        // the dots under each date follow the same rule
        let no = this.no; em.get_colors_for_date = function (d) { let c = Object.getPrototypeOf(this).get_colors_for_date.call(this, d); if (!c) return c; let l = this.events_by_date[midnight(GLib.DateTime.new_from_unix_local(d.getTime() / 1000)).to_unix()]; return l ? once(l.get_event_list().filter(e => !no.has(e.id))).map(e => e.color) : c; };
        this._keep(); this.draw(); this._dots();
    }
    _dots() { try { this.applet._calendar._update(false); } catch (e) {} }
    _on(o, s, f) { this.sigs.push([o, o.connect(s, f)]); }
    _tick() { if (!this.timer) this.timer = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 30, () => { if (this.dead || !this.applet.menu.isOpen) { this.timer = 0; return false; } this.draw(); return true; }); }

    // the store only holds the month on show, so remember the coming days when it has them
    _keep() {
        let now = GLib.DateTime.new_now_local(), m = this.em.current_month_year;
        if (!m || m.get_month() !== now.get_month() || m.get_year() !== now.get_year()) return;
        let seen = new Set(), out = [], day0 = midnight(now);
        for (let d = 0; d < DAYS; d++) {
            let day = day0.add_days(d), l = this.em.events_by_date[midnight(day).to_unix()]; if (!l) continue;
            for (let e of l.get_event_list()) if (!seen.has(e.id) && !this.no.has(e.id)) { seen.add(e.id); out.push({ e, day }); }
        }
        this.items = once(out, (x) => x.e);
    }

    draw() {
        if (this.dead) return;
        let now = GLib.DateTime.new_now_local(), t = now.to_unix(), today = this.applet._calendar.todaySelected(), rows, title;
        if (today) { title = "Coming up"; rows = this.items.filter(x => x.e.end.to_unix() > t && x.day.to_unix() >= midnight(now).to_unix() - 86400).slice(0, MOST); }
        else {
            let d = midnight(GLib.DateTime.new_from_unix_local(this.applet._calendar.getSelectedDate().getTime() / 1000)), l = this.em.events_by_date[d.to_unix()];
            title = d.format("%A, %-d %B"); rows = l ? once(l.get_event_list().filter(e => !this.no.has(e.id))).map(e => ({ e, day: d })) : [];
        }
        let sig = JSON.stringify([title, rows.map(x => [x.e.id, x.e.modified, x.day.to_unix(), this._when(x.e, t), this.links.get(x.e.id) || 0, this._near(x.e, t)]), this.h24(), midnight(now).to_unix()]);
        if (sig === this.sig) return; this.sig = sig;
        this.title.text = title; this.list.destroy_all_children(); this._ask(rows);
        if (!rows.length) {
            this.list.add(new St.Label({ text: today ? "Nothing in the next two weeks" : "Nothing planned", style_class: "sa-none" }));
            return;
        }
        let head = "", tomorrow = midnight(now).add_days(1).to_unix();
        for (let { e, day } of rows) {
            let u = day.to_unix(), h = !today ? "" : u < tomorrow ? "Today" : u === midnight(GLib.DateTime.new_from_unix_local(tomorrow + 3600)).to_unix() ? "Tomorrow" : day.format("%A, %-d %B");
            if (h && h !== head) this.list.add(new St.Label({ text: h, style_class: "sa-head" })); head = h;
            this._row(e, day, t);
        }
    }
    _near(e, t) { return !e.all_day && e.start.to_unix() - t < SOON && e.end.to_unix() > t; }
    _when(e, t) {
        if (e.all_day) return "All day";
        let f = this.h24() ? "%H:%M" : "%-I:%M %p", left = Math.ceil((e.start.to_unix() - t) / 60), span = `${e.start.format(f)} – ${e.end.format(f)}`;
        return span + (e.end.to_unix() <= t ? "" : left <= 0 ? "  ·  now" : left < 60 ? `  ·  in ${left} min` : "");
    }
    _row(e, day, t) {
        let r = new St.BoxLayout({ style_class: "sa-row" }), colour = /^#[0-9a-fA-F]{6}/.test(e.color || "") ? e.color.slice(0, 7) : "#dca27a", near = this._near(e, t);
        let b = new St.Button({ style_class: "sa-event", reactive: true, track_hover: true, can_focus: true, x_fill: true, x_align: St.Align.START }), l = new St.BoxLayout({ style_class: "sa-event-in" }), txt = new St.BoxLayout({ vertical: true });
        l.add(new St.Bin({ style: `background-color: ${colour}; border-radius: 2px; width: 4px; min-height: 32px;` }), { y_align: St.Align.MIDDLE, y_fill: false });
        for (let [s, c] of [[e.summary || "Untitled", "sa-name"], [this._when(e, t), near ? "sa-when near" : "sa-when"]]) { let x = new St.Label({ text: s, style_class: c }); x.clutter_text.ellipsize = Pango.EllipsizeMode.END; txt.add(x); }
        l.add(txt, { expand: true, y_align: St.Align.MIDDLE, y_fill: false }); b.set_child(l); b.set_accessible_name(`${e.summary || "Untitled"}, ${this._when(e, t)}`);
        b.connect("clicked", () => this._open(dayLink(day, (this.links.get(e.id) || {}).account)));
        r.add(b, { expand: true, x_fill: true });
        let link = (this.links.get(e.id) || {}).join;
        if (link && e.end.to_unix() > t) { let j = new St.Button({ label: "Join", style_class: near ? "sa-join near" : "sa-join", reactive: true, track_hover: true, can_focus: true }); j.connect("clicked", () => this._open(link)); r.add(j, { y_align: St.Align.MIDDLE, y_fill: false }); }
        this.list.add(r, { x_fill: true });
    }
    _open(url) { this.applet.menu.close(); try { Gio.AppInfo.launch_default_for_uri(url, global.create_app_launch_context()); } catch (e) { Main.notifyError("Could not open the calendar", e.message); } }
    _ask(rows) {
        let now = new Map(rows.map(x => [x.e.id, x.e.modified]));
        for (let [i, l] of this.links) if (now.has(i) ? l.of !== now.get(i) : this.links.size > 60) this.links.delete(i);      // edited since, or long out of sight
        let ids = [...now.keys()].filter(i => !this.links.has(i)).slice(0, 12); if (!ids.length) return;
        for (let i of ids) this.links.set(i, { of: now.get(i) });
        try {
            let p = Gio.Subprocess.new(["/usr/bin/python3", this.path + "/eventinfo.py", "--links", ...ids], Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE);
            p.communicate_utf8_async(null, null, (o, r) => { try { for (let [i, u] of Object.entries(JSON.parse(o.communicate_utf8_finish(r)[1]))) this.links.set(i, { join: /^https:\/\//.test(u.join) ? u.join : "", account: u.account, of: now.get(i) }); } catch (e) { for (let i of ids) this.links.delete(i); return; } this.draw(); });
        } catch (e) {}
    }
    _free() {
        this.no.destroy(); for (let [o, i] of this.sigs) { try { o.disconnect(i); } catch (e) {} } this.sigs = [];
        for (let k of ["timer", "soon"]) if (this[k]) { GLib.source_remove(this[k]); this[k] = 0; }
        this.links.clear(); this.items = [];
    }
    destroy() {
        this._free(); delete this.em.get_colors_for_date;
        if (!this.dead) { this._dots(); this.dead = true; this.actor.destroy(); this.old.visible = this.em.is_active(); }
    }
}
