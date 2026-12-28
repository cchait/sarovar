const { St, Clutter, GLib, Gio, Cinnamon, Meta } = imports.gi;
const Applet = imports.ui.applet;
const PopupMenu = imports.ui.popupMenu;
const Settings = imports.ui.settings;
const AppFavorites = imports.ui.appFavorites;
const Look = require("./look");
const Main = imports.ui.main;
const Util = imports.misc.util;
const GnomeSession = imports.misc.gnomeSession;
const ScreenSaver = imports.misc.screenSaver;
const Tooltips = imports.ui.tooltips;

const EndSession = imports.ui.endSessionDialog;
const Search = require("./search");
const { blur } = require("./blur");

const ICON = 32;

/* Newer systemd answers "inhibited" instead of "yes" to CanReboot/CanPowerOff while an app keeps the computer awake.
   cinnamon-session reads that as "no", so its dialog loses Restart and Shut Down. The block is cinnamon-session's own
   and it drops it before restarting, so offer both buttons when no other program is blocking shutdown. */
var PowerFix = {
    enable() {
        PowerFix.users = (PowerFix.users || 0) + 1;       // one menu on each screen may be using it
        let proto = EndSession.EndSessionDialog.prototype;
        if (proto._sarovarOriginal) return;
        let original = proto._sarovarOriginal = proto._getCapabilities;
        proto._getCapabilities = function (result, error) {
            if (error || !result || (result[0][1] && result[0][2])) return original.call(this, result, error);
            PowerFix.query((stop, restart) => {
                if (!this._dialogProxy) return;          // closed meanwhile
                let caps = [...result[0]];
                caps[1] = caps[1] || stop; caps[2] = caps[2] || restart;
                original.call(this, [caps], null);
            });
        };
    },
    disable() {
        if (--PowerFix.users > 0) return;
        let proto = EndSession.EndSessionDialog.prototype;
        if (proto._sarovarOriginal) { proto._getCapabilities = proto._sarovarOriginal; delete proto._sarovarOriginal; }
    },
    query(done) {
        let lock = new Gio.Settings({ schema_id: "org.cinnamon.desktop.lockdown" });
        if (lock.get_boolean("disable-log-out")) { done(false, false); return; }
        let ask = (method) => new Promise((ok, fail) => Gio.DBus.system.call("org.freedesktop.login1", "/org/freedesktop/login1",
            "org.freedesktop.login1.Manager", method, null, null, Gio.DBusCallFlags.NONE, 3000, null,
            (c, r) => { try { ok(c.call_finish(r).deep_unpack()[0]); } catch (e) { fail(e); } }));
        Promise.all([ask("ListInhibitors"), ask("CanPowerOff"), ask("CanReboot")]).then(([list, off, reboot]) => {
            let blocks = list.filter(i => i[3].startsWith("block") && i[0].split(":").includes("shutdown"));
            let onlyOurs = blocks.length > 0 && blocks.every(i => i[1] === GLib.get_user_name() && i[2] === "user session inhibited");
            done(onlyOurs && off === "inhibited", onlyOurs && reboot === "inhibited");
        }).catch(e => { global.logError("sarovar-menu: " + e.message); done(false, false); });
    }
};

class SarovarMenu extends Applet.IconApplet {
    constructor(metadata, orientation, panelHeight, instanceId) {
        super(orientation, panelHeight, instanceId);
        this.setAllowedLayout(Applet.AllowedLayout.BOTH);
        this.set_applet_icon_name("sarovar-lotus");
        this.set_applet_tooltip("Menu");
        this._orientation = orientation;

        this.settings = new Settings.AppletSettings(this, metadata.uuid, instanceId);
        this.settings.bind("overlay-key", "overlayKey", () => this._bindKey());
        this.settings.bind("menu-width", "menuWidth");
        this.settings.bind("menu-opacity", "menuOpacity");
        this.settings.bind("text-size", "textSize");

        this._session = new GnomeSession.SessionManager();
        this._saver = new ScreenSaver.ScreenSaverProxy();
        this._favs = AppFavorites.getAppFavorites();
        this._rows = [];
        this._sel = -1;
        this._showAll = false;
        this._files = new Search.Files(); this._later = 0; this._opened = null; this._gone = null;

        this.menuManager = new PopupMenu.PopupMenuManager(this);
        this._buildMenu(orientation);
        this._bindKey();
        PowerFix.enable();
        this._favId = this._favs.connect("changed", () => { if (this.menu.isOpen) this._refresh(); });
    }

    _bindKey() {
        Main.keybindingManager.addXletHotKey(this, "overlay-key", this.overlayKey, () => {
            if (!Main.overview.visible && !Main.expo.visible) this.menu.toggle();
        });
    }

    _buildMenu(orientation) {
        this.menu = new Applet.AppletPopupMenu(this, orientation);
        this.menuManager.addMenu(this.menu);
        this.menu.actor.add_style_class_name("sarovar-menu");
        this.menu.setMaxHeight = () => {
            let m = Main.layoutManager.findMonitorForActor(this.actor), h = m.height;
            for (let p of Main.panelManager.getPanelsInMonitor(m.index))
                if (p.panelPosition < 2) h -= p.actor.height;   // top and bottom panels
            this.menu.actor.style = `height: ${Math.floor(h / global.ui_scale)}px; width: ${this.menuWidth}px; background-color: ${Look.glass(this.menuOpacity)};`;
        };

        this._main = new St.BoxLayout({ vertical: true, style_class: "sarovar-main", x_expand: true, y_expand: true });
        this.menu.box.add(this._main, { expand: true });

        this._entry = new St.Entry({ style_class: "sarovar-search", hint_text: "Search apps, files, settings", track_hover: true, can_focus: true });
        this._entry.set_primary_icon(new St.Icon({ icon_name: "xsi-edit-find-symbolic", icon_type: St.IconType.SYMBOLIC, icon_size: 16, style_class: "sarovar-search-icon" }));
        this._text = this._entry.clutter_text;
        this._text.connect("text-changed", () => { if (!this._resetting) this._refresh(); });
        this._text.connect("key-press-event", (a, e) => this._onKey(e));
        this._main.add(this._entry);

        this._scroll = new St.ScrollView({ style_class: "sarovar-scroll", x_fill: true, y_fill: true, y_align: St.Align.START });
        this._scroll.set_policy(St.PolicyType.NEVER, St.PolicyType.AUTOMATIC);
        this._scroll.overlay_scrollbars = true;
        this._list = new St.BoxLayout({ vertical: true, style_class: "sarovar-list" });
        this._scroll.add_actor(this._list);
        this._main.add(this._scroll, { expand: true, x_fill: true, y_fill: true });

        let foot = new St.BoxLayout({ style_class: "sarovar-foot" });
        foot.add(new St.Label({ text: GLib.get_user_name(), style_class: "sarovar-user" }), { expand: true, y_align: St.Align.MIDDLE, y_fill: false });
        const btn = (icon, tip, fn) => {
            let b = new St.Button({ style_class: "sarovar-foot-button", can_focus: true, reactive: true, track_hover: true });
            b.set_child(new St.Icon({ icon_name: icon, icon_type: St.IconType.SYMBOLIC, icon_size: 18 }));
            b.connect("clicked", () => { this.menu.close(); fn(); });
            new Tooltips.Tooltip(b, tip);
            foot.add(b, { y_align: St.Align.MIDDLE, y_fill: false });
        };
        btn("xsi-lock-screen-symbolic", "Lock screen", () => this._lock());
        btn("xsi-log-out-symbolic", "Log out", () => this._session.LogoutRemote(0));
        btn("xsi-shutdown-symbolic", "Shut down", () => this._session.ShutdownRemote());
        this._main.add(foot);

        this.menu.connect("open-state-changed", (m, open) => {
            this._setFrost(open);
            if (!open) { this._files.stop(); if (this._later) { GLib.source_remove(this._later); this._later = 0; } this._opened = this._gone = this._apps = null; }
            if (open) {
                this._showAll = false;
                this._resetting = true; this._entry.set_text(""); this._resetting = false;
                this._refresh();
                global.stage.set_key_focus(this._text);
            }
        });
    }

    // Frosted glass: a blurred copy of what is behind the menu, alive only while the menu is open.
    _setFrost(open) {
        if (!open) {
            let f = this._frost;
            if (f) f.ease({ opacity: 0, duration: 140, mode: Clutter.AnimationMode.EASE_OUT_QUAD, onComplete: () => { if (this._frost === f) this._dropFrost(); } });
            return;
        }
        this._dropFrost();
        if (this.menuOpacity >= 1) return;
        let m = Main.layoutManager.findMonitorForActor(this.actor), w = Math.ceil(this.menu.actor.get_preferred_width(-1)[1]);
        let y = m.y, h = m.height, x = m.x;
        for (let p of Main.panelManager.getPanelsInMonitor(m.index)) {
            if (p.panelPosition === 0) { y += p.actor.height; h -= p.actor.height; }
            else if (p.panelPosition === 1) h -= p.actor.height;
            else if (p.panelPosition === 2) x += p.actor.width;
        }
        if (this._orientation === St.Side.RIGHT) {
            x = m.x + m.width - w;
            for (let p of Main.panelManager.getPanelsInMonitor(m.index)) if (p.panelPosition === 3) x -= p.actor.width;
        } else if (this._orientation !== St.Side.LEFT) return;   // top/bottom panels: plain translucency
        let inner = new Clutter.Actor({ width: w, height: h, clip_to_allocation: true });
        // whole-group clones paint nothing in Muffin, so copy the wallpaper and each visible window
        let bg = Meta.X11BackgroundActor.new_for_display(global.display);
        bg.set_position(-x, -y);
        inner.add_child(bg);
        for (let a of global.get_window_actors())
            if (a.visible && a.x < x + w && a.x + a.width > x) inner.add_child(new Clutter.Clone({ source: a, x: a.x - x, y: a.y - y }));
        inner.add_effect(blur(1, 0, w, h));
        let f = new Clutter.Actor({ x, y, width: w, height: h, opacity: 0, clip_to_allocation: true });
        f.add_child(inner);
        f.add_effect(blur(0, 1, w, h));
        f.connect("destroy", () => { inner.clear_effects(); f.clear_effects(); });      // hand the picture memory back now
        this.menu.actor.get_parent().insert_child_below(f, this.menu.actor);
        f.ease({ opacity: 255, duration: 140, mode: Clutter.AnimationMode.EASE_OUT_QUAD });
        this._frost = f;
    }

    _dropFrost() {
        if (this._frost) { this._frost.destroy(); this._frost = null; }
    }

    // the list is kept while the menu is open, so typing does not sort every app again at each key
    _allApps() { return this._apps || (this._apps = this._readApps()); }
    _readApps() {
        let seen = {}, out = [];
        for (let app of Cinnamon.AppSystem.get_default().get_all()) {
            let id = app.get_id();
            if (seen[id] || app.get_nodisplay()) continue;
            seen[id] = 1; out.push(app);
        }
        return out.sort((a, b) => a.get_name().localeCompare(b.get_name()));
    }

    _search(q) {
        q = q.toLowerCase();
        let hits = [];
        for (let app of this._allApps()) {
            let s = Search.rank(q, app.get_name(), app.get_keywords() || "", app.get_description() || "");
            if (s >= 0) hits.push([s - (s < 5 && this._favs.isFavorite(app.get_id()) ? .4 : 0), app]);
        }
        hits.sort((a, b) => a[0] - b[0] || a[1].get_name().length - b[1].get_name().length);
        return hits.some(h => h[0] < 5) ? hits.filter(h => h[0] < 5).slice(0, 8) : hits.slice(0, 4);     // guess at typos only when nothing really matches
    }

    _power(q) {
        return [["Restart…", "reboot start again", "xsi-reboot", () => this._session.ShutdownRemote(), "Opens the shut-down window"], ["Shut down…", "power off turn off switch off poweroff shutdown", "xsi-shutdown", () => this._session.ShutdownRemote(), "Opens the shut-down window"],
            ["Log out…", "logout sign out signout exit", "xsi-log-out", () => this._session.LogoutRemote(0), ""], ["Lock screen", "lock away", "xsi-lock-screen", () => this._lock(), ""], ["Suspend", "sleep standby", "xsi-weather-clear-night", () => this._sleep(), "Puts the computer to sleep now"]]
            .map(x => [Search.rank(q, x[0].replace("…", ""), x[1], ""), x]).filter(x => x[0] >= 0 && x[0] < 4 && q.length > 2).sort((a, b) => a[0] - b[0]);
    }
    _lock() {
        if (GLib.find_program_in_path("cinnamon-screensaver-command")) Util.spawnCommandLine("cinnamon-screensaver-command --lock");
        else this._saver.LockRemote("");
    }
    _sleep() {
        this._lock();
        GLib.timeout_add(GLib.PRIORITY_DEFAULT, 900, () => { Gio.DBus.system.call("org.freedesktop.login1", "/org/freedesktop/login1", "org.freedesktop.login1.Manager", "Suspend", new GLib.Variant("(b)", [true]), null, 0, 5000, null, (c, r) => { try { c.call_finish(r); } catch (e) { Main.notifyError("Could not suspend", e.message); } }); return false; });
    }

    // An open app comes forward; a closed one starts. Middle click or Ctrl+Enter asks for one more window.
    _go(app, fresh) {
        this.menu.close();
        if (!fresh && app.get_windows().length) app.activate_full(-1, global.get_current_time()); else app.open_new_window(-1);
    }

    _refresh() {
        let q = this._text.get_text().trim(), low = q.toLowerCase();
        this._files.stop(); if (this._later) { GLib.source_remove(this._later); this._later = 0; }
        this._list.destroy_all_children();
        this._rows = []; this._sel = -1;
        const sym = (name, cls) => new St.Icon({ icon_name: name + "-symbolic", icon_type: St.IconType.SYMBOLIC, icon_size: 20, style_class: cls || "sarovar-all-icon" });
        const full = (name) => new St.Icon({ icon_name: name, icon_type: St.IconType.FULLCOLOR, icon_size: ICON - 4 });
        if (this._gone && !q) {
            let { id, name } = this._gone;
            this._addRow(sym("xsi-edit-undo"), `Undo removing ${name}`, () => { this._gone = null; this._favs.addFavorite(id); this._refresh(); });
        }
        if (!q) {
            for (let app of this._showAll ? this._allApps() : this._favs.getFavorites()) this._addApp(app);
            let all = this._showAll;
            this._addRow(new St.Icon({ icon_name: all ? "xsi-go-previous-symbolic" : "xsi-view-app-grid-symbolic", icon_type: St.IconType.SYMBOLIC, icon_size: 18, style_class: "sarovar-all-icon" }),
                all ? "Back to favourites" : "All apps", () => { this._showAll = !all; this._refresh(); }, { first: all });
        } else {
            let value = Search.sum(q);
            if (value !== null) this._addRow(full("accessories-calculator"), value, () => { St.Clipboard.get_default().set_text(St.ClipboardType.CLIPBOARD, value); this.menu.close(); }, { sub: "Press Enter to copy" });
            let apps = this._search(low), pages = Search.pages(low), power = this._power(low), places = Search.places(low), strong = (l) => l.length && l[0][0] < 2;
            const doPower = () => { for (let [, x] of power.splice(0)) this._addRow(sym(x[2]), x[0], () => { this.menu.close(); x[3](); }, { sub: x[4] }); };
            if (strong(power)) doPower();
            for (let [, app] of apps) this._addApp(app);
            // a settings page that is already listed as an app would only repeat itself
            let shown = new Set(apps.map(a => a[1].get_name().toLowerCase()));
            pages = pages.filter(([s, p]) => !shown.has(p[0].toLowerCase()) && (s < 5 || !apps.length));
            if (pages.length) this._head("Settings");
            for (let [, p] of pages) this._addRow(full(p[2]), p[0], () => { this.menu.close(); Util.spawn(["cinnamon-settings", p[1]]); });
            doPower();
            if (places.length) this._head("Folders");
            for (let p of places) this._addRow(full(p.icon), p.name, () => this._openPath(p.path));
            let none = !this._rows.length ? new St.Label({ text: q.length < 3 ? "Keep typing…" : "Looking through your files…", style_class: "sarovar-empty" }) : null;
            if (none) this._list.add(none);
            if (q.length > 2 && value === null) this._later = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 140, () => {
                this._later = 0;
                this._files.find(low, (found) => {
                    if (!this.menu.isOpen || this._text.get_text().trim() !== q) return;
                    let fresh = found.filter(f => !places.some(p => p.path === f.path));
                    if (none) { if (fresh.length) none.destroy(); else none.text = `Nothing found for “${q}”`; }
                    if (!fresh.length) return;
                    this._head("Files");
                    for (let f of fresh) {
                        let dir = GLib.file_test(f.path, GLib.FileTest.IS_DIR), type = dir ? "inode/directory" : Gio.content_type_guess(f.path, null)[0];
                        this._addRow(new St.Icon({ gicon: Gio.content_type_get_icon(type), icon_type: St.IconType.FULLCOLOR, icon_size: ICON - 4 }), f.name, () => this._openPath(f.path), { sub: f.dir, more: () => [["xsi-folder-open", "Show in its folder", () => this._openPath(GLib.path_get_dirname(f.path))]] });
                    }
                    if (this._sel < 0) this._select(0);
                });
                return false;
            });
        }
        this._scroll.get_vscroll_bar().get_adjustment().set_value(0);
        if (this._rows.length) this._select(0);
    }

    _openPath(path) {
        this.menu.close();
        try { Gio.AppInfo.launch_default_for_uri(Gio.File.new_for_path(path).get_uri(), global.create_app_launch_context()); } catch (e) { Main.notifyError("Could not open " + GLib.path_get_basename(path), e.message); }
    }
    _head(text) { this._list.add(new St.Label({ text, style_class: "sarovar-head" })); }

    _addApp(app) {
        let id = app.get_id(), name = app.get_name(), open = app.get_windows().length > 0;
        this._addRow(app.create_icon_texture(ICON), name, (fresh) => this._go(app, fresh), { open, more: () => {
            let fav = this._favs.isFavorite(id), l = [];
            l.push(["xsi-window-new", open ? "Open another window" : "Open", () => this._go(app, true)]);
            l.push(fav ? ["xsi-list-remove", "Remove from favourites", () => { this._opened = null; this._gone = { id, name }; this._favs.removeFavorite(id); this._refresh(); }]
                       : ["xsi-list-add", "Add to favourites", () => { this._opened = null; this._gone = null; this._favs.addFavorite(id); this._refresh(); }]);
            return l;
        } });
    }

    // opts: sub (small second line), open (has windows), more (choices for right click), first, small
    _addRow(icon, label, activate, opts = {}) {
        let row = new St.Button({ style_class: "sarovar-row" + (opts.small ? " sarovar-choice" : ""), reactive: true, track_hover: true, x_fill: true, x_align: St.Align.START, button_mask: St.ButtonMask.ONE | St.ButtonMask.TWO | St.ButtonMask.THREE });
        row.set_accessible_name(label);
        let box = new St.BoxLayout({ style_class: "sarovar-row-box" }), size = (opts.small ? 18 : ICON) * global.ui_scale;
        box.add(new St.Bin({ child: icon, width: size, height: size }), { y_align: St.Align.MIDDLE, y_fill: false });
        let text = new St.BoxLayout({ vertical: true }), l = new St.Label({ text: label, style_class: "sarovar-row-label", style: `font-size: ${this.textSize - (opts.small ? 1 : 0)}pt;` });
        text.add(l);
        if (opts.sub) { let s = new St.Label({ text: opts.sub, style_class: "sarovar-row-sub" }); s.clutter_text.ellipsize = imports.gi.Pango.EllipsizeMode.MIDDLE; text.add(s); }
        l.clutter_text.ellipsize = imports.gi.Pango.EllipsizeMode.END;
        box.add(text, { expand: true, y_align: St.Align.MIDDLE, y_fill: false });
        if (opts.open) box.add(new St.Bin({ style_class: "sarovar-open" }), { y_align: St.Align.MIDDLE, y_fill: false });
        row.set_child(box);
        let r = { actor: row, activate, more: opts.more };
        row.connect("clicked", (b, button) => { if (button === 3) this._choices(r); else activate(button === 2); });
        row.connect("notify::hover", () => { if (row.hover) this._select(this._rows.indexOf(r)); });
        if (opts.first) { this._list.insert_child_at_index(row, 0); this._rows.unshift(r); }
        else { this._list.add(row, { x_fill: true }); this._rows.push(r); }
        return r;
    }

    // right click (or the Menu key) unfolds the choices under the row; nothing happens until one is picked
    _choices(r) {
        let was = this._opened; this._opened = null;
        if (was) { for (let k of was.kids) { this._rows.splice(this._rows.indexOf(k), 1); k.actor.destroy(); } }
        this._select(this._rows.indexOf(r));
        if (!r.more || (was && was.row === r)) return;
        let kids = r.more().map(([ic, text, fn]) => this._addRow(new St.Icon({ icon_name: ic + "-symbolic", icon_type: St.IconType.SYMBOLIC, icon_size: 16, style_class: "sarovar-all-icon" }), text, fn, { small: true }));
        let at = this._rows.indexOf(r), child = this._list.get_children().indexOf(r.actor);
        kids.forEach((k, n) => { this._rows.splice(this._rows.indexOf(k), 1); this._rows.splice(at + 1 + n, 0, k); this._list.set_child_at_index(k.actor, child + 1 + n); });
        this._opened = { row: r, kids };
    }

    _select(i) {
        if (i < 0 || i >= this._rows.length) return;
        for (let r of this._rows) r.actor.remove_style_pseudo_class("selected");
        this._sel = i;
        this._rows[i].actor.add_style_pseudo_class("selected");
    }

    _reveal() {
        let a = this._rows[this._sel].actor.get_allocation_box(), adj = this._scroll.get_vscroll_bar().get_adjustment(), v = adj.get_value(), p = adj.page_size;
        if (a.y1 < v) adj.set_value(a.y1);
        else if (a.y2 > v + p) adj.set_value(a.y2 - p);
    }

    _onKey(e) {
        let k = e.get_key_symbol(), n = this._rows.length, ctrl = !!(e.get_state() & Clutter.ModifierType.CONTROL_MASK);
        if (k === Clutter.KEY_Escape) {
            if (this._text.get_text()) this._entry.set_text(""); else this.menu.close();
            return true;
        }
        if (!n) return false;
        if (k === Clutter.KEY_Down || k === Clutter.KEY_Tab) { this._select((this._sel + 1) % n); this._reveal(); return true; }
        if (k === Clutter.KEY_Up || k === Clutter.KEY_ISO_Left_Tab) { this._select((this._sel + n - 1) % n); this._reveal(); return true; }
        if (k === Clutter.KEY_Return || k === Clutter.KEY_KP_Enter) { if (this._rows[this._sel]) this._rows[this._sel].activate(ctrl); return true; }
        if (k === Clutter.KEY_Menu || (k === Clutter.KEY_F10 && e.get_state() & Clutter.ModifierType.SHIFT_MASK)) { if (this._rows[this._sel]) this._choices(this._rows[this._sel]); return true; }
        return false;
    }

    on_applet_clicked() { this.menu.toggle(); }

    on_orientation_changed(o) { this._orientation = o; this.menu.setOrientation(o); }

    on_applet_removed_from_panel() {
        PowerFix.disable(); this._files.stop(); if (this._later) GLib.source_remove(this._later);
        Main.keybindingManager.removeXletHotKey(this, "overlay-key");
        this._favs.disconnect(this._favId);
        this._dropFrost();
        this.settings.finalize();
        let m = this.menu; GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE, () => { try { m.destroy(); } catch (e) {} return false; });      // Cinnamon leaves it, and its tooltips, behind
    }
}

function main(metadata, orientation, panelHeight, instanceId) {
    return new SarovarMenu(metadata, orientation, panelHeight, instanceId);
}
