const { Clutter, Meta } = imports.gi;
const Main = imports.ui.main;
const Switcher = require("./switcher");
const M = Clutter.AnimationMode;
// Cinnamon falls through to its "...Done" step for an effect name it does not know. We give it one, animate there, then let it finish.
const NAME = "sarovar", KEYS = ["map", "close", "minimize"];
const DONE = { _mapWindowDone: "_mapping", _destroyWindowDone: "_destroying", _minimizeWindowDone: "_minimizing", _unminimizeWindowDone: "_unminimizing" };
let ids = [], on = false, busy = new Map();

const rest = (a) => { a.translation_x = a.translation_y = 0; };
const PLAY = {
    _mapWindowDone(a, k, end) {
        let o = a.opacity, big = a.width * a.height > 900000;
        a.set_pivot_point(.5, .5); a.set_scale(big ? .98 : .965, big ? .98 : .965); a.translation_y = 14; a.opacity = 0; a.show();
        a.ease({ opacity: o, duration: 150 * k, mode: M.EASE_OUT_QUAD });
        a.ease({ scale_x: 1, scale_y: 1, translation_y: 0, duration: 260 * k, mode: M.EASE_OUT_CUBIC, onStopped: end });
    },
    _destroyWindowDone(a, k, end) {
        a.set_pivot_point(.5, .5);
        a.ease({ opacity: 0, scale_x: .965, scale_y: .965, translation_y: 8, duration: 150 * k, mode: M.EASE_OUT_QUAD, onStopped: end });
    },
    _minimizeWindowDone(a, k, end) {
        let [ok, g] = a.meta_window.get_icon_geometry(), r = a.meta_window.get_buffer_rect();
        if (!ok) { a.set_pivot_point(.5, .5); a.ease({ opacity: 0, scale_x: .92, scale_y: .92, duration: 180 * k, mode: M.EASE_OUT_QUAD, onStopped: end }); return; }
        a.set_pivot_point(0, 0);
        a.ease({ opacity: 0, duration: 250 * k, mode: M.EASE_IN_CUBIC });
        a.ease({ scale_x: g.width / Math.max(1, a.width), scale_y: g.height / Math.max(1, a.height), translation_x: g.x - r.x, translation_y: g.y - r.y, duration: 270 * k, mode: M.EASE_IN_OUT_CUBIC, onStopped: end });
    },
    _unminimizeWindowDone(a, k, end) {
        let [ok, g] = a.meta_window.get_icon_geometry(), r = a.meta_window.get_buffer_rect();
        if (ok) { a.set_pivot_point(0, 0); a.set_scale(g.width / Math.max(1, a.width), g.height / Math.max(1, a.height)); a.translation_x = g.x - r.x; a.translation_y = g.y - r.y; }
        else { a.set_pivot_point(.5, .5); a.set_scale(.94, .94); }
        a.opacity = 0; a.show();
        a.ease({ opacity: 255, duration: 170 * k, mode: M.EASE_OUT_QUAD });
        a.ease({ scale_x: 1, scale_y: 1, translation_x: 0, translation_y: 0, duration: 290 * k, mode: M.EASE_OUT_CUBIC, onStopped: end });
    }
};

function names() {
    if (!on) return;
    for (let k of KEYS) { let f = `desktop_effects_${k}_type`; if (Main.wm[f] !== "none") Main.wm[f] = NAME; }
}
function init() {}
function enable() {
    on = true;
    for (let [fn, set] of Object.entries(DONE)) {
        let type = "desktop_effects_" + (fn.includes("destroy") ? "close" : fn.startsWith("_min") ? "minimize" : "map") + "_type";
        Main.wm[fn] = function (cwm, actor) {
            let orig = Object.getPrototypeOf(this)[fn];
            // second arrival: our motion ended, or Cinnamon wants it over now
            if (!this[set].has(actor) || busy.get(actor) === fn || this[type] !== NAME) { busy.delete(actor); try { orig.call(this, cwm, actor); } finally { if (!actor.is_finalized || !actor.is_finalized()) rest(actor); } return; }
            busy.set(actor, fn);
            let end = () => { if (busy.get(actor) === fn && this[set].has(actor)) this[fn](cwm, actor); };
            try { PLAY[fn](actor, this.window_effect_multiplier || 1, end); } catch (e) { global.logError(e); end(); }
        };
    }
    for (let k of ["desktop-effects", "desktop-effects-map", "desktop-effects-close", "desktop-effects-minimize", "desktop-effects-workspace", "desktop-effects-on-menus", "desktop-effects-on-dialogs", "desktop-effects-change-size", "window-effect-speed"]) ids.push(global.settings.connect("changed::" + k, names));
    names(); Switcher.enable();
}
function disable() {
    on = false; Switcher.disable();
    for (let [a, fn] of [...busy]) { try { Main.wm[fn](global.window_manager, a); } catch (e) { global.logError(e); } }      // finish what is moving, or a closing window would never go away
    ids.forEach(i => global.settings.disconnect(i)); ids = [];
    for (let fn of Object.keys(DONE)) delete Main.wm[fn];
    busy.clear();
    Main.wm.onSettingsChanged(global.settings, "desktop-effects-map");
}
