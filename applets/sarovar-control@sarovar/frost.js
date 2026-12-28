const { Clutter, Meta, GLib, GObject } = imports.gi;
const Applet = imports.ui.applet;
const Main = imports.ui.main;
const { blur } = require("./blur");

const SKIP = ["sarovar-menu", "grouped-window-list-thumbnail-menu"];
const RADIUS = 18;

// A blurred, rounded copy of whatever lies under this rectangle.
function glass(x, y, w, h, radius = RADIUS) {
    let r = Math.min(radius * global.ui_scale, w / 2, h / 2);
    let inner = new Clutter.Actor({ width: w, height: h, clip_to_allocation: true });
    let bg = Meta.X11BackgroundActor.new_for_display(global.display);
    bg.set_position(-x, -y); inner.add_child(bg);
    for (let a of global.get_window_actors())
        if (a.visible && a.x < x + w && a.x + a.width > x && a.y < y + h && a.y + a.height > y) {
            let c = new Clutter.Clone({ source: a });
            c.add_constraint(new Clutter.BindConstraint({ source: a, coordinate: Clutter.BindCoordinate.X, offset: -x }));
            c.add_constraint(new Clutter.BindConstraint({ source: a, coordinate: Clutter.BindCoordinate.Y, offset: -y }));
            inner.add_child(c);
        }
    inner.add_effect(blur(1, 0, w, h));
    let f = new Clutter.Actor({ name: "sarovar-glass", x, y, width: w, height: h, clip_to_allocation: true });
    f.add_child(inner); f.add_effect(blur(0, 1, w, h, r));
    f.connect("destroy", () => { inner.clear_effects(); f.clear_effects(); });      // hand the picture memory back now, not at some later clean-up
    return f;
}

// Frosted glass behind an applet popup: a blurred copy of the wallpaper and windows, alive only while it is open.
class Frost {
    constructor(menu) {
        this.menu = menu; this.key = "";
        this.sig = menu.actor.connect("notify::allocation", () => this.queue());
        this.gone = menu.actor.connect("destroy", () => { this.gone = 0; this.sig = 0; this.drop(); live.delete(this); menu._frosted = null; });
        menu.actor.add_style_class_name("sarovar-frost");
        this.queue();
    }
    queue() {
        if (this.idle) return;
        this.idle = GLib.idle_add(GLib.PRIORITY_HIGH_IDLE, () => { this.idle = 0; if (this.menu.isOpen) this.sync(); return false; });
    }
    sync() {
        let a = this.menu.actor, [w, h] = a.get_size().map(Math.round), [x, y] = this.menu._calculatePosition();
        x += a.margin_left; y += a.margin_top;
        if (w < 8 || h < 8) return;
        let key = [x, y, w, h].join();
        if (key === this.key) return;
        let first = !this.actor;
        if (this.actor) this.actor.destroy();
        this.key = key; this.actor = glass(x, y, w, h);
        a.get_parent().insert_child_below(this.actor, a);
        if (first) { this.actor.opacity = 0; this.actor.ease({ opacity: 255, duration: 150, mode: Clutter.AnimationMode.EASE_OUT_QUAD }); }
    }
    fade() {
        if (this.idle) { GLib.source_remove(this.idle); this.idle = 0; }
        let f = this.actor; this.actor = null; this.key = "";
        this.release();
        if (f) f.ease({ opacity: 0, duration: 130, mode: Clutter.AnimationMode.EASE_OUT_QUAD, onStopped: () => f.destroy() });
    }
    release() {
        if (this.sig) this.menu.actor.disconnect(this.sig);
        if (this.gone) this.menu.actor.disconnect(this.gone);
        this.sig = this.gone = 0;
    }
    drop() {
        if (this.idle) { GLib.source_remove(this.idle); this.idle = 0; }
        this.release();
        if (this.actor) { this.actor.destroy(); this.actor = null; }
    }
}

var live = new Set();
function enable() {
    let p = Applet.AppletPopupMenu.prototype;
    if (Object.prototype.hasOwnProperty.call(p, "open")) return;
    p.open = function (animate) {
        let was = this.isOpen;
        Object.getPrototypeOf(p).open.call(this, animate);
        if (was || !this.isOpen || this._frosted) return;
        let cls = this.actor.get_style_class_name() || "";
        if (SKIP.some(s => cls.includes(s))) return;
        try { this._frosted = new Frost(this); live.add(this._frosted); } catch (e) { global.logError(e); }
    };
    p.close = function (animate) {
        Object.getPrototypeOf(p).close.call(this, animate);
        if (this._frosted && !this.isOpen) { live.delete(this._frosted); this._frosted.fade(); this._frosted = null; }
    };
}
function disable() {
    let p = Applet.AppletPopupMenu.prototype;
    delete p.open; delete p.close;
    for (let f of live) { f.menu._frosted = null; f.menu.actor.remove_style_class_name("sarovar-frost"); f.drop(); }
    live.clear();
}

// Glass that follows one shape. `put` places it in the scene; `fade` is the actor whose opacity it copies.
class Pane {
    constructor(shape, radius, put, fade) {
        Object.assign(this, { shape, radius, put, fade }); this.key = "";
        this.sig = shape.connect("notify::allocation", () => this.queue());
        this.gone = shape.connect("destroy", () => { this.sig = this.gone = 0; this.drop(); });
        this.queue();
    }
    queue() { if (!this.idle) this.idle = GLib.idle_add(GLib.PRIORITY_HIGH_IDLE, () => { this.idle = 0; try { this.sync(); } catch (e) { global.logError(e); } return false; }); }
    sync() {
        if (!this.shape.mapped) return;
        let [x, y] = this.shape.get_transformed_position().map(Math.round), [w, h] = this.shape.get_size().map(Math.round), key = [x, y, w, h].join();
        if (w < 8 || h < 8 || key === this.key) return;
        if (this.actor) this.actor.destroy();
        this.key = key; this.actor = glass(x, y, w, h, this.radius);
        this.actor.connect("destroy", () => { this.actor = null; });
        if (this.fade) this.fade.bind_property("opacity", this.actor, "opacity", GObject.BindingFlags.SYNC_CREATE);
        this.put(this.actor);
    }
    drop() {
        if (this.idle) { GLib.source_remove(this.idle); this.idle = 0; }
        if (this.sig) this.shape.disconnect(this.sig);
        if (this.gone) this.shape.disconnect(this.gone);
        this.sig = this.gone = 0;
        if (this.actor) this.actor.destroy();
        this.key = "";
    }
}
