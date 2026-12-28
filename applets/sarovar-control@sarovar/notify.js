const { Clutter, GLib, GObject, Gtk, St } = imports.gi;
const Look = require("./look");
const Main = imports.ui.main;
const MT = imports.ui.messageTray;
const Glass = require("./frost");

// Notification cards: app name and time on top, a larger icon, clear buttons, frosted glass behind.
const HIDING = 3, SLIDE = 44;
let kept = null, card = null, use24 = () => true;

const pad = (n) => String(n).padStart(2, "0");
function ago(d) {
    let now = new Date(), s = Math.floor((now - d) / 1000);
    if (s < 60) return _("now");
    if (s < 3600) return _("%d min ago").format(Math.floor(s / 60));
    let h = d.getHours(), t = use24() ? `${pad(h)}:${pad(d.getMinutes())}` : `${h % 12 || 12}:${pad(d.getMinutes())} ${h < 12 ? "am" : "pm"}`;
    return d.toDateString() === now.toDateString() ? t : `${d.toLocaleFormat("%-d %b")}, ${t}`;
}

function dressIcon(n) {
    let i = n._icon;
    if (!(i instanceof St.Icon) || i._sn) return;
    i._sn = true;
    let name = i.icon_name || "", T = Gtk.IconTheme.get_default();
    if (/^xsi-dialog-(information|error)/.test(name) && n.source.app) {        // the app sent no icon: use its own
        let own = null; try { own = n.source.app.create_icon_texture(MT.Source.prototype.ICON_SIZE); } catch (e) { }
        if (own) { i.destroy(); n._icon = own; own._sn = true; n._table.add(own, { row: 0, col: 0, x_expand: false, y_expand: false, y_fill: false, y_align: St.Align.START }); return; }
    }
    if (!name || name.startsWith("/")) return;
    let plain = !name.endsWith("-symbolic") && !name.startsWith("xsi-"), info = plain ? T.lookup_icon(name, 48, 0) : null;
    if (info && ((info.get_filename() || "").includes("/Sarovar/") || !T.has_icon(name + "-symbolic"))) { i.icon_type = St.IconType.FULLCOLOR; return; }
    i.icon_size = 20; i.add_style_class_name("sn-glyph");
}

function dress(n) {
    let t = n._table;
    if (!n._snHead) {
        t.add_style_class_name("sn-card");
        n._snHead = new St.BoxLayout({ style_class: "sn-head" });
        n._snHead.add(new St.Label({ text: n.source.title || "", style_class: "sn-app" }), { expand: true });
        let time = new St.Label({ style_class: "sn-time" }); n._snHead.add(time);
        n._bannerBox.insert_child_at_index(n._snHead, 0);
        // the list applet talks to _timeLabel; answer in our own words
        n._timeLabel.destroy();
        let tell = () => { if (!n._destroyed) time.text = ago(n._timestamp); };
        n._timeLabel = { show: tell, hide: tell, clutter_text: { set_markup: tell } };
        n._titleLabel.add_style_class_name("sn-title");
        for (let c of t.get_children()) if (c instanceof St.Button) { c.add_style_class_name("sn-close"); c.y_align = Clutter.ActorAlign.START; }
    }
    n._timeLabel.hide();
    if (n._bodyUrlHighlighter) n._bodyUrlHighlighter.actor.add_style_class_name("sn-body");
    dressIcon(n);
}

class Card {
    constructor(tray, tint) {
        this.tray = tray; this.bin = tray._notificationBin; this.tint = tint; this.key = ""; this.sigs = [];
        const own = (k, f) => { let was = tray[k]; tray[k] = function (...a) { return f.call(this, () => was.apply(this, a)); }; };
        this.names = ["_showNotification", "_hideNotificationCompleted"];
        own("_showNotification", (go) => { go(); try { this.show(); } catch (e) { global.logError(e); } });
        own("_hideNotificationCompleted", (go) => { this.clear(); go(); });
        this.sigs.push([this.bin, this.bin.connect("notify::allocation", () => this.queue())]);
        this.sigs.push([global.display, global.display.connect("restacked", () => { this.key = ""; this.queue(); })]);
        this.sigs.push([global.display, global.display.connect("in-fullscreen-changed", () => this.queue())]);
    }
    show() {
        let b = this.bin; if (this.tray._notification) this.tray._notification._timeLabel.show();
        b.translation_x = SLIDE;
        b.ease({ translation_x: 0, duration: 280, mode: Clutter.AnimationMode.EASE_OUT_CUBIC });
        this.queue();
    }
    queue() {
        if (this.idle || !this.tray._notification) return;
        this.idle = GLib.idle_add(GLib.PRIORITY_HIGH_IDLE, () => { this.idle = 0; try { this.sync(); } catch (e) { global.logError(e); } return false; });
    }
    sync() {
        let n = this.tray._notification, b = this.bin;
        if (!n || n._destroyed || !b.visible || this.tray._notificationState === HIDING || this.tint() >= 1) return;
        let t = n._table, [tx, ty] = t.get_transformed_position(), [bx, by] = b.get_transformed_position(), dx = Math.round(tx - bx), dy = Math.round(ty - by);
        let [w, h] = t.get_size().map(Math.round), x = Math.round(b.x) + dx, y = Math.round(b.y) + dy;
        if (w < 8 || h < 8) return;
        let key = [x, y, w, h].join();
        if (key !== this.key) {
            this.drop(); this.key = key;
            let f = this.glass = Glass.glass(x, y, w, h);
            for (let [c, o] of [["X", dx], ["Y", dy]]) f.add_constraint(new Clutter.BindConstraint({ source: b, coordinate: Clutter.BindCoordinate[c], offset: o }));
            for (let p of ["opacity", "translation_x", "visible"]) b.bind_property(p, f, p, GObject.BindingFlags.SYNC_CREATE);
            b.get_parent().insert_child_below(f, b);
            t.style = `background-color: ${Look.glass(this.tint().toFixed(2))};`; this.table = t;
        }
        Main.uiGroup.set_skip_paint(this.glass, Main.uiGroup.get_skip_paint(b));       // stay hidden with the card over full-screen apps
    }
    drop() { if (this.glass) { Main.uiGroup.set_skip_paint(this.glass, false); this.glass.destroy(); this.glass = null; } this.key = ""; }
    clear() {
        if (this.idle) { GLib.source_remove(this.idle); this.idle = 0; }
        this.drop();
        let n = this.tray._notification; if (n && !n._destroyed && this.table === n._table) n._table.style = null;
        this.table = null; this.bin.translation_x = 0;
    }
    destroy() { this.clear(); for (let [o, s] of this.sigs) o.disconnect(s); for (let k of this.names) delete this.tray[k]; }
}

function enable(tint, clock24) {
    if (kept) return;
    use24 = clock24;
    let N = MT.Notification.prototype, S = MT.Source.prototype;
    const was = N.update; kept = { update: was, setUrgency: N.setUrgency, size: S.ICON_SIZE };
    S.ICON_SIZE = 36;
    N.update = function (...a) { was.apply(this, a); try { dress(this); } catch (e) { global.logError(e); } };
    N.setUrgency = function (u) { this.urgency = u; if (u === MT.Urgency.CRITICAL) this._table.add_style_class_name("sn-critical"); else this._table.remove_style_class_name("sn-critical"); };
    card = new Card(Main.messageTray, tint);
}
function disable() {
    if (!kept) return;
    let N = MT.Notification.prototype;
    N.update = kept.update; N.setUrgency = kept.setUrgency; MT.Source.prototype.ICON_SIZE = kept.size;
    card.destroy(); card = kept = null;
}
