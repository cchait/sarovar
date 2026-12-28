// A drawn battery: real level, a bolt while the cable is in, rose when low.
const { St, Clutter, Gio } = imports.gi;
const Cairo = imports.cairo;
const Look = require("./look");

const UP = "org.freedesktop.UPower", DEV = "/org/freedesktop/UPower/devices/DisplayDevice";
const PALE = [.827, .890, .863], MINT = [.56, .88, .72], COPPER = [.93, .70, .52], ROSE = [.93, .47, .53];

// Listens to the system's own battery service. cb gets { present, pct, plugged, charging, full, mins }.
var Power = class {
    constructor(cb) {
        this.cb = cb; this.now = null; this.p = []; this.c = new Gio.Cancellable();
        for (let [path, face] of [[DEV, UP + ".Device"], ["/org/freedesktop/UPower", UP]])
            Gio.DBusProxy.new_for_bus(Gio.BusType.SYSTEM, Gio.DBusProxyFlags.NONE, null, UP, path, face, this.c, (o, r) => {
                let x; try { x = Gio.DBusProxy.new_for_bus_finish(r); } catch (e) { return; }
                if (this.gone) return;
                this[path === DEV ? "dev" : "up"] = x; this.p.push([x, x.connect("g-properties-changed", () => this.read())]); this.read();
            });
    }
    read() {
        if (this.gone || !this.dev || !this.up) return;
        let g = (x, k, d) => { let v = x.get_cached_property(k); return v ? v.deep_unpack() : d; };
        let st = g(this.dev, "State", 0), plugged = !g(this.up, "OnBattery", false), secs = Number(g(this.dev, st === 1 ? "TimeToFull" : "TimeToEmpty", 0));
        this.now = { present: g(this.dev, "IsPresent", false) && g(this.dev, "Type", 0) === 2, pct: Math.round(g(this.dev, "Percentage", 0)), plugged, charging: plugged && st === 1, full: plugged && st === 4, mins: Math.round(secs / 60) };
        this.cb(this.now);
    }
    destroy() { this.gone = true; this.c.cancel(); for (let [x, id] of this.p) x.disconnect(id); this.p = []; }
};

var words = (s) => {
    let m = s.mins, t = m >= 60 ? `${Math.floor(m / 60)} h ${m % 60} min` : `${m} min`;
    return `${s.pct}%` + (s.charging ? (m ? `  ·  full in ${t}` : "  ·  charging") : s.full ? "  ·  charged" : s.plugged ? "  ·  plugged in" : m ? `  ·  ${t} left` : "  ·  on battery");
};

var Icon = class {
    constructor(cls) {
        this.actor = new St.DrawingArea({ style_class: cls, width: 26 * global.ui_scale, height: 14 * global.ui_scale });
        this.actor.set_pivot_point(.5, .5); this.actor.connect("repaint", (a) => this._draw(a)); this.s = null;
    }
    set(s) {
        let was = this.s; this.s = s; this.actor.queue_repaint();
        if (was && s.plugged && !was.plugged && this.actor.mapped) {           // a small nod when the cable goes in
            this.actor.remove_all_transitions();
            this.actor.ease({ scale_x: 1.28, scale_y: 1.28, duration: 170, mode: Clutter.AnimationMode.EASE_OUT_QUAD, onComplete: () => this.actor.ease({ scale_x: 1, scale_y: 1, duration: 420, mode: Clutter.AnimationMode.EASE_OUT_BACK }) });
        }
    }
    _draw(a) {
        let cr = a.get_context(), k = a.get_surface_size()[0] / 26, s = this.s; if (!s) { cr.$dispose(); return; }
        let box = (x, y, w, h, r) => { cr.newSubPath(); cr.arc(x + w - r, y + r, r, -Math.PI / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, Math.PI / 2); cr.arc(x + r, y + h - r, r, Math.PI / 2, Math.PI); cr.arc(x + r, y + r, r, Math.PI, 1.5 * Math.PI); cr.closePath(); };
        let d = Look.day(), ink = (c, o = 1) => { if (d) c = c === PALE ? [.12, .29, .27] : c[0] === 1 && c[2] === 1 ? c : c.map(v => v * .62); cr.setSourceRGBA(c[0], c[1], c[2], o); }, low = !s.plugged && s.pct <= 20, c = s.plugged ? MINT : low ? (s.pct <= 10 ? ROSE : COPPER) : PALE;
        cr.scale(k, k);
        ink(low || s.plugged ? c : PALE, .75); cr.setLineWidth(1.3); box(1.65, 1.65, 20.7, 10.7, 3.4); cr.stroke();
        box(23.4, 4.8, 1.7, 4.4, .85); cr.fill();
        let w = 17 * Math.max(.0, Math.min(100, s.pct)) / 100; if (s.pct > 0) w = Math.max(w, 2);
        ink(c); cr.save(); box(3.5, 3.5, 17, 7, 1.8); cr.clip(); cr.rectangle(3.5, 3.5, w, 7); cr.fill(); cr.restore();
        if (s.plugged) {
            let bolt = () => { cr.moveTo(13.7, .6); cr.lineTo(8.3, 7.7); cr.lineTo(11.5, 7.7); cr.lineTo(10.3, 13.4); cr.lineTo(15.7, 6.3); cr.lineTo(12.5, 6.3); cr.closePath(); };
            cr.setLineJoin(Cairo.LineJoin.ROUND);
            cr.setOperator(Cairo.Operator.CLEAR); bolt(); cr.setLineWidth(3); cr.strokePreserve(); cr.fill();
            cr.setOperator(Cairo.Operator.OVER); ink([1, 1, 1]); bolt(); cr.fill();
        }
        cr.$dispose();
    }
};
