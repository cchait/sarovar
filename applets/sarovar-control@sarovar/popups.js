const { Atk, Clutter, Gtk, St } = imports.gi;
const Look = require("./look");
const Main = imports.ui.main;
const Modal = imports.ui.modalDialog;
const EndSession = imports.ui.endSessionDialog;
const Osd = imports.ui.osdWindow;
const { Pane } = require("./frost");

// Volume and brightness pop-up, and every centre-of-screen dialog: frosted glass, plus icons on the shutdown buttons.
const watched = new WeakSet();
let undo = null, panes = new Map(), tint = () => .6;

function patch(proto, name, make) {
    let own = Object.prototype.hasOwnProperty.call(proto, name), was = proto[name];
    proto[name] = make(was);
    undo.push(() => { if (own) proto[name] = was; else delete proto[name]; });
}
function drop(key) { let p = panes.get(key); if (p) { panes.delete(key); p.drop(); } }
function frost(key, shape, radius, put, fade) {
    drop(key);
    if (tint() >= 1) { shape.style = null; return; }
    shape.style = `background-color: ${Look.glass(tint().toFixed(2))};`;
    panes.set(key, new Pane(shape, radius, put, fade));
    if (!watched.has(shape)) { watched.add(shape); shape.connect("destroy", () => panes.delete(key)); }       // screens come and go, and take their pop-ups along
}
const safe = (f) => { try { f(); } catch (e) { global.logError(e); } };

const ICONS = () => [[_("Cancel"), "xsi-window-close"], [_("Suspend"), "xsi-weather-clear-night"], [_("Hibernate"), "xsi-drive-harddisk"], [_("Restart"), "xsi-reboot"], [_("Shut Down"), "xsi-shutdown"], [_("Log Out"), "xsi-log-out"], [_("Switch User"), "xsi-switch-user"]];
function illustrate(b, label) {
    let hit = ICONS().find(([t]) => t === label), name = hit && hit[1] + "-symbolic";
    if (!hit || !Gtk.IconTheme.get_default().has_icon(name)) return;
    let box = new St.BoxLayout({ vertical: true, style_class: "sp-choice" });
    box.add(new St.Icon({ icon_name: name, icon_type: St.IconType.SYMBOLIC, icon_size: 24 }), { x_align: St.Align.MIDDLE, x_fill: false });
    box.add(new St.Label({ text: label }), { x_align: St.Align.MIDDLE, x_fill: false });
    b.set_child(box); b.set_accessible_name(label); b.add_style_class_name("sp-button");
}

function enable(t) {
    if (undo) return;
    undo = []; tint = t;
    let O = Osd.OsdWindow.prototype;
    patch(O, "setLevel", (was) => function (v) {
        was.call(this, v);
        safe(() => {
            if (!this._spNum) { this._spNum = new St.Label({ style_class: "sp-num", y_align: Clutter.ActorAlign.CENTER }); this._hbox.add_child(this._spNum); this._hbox.add_style_class_name("sp-osd"); }
            this._spNum.visible = v != null; if (v != null) this._spNum.text = String(Math.round(v));
        });
    });
    patch(O, "show", (was) => function () {
        was.call(this);
        safe(() => { if (this.visible && !panes.has(this)) frost(this, this._hbox, 999, (g) => Main.uiGroup.insert_child_below(g, this), this); });
    });
    patch(O, "_reset", (was) => function () { safe(() => drop(this)); was.call(this); });

    patch(Modal.ModalDialog.prototype, "_fadeOpen", (was) => function () {
        was.call(this);
        safe(() => {
            let box = this.dialogLayout._dialog; box.add_style_class_name("sp-dialog");
            if (this._messageDialogContent && this._messageDialogContent.description === " ") this._messageDialogContent.description = null;
            frost(this, box, 22, (g) => this.insert_child_below(g, this._backgroundBin), this.dialogLayout);
            if (!this._spWatch) { this._spWatch = true; this.connect("closed", () => drop(this)); this.connect("destroy", () => drop(this)); }
        });
    });
    patch(EndSession.EndSessionDialog.prototype, "addButton", (was) => function (info) { let b = was.call(this, info); safe(() => { if (!this._applicationsSection.visible) illustrate(b, info.label); }); return b; });
}
function disable() {
    if (!undo) return;
    for (let f of undo.reverse()) f();
    undo = null;
    for (let k of [...panes.keys()]) drop(k);
    for (let w of (Main.osdWindowManager ? Main.osdWindowManager._osdWindows : [])) if (w._spNum) { w._spNum.destroy(); w._spNum = null; w._hbox.remove_style_class_name("sp-osd"); w._hbox.style = null; }
}
