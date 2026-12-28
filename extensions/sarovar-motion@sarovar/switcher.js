const { St, Clutter, Pango, Cinnamon } = imports.gi;
const Main = imports.ui.main;
const Base = imports.ui.appSwitcher.appSwitcher;
const WindowUtils = imports.misc.windowUtils;
const Frost = require("./frost");
const M = Clutter.AnimationMode, PAD = 12, GAP = 14, HEAD = 34;

// Alt+Tab: live previews in their own shapes on frosted glass. Keep Alt held and type to narrow them down.
class Switcher {
    constructor(binding) {
        this._back = /backward/.test(binding.get_name()); this._text = ""; this._cards = [];
        Base.AppSwitcher.prototype._init.call(this, binding);
        try { this._build(); } catch (e) { this.destroy(); throw e; }       // never leave half a switcher on screen
    }
    _build() {
        this._all = this._windows.slice();
        let m = this._activeMonitor;
        this.actor = new St.Widget({ name: "sarovarSwitcher", reactive: true, opacity: 0, layout_manager: new Clutter.BinLayout(), x: m.x, y: m.y, width: m.width, height: m.height });
        this.box = new St.BoxLayout({ vertical: true, style_class: "sarovar-switcher", x_align: Clutter.ActorAlign.CENTER, y_align: Clutter.ActorAlign.CENTER, x_expand: true, y_expand: true });
        this.rows = new St.BoxLayout({ vertical: true }); this.hint = new St.Label({ style_class: "sarovar-switcher-hint", text: "" });
        this.box.add(this.rows); this.box.add(this.hint, { x_fill: false, x_align: St.Align.MIDDLE });
        this.actor.add_child(this.box); Main.uiGroup.add_actor(this.actor);
        this._setupModal();
    }
    _step(d) { let n = this._windows ? this._windows.length : 0; if (n) this._currentIndex = (this._currentIndex + d + n) % n; }
    _next() { this._step(1); this._mark(); }
    _previous() { this._step(-1); this._mark(); }
    _show() {
        this._initialDelayTimeoutId = 0; this._step(this._back ? -1 : 1);
        try { this._open(); } catch (e) { global.logError(e); this._activateSelected(); }
    }
    _open() {
        this._draw(); this._glass = new Frost.Pane(this.box, 24, (g) => Main.uiGroup.insert_child_below(g, this.actor), this.actor);
        this.actor.ease({ opacity: 255, duration: 110, mode: M.EASE_OUT_QUAD });
    }
    // the largest preview height at which every window still fits
    _plan() {
        let s = global.ui_scale, m = this._activeMonitor, W = m.width * .84, H = m.height * .78 - 60 * s, out = null;
        for (let h of [300, 260, 220, 190, 160, 135, 110, 90]) {
            h *= s; out = [[]]; let x = 0;
            for (let w of this._windows) {
                let r = w.get_buffer_rect(), k = Math.min(1.9, Math.max(.62, r.width / Math.max(1, r.height))), cw = Math.round(h * k), full = cw + (2 * PAD + GAP) * s;
                if (x + full > W && x) { out.push([]); x = 0; }
                out[out.length - 1].push([w, cw, h]); x += full;
            }
            if (out.length * (h + (HEAD + 2 * PAD + GAP) * s) <= H) break;
        }
        return out;
    }
    _draw() {
        this.rows.destroy_all_children(); this._cards = [];
        let s = global.ui_scale, i = 0;
        for (let line of this._windows.length ? this._plan() : []) {
            let row = new St.BoxLayout({ style_class: "sarovar-switcher-row" }); this.rows.add(row, { x_fill: false, x_align: St.Align.MIDDLE });
            for (let [w, cw, ch] of line) {
                let n = i++, b = new St.Button({ style_class: "sarovar-switcher-card", reactive: true, track_hover: true }), v = new St.BoxLayout({ vertical: true }), top = new St.BoxLayout({ style_class: "sarovar-switcher-head" });
                let app = this._tracker.get_window_app(w), ic = app ? app.create_icon_texture_for_window(22, w) : new St.Icon({ icon_name: "application-default-icon", icon_size: 22 });
                let t = new St.Label({ text: w.get_title() || (app ? app.get_name() : ""), style_class: "sarovar-switcher-title" }); t.clutter_text.ellipsize = Pango.EllipsizeMode.END;
                top.add(ic, { y_align: St.Align.MIDDLE, y_fill: false }); top.add(t, { expand: true, y_align: St.Align.MIDDLE, y_fill: false }); top.set_width(cw);
                let pic = new Clutter.Actor({ width: cw, height: ch, clip_to_allocation: true }), r = w.get_buffer_rect(), k = Math.min(cw / Math.max(1, r.width), ch / Math.max(1, r.height));
                for (let d of WindowUtils.createWindowClone(w, 0, 0, true, true)) {
                    let c = d.actor || d.clone; pic.add_child(c); c.set_position(Math.round((cw - r.width * k) / 2 + (d.x || 0) * k), Math.round((ch - r.height * k) / 2 + (d.y || 0) * k)); c.set_scale(k, k);
                }
                v.add(top); v.add(pic); b.set_child(v); if (w.minimized) pic.opacity = 150;
                b.connect("clicked", () => { this._currentIndex = n; this._activateSelected(); });
                b.connect("enter-event", () => { if (this._mouseActive) { this._currentIndex = n; this._mark(); } return false; });
                row.add(b); this._cards.push(b);
            }
        }
        this.hint.text = this._text ? (this._windows.length ? this._text : `Nothing open matches “${this._text}”`) : "Type to find a window";
        this._mark();
    }
    _mark() { this._cards.forEach((c, n) => { if (n === this._currentIndex) c.add_style_pseudo_class("selected"); else c.remove_style_pseudo_class("selected"); }); }
    _filter() {
        let was = this._windows[this._currentIndex], q = this._text.trim().toLowerCase().split(/\s+/);
        this._windows = this._all.filter(w => { let a = this._tracker.get_window_app(w), s = ((w.get_title() || "") + " " + (a ? a.get_name() : "")).toLowerCase(); return q.every(x => s.includes(x)); });
        let i = this._windows.indexOf(was); this._currentIndex = this._text || i < 0 ? 0 : i;
        this._draw();
    }
    _keyPressEvent(actor, event) {
        let sym = event.get_key_symbol(), mods = Cinnamon.get_event_state(event), act = global.display.get_keybinding_action(event.get_key_code(), mods);
        let ch = Clutter.keysym_to_unicode(sym), named = [Clutter.KEY_Escape, Clutter.KEY_Return, Clutter.KEY_KP_Enter, Clutter.KEY_Tab, Clutter.KEY_ISO_Left_Tab].includes(sym);
        if (this._initialDelayTimeoutId === 0 && !named && !(mods & Clutter.ModifierType.CONTROL_MASK)) {
            if (sym === Clutter.KEY_BackSpace) { if (this._text) { this._text = this._text.slice(0, -1); this._filter(); } return true; }
            let c = ch > 32 || (ch === 32 && this._text) ? String.fromCodePoint(ch) : "";
            if (c && /[\p{L}\p{N}\p{P} ]/u.test(c) && !/^SWITCH/.test(String(act)) && c !== "`") { this._disableHover(); this._text += c; this._filter(); return true; }
        }
        return Base.AppSwitcher.prototype._keyPressEvent.call(this, actor, event);
    }
    _keyReleaseEvent() {
        let mods = global.get_pointer()[2];
        if (!(mods & this._modifierMask)) { if (this._initialDelayTimeoutId !== 0) this._step(this._back ? -1 : 1); this._activateSelected(); }
        return true;
    }
    // another program holds the keyboard, so we would never hear Alt being let go: switch at once and leave nothing behind
    _failedGrabAction() { this._step(this._back ? -1 : 1); this._activateSelected(); }
    _activateSelected() { if (this._destroyed) return; if (!this._windows || !this._windows[this._currentIndex]) { this.destroy(); return; } Base.AppSwitcher.prototype._activateSelected.call(this); }
    _removeDestroyedWindow(w) {
        if (!this._all || !this._all.includes(w)) return;
        this._all = this._all.filter(x => x !== w); if (!this._all.length) { this.destroy(); return; }
        this._windows = this._windows.filter(x => x !== w); this._currentIndex = Math.max(0, Math.min(this._currentIndex, this._windows.length - 1));
        if (this._initialDelayTimeoutId === 0) this._draw();
    }
    _onWorkspaceSelected() { this._windows = this._all = Base.getWindowsForBinding(this._binding); this._text = ""; this._currentIndex = 0; if (!this._all.length) this._windows = this._all = []; this._draw(); }
    _updateList() { this._mark(); }
    _setCurrentWindow() {}
    _destroyActors() { this._drop(); }
    _hide() { let a = this.actor; a.reactive = false; this.box.reactive = false; a.ease({ opacity: 0, duration: 90, mode: M.EASE_OUT_QUAD, onStopped: () => this._drop() }); }
    _drop() { if (this._glass) { this._glass.drop(); this._glass = null; } if (this.actor) { this.actor.destroy(); this.actor = null; } }
    _onDestroy() { this._all = null; this._cards = []; if (Main.wm._sarovarSwitcher === this) Main.wm._sarovarSwitcher = null; }
}
// everything not written above comes from Cinnamon's own switcher
for (let k of Object.keys(Base.AppSwitcher.prototype)) if (k !== "_init" && !(k in Switcher.prototype)) Switcher.prototype[k] = Base.AppSwitcher.prototype[k];

function enable() {
    Main.wm._createAppSwitcher = function (binding) {
        if (global.settings.get_string("alttab-switcher-style") !== "icons+thumbnails") return Object.getPrototypeOf(this)._createAppSwitcher.call(this, binding);     // another style was chosen: leave it be
        if (!Base.getWindowsForBinding(binding).length) return;
        try { let s = new Switcher(binding); this._sarovarSwitcher = s._destroyed ? null : s; } catch (e) { global.logError(e); return Object.getPrototypeOf(this)._createAppSwitcher.call(this, binding); }
    };
}
function disable() { let s = Main.wm._sarovarSwitcher; if (s && !s._destroyed) s.destroy(); delete Main.wm._createAppSwitcher; delete Main.wm._sarovarSwitcher; }
