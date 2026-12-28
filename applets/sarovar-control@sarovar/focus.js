const { St, Clutter, GLib, Gio } = imports.gi;
const Main = imports.ui.main;
const DeskletManager = imports.ui.deskletManager;
const M = Clutter.AnimationMode;
const clock = () => { let d = DeskletManager.definitions.find(x => x.desklet && x.desklet._uuid === "sarovar-clock@sarovar"); return d ? d.desklet : null; };

// Focus mode: alerts off, everything but the current window dimmed, and the time left on the big clock.
// `keep` remembers what alerts were set to, so a restart in the middle never leaves them off.
var Focus = class {
    constructor(notif, keep, minutes, changed, chime) {
        Object.assign(this, { notif, keep, minutes, changed, chime }); this.sigs = []; this.on = false;
        if (keep.get() !== "") this._alerts(false);
    }
    _alerts(start) {
        if (start) { this.keep.set(this.notif.get_boolean("display-notifications") ? "on" : "off"); this.notif.set_boolean("display-notifications", false); return; }
        if (this.keep.get() === "on") this.notif.set_boolean("display-notifications", true);
        this.keep.set("");
    }
    toggle() { this.on ? this.stop() : this.start(); }
    start() {
        if (this.on) return;
        this.on = true; this.end = GLib.get_monotonic_time() + this.minutes() * 60e6; this._alerts(true);
        this.dim = new Clutter.Actor({ name: "sarovar-focus", opacity: 0, reactive: false, background_color: new Clutter.Color({ red: 1, green: 10, blue: 10, alpha: 255 }) });
        this.dim.add_constraint(new Clutter.BindConstraint({ source: global.stage, coordinate: Clutter.BindCoordinate.SIZE })); global.window_group.add_child(this.dim);
        let later = () => { if (!this.idle) this.idle = GLib.idle_add(GLib.PRIORITY_HIGH_IDLE, () => { this.idle = 0; this._place(); return false; }); };
        for (let [o, s] of [[global.display, "notify::focus-window"], [global.display, "restacked"], [global.window_manager, "switch-workspace"], [global.window_manager, "map"]]) this.sigs.push([o, o.connect(s, later)]);
        this._place(); this._tell(); this.tick = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 5, () => { if (GLib.get_monotonic_time() >= this.end) { this.tick = 0; this.stop(true); return false; } this._tell(); return true; });
    }
    left() { return this.on ? Math.max(1, Math.ceil((this.end - GLib.get_monotonic_time()) / 60e6)) : 0; }
    _tell() { let n = this.left(); if (n === this.said) return; this.said = n; let c = clock(); if (c && c.setFocus) c.setFocus(n); this.changed(); }
    _place() {
        if (!this.dim) return;
        let w = global.display.focus_window, a = w && !w.is_override_redirect() && w.get_window_type() !== 1 ? w.get_compositor_private() : null;
        if (a && a.get_parent() === global.window_group) global.window_group.set_child_below_sibling(this.dim, a);
        let to = a ? 135 : 0; if (this.to !== to) { this.to = to; this.dim.ease({ opacity: to, duration: 320, mode: M.EASE_OUT_QUAD }); }
    }
    stop(done) {
        if (!this.on) return;
        this.on = false; if (this.tick) GLib.source_remove(this.tick); if (this.idle) GLib.source_remove(this.idle); this.tick = this.idle = 0;
        for (let [o, i] of this.sigs) o.disconnect(i); this.sigs = [];
        let d = this.dim; this.dim = null; this.to = undefined; d.ease({ opacity: 0, duration: 260, mode: M.EASE_OUT_QUAD, onStopped: () => d.destroy() });
        this._alerts(false); this._tell();
        if (done === true) { this.chime(); Main.notify("Focus time is over", "Alerts are back on. A good moment to stretch."); }
    }
};
