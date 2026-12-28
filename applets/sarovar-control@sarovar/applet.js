const { St, Clutter, GLib, Gio, Pango, NM } = imports.gi;
const Applet = imports.ui.applet;
const AppletManager = imports.ui.appletManager;
const DeskletManager = imports.ui.deskletManager;
const PopupMenu = imports.ui.popupMenu;
const Settings = imports.ui.settings;
const Slider = imports.ui.slider;
const Tooltips = imports.ui.tooltips;
const Look = require("./look");
const Main = imports.ui.main;
const Extension = imports.ui.extension;
const Util = imports.misc.util;
const Frost = require("./frost");
const Notify = require("./notify");
const Popups = require("./popups");
const Battery = require("./battery");
const Signs = require("./signs");
const Agenda = require("./agenda");
const Weather = require("./weather");
const Focus = require("./focus");

const NET = "network@cinnamon.org", SND = "sound@cinnamon.org", PWR = "power@cinnamon.org", CAL = "calendar@cinnamon.org";
const FOLD = [NET, SND, PWR];                       // shown inside the panel instead of the bar
const KEEP = [...FOLD, CAL, "sarovar-control@sarovar", "notifications@cinnamon.org", "printers@cinnamon.org", "removable-drives@cinnamon.org", "keyboard@cinnamon.org", "a11y@cinnamon.org"];
const PROFILES = { "power-saver": ["Saver", "power-saver"], "balanced": ["Balanced", "balanced"], "performance": ["Fast", "performance"] };
const running = (u) => AppletManager.getRunningInstancesForUuid(u)[0] || null;
const every = (u) => AppletManager.getRunningInstancesForUuid(u);
const alive = (a) => every(a._uuid).includes(a);      // Cinnamon only takes a removed applet off the bar and never destroys it, so there is no signal to wait for
const icon = (name, size, cls) => new St.Icon({ icon_name: name + "-symbolic", icon_type: St.IconType.SYMBOLIC, icon_size: size, style_class: cls || "" });

// Keeps an applet off the bar without stopping it, and remembers whether it wanted to be seen.
class Hold {
    constructor(applet) {
        this.applet = applet; this.actor = applet.actor; this.want = this.actor.visible; this.held = false;
        this.id = this.actor.connect("notify::visible", () => { if (this.busy) return; this.want = this.actor.visible; if (this.held && this.want) this._set(false); });
        this.did = this.actor.connect("destroy", () => { this.dead = true; });
    }
    _set(v) { this.busy = true; this.actor.visible = v; this.busy = false; }
    hold() { if (!this.dead) { this.held = true; this._set(false); } }
    show() { if (!this.dead) { this.held = false; this._set(this.want); } }
    release() { if (this.dead) return; this.actor.disconnect(this.id); this.actor.disconnect(this.did); if (this.held) this.actor.visible = this.want; this.actor.opacity = 255; }
}

class SarovarControl extends Applet.Applet {
    constructor(metadata, orientation, panelHeight, instanceId) {
        super(orientation, panelHeight, instanceId);
        this.setAllowedLayout(Applet.AllowedLayout.BOTH);
        this.settings = new Settings.AppletSettings(this, metadata.uuid, instanceId);
        this.settings.bind("glass", "glass");
        this.settings.bind("hide-bar-clock", "fadeClock", () => this._clock());
        this.settings.bind("tidy", "tidy", () => { this._open = false; this._arrange(); });
        this._sigs = []; this._holds = new Map(); this._open = false; this._pane = "";
        this._orientation = orientation;
        this._path = metadata.path; this._screens = new Signs.Screens();
        this._night = new Gio.Settings({ schema_id: "org.cinnamon.settings-daemon.plugins.color" });
        this._notif = new Gio.Settings({ schema_id: "org.cinnamon.desktop.notifications" });

        this._buildBar();
        this.set_applet_tooltip("Control panel");
        this.menuManager = new PopupMenu.PopupMenuManager(this);
        this.menu = new Applet.AppletPopupMenu(this, orientation);
        this.menuManager.addMenu(this.menu);
        this.menu.actor.add_style_class_name("sarovar-control");
        this._buildPanel();
        this._focus = new Focus.Focus(this._notif, { get: () => this.settings.getValue("focus-keep") || "", set: (v) => this.settings.setValue("focus-keep", v) }, () => this.settings.getValue("focus-minutes"), () => this._toggles(), () => this._play("done"));
        this._on(Main.themeManager, "theme-set", () => this._dayCss());      // every load, also of the same theme, brings the originals back
        this.settings.bind("daylight", "daylight", () => this._sun()); this._sun(); this._dayCss();
        this._sunT = GLib.timeout_add_seconds(GLib.PRIORITY_LOW, 300, () => { this._sun(); return true; });
        this._on(new Gio.Settings({ schema_id: "org.cinnamon.theme" }), "changed::name", () => { this._batBar.actor.queue_repaint(); this._batFoot.actor.queue_repaint(); });
        this.settings.bind("sounds", "sounds", () => this._sounds()); this._sounds();
        this._on(this._notif, "changed::display-notifications", () => { this._toggles(); this._signs(); });
        this._on(this._night, "changed::night-light-enabled", () => this._toggles());
        this._on(Main.layoutManager, "monitors-changed", () => { this._screens.forget(); this._ext.row.hide(); });
        this._syncT = GLib.timeout_add_seconds(GLib.PRIORITY_LOW, 300, () => { this._calSync(); return true; }); this._calSync();
        this.settings.bind("agenda", "agenda", () => { this._guestsOff(); this._guests(); });
        const both = () => { let on = global.settings.get_strv("enabled-applets").filter(x => x.includes(":sarovar-menu@sarovar:")).length > 1; if (this.settings.getValue("second-bar") !== on) this.settings.setValue("second-bar", on); };
        both(); this._on(global.settings, "changed::enabled-applets", both);       // the switch always shows what is really there
        this.settings.bind("second-bar", "secondBar", () => this._second());
        this._power = new Battery.Power((s) => this._battery(s));
        this.menu.connect("open-state-changed", (m, open) => { if (open) { this._pane = ""; this._refresh(); } else this._drop("live"); this._aside(); });
        Frost.enable();
        this.settings.bind("cards", "cards", () => this._cards()); this._cards();
        this.settings.bind("popups", "popups", () => this._popups()); this._popups();

        // other applets load in any order; keep looking for the first seconds, then only when the list changes
        const look = (times) => { if (this._gone) return; this._left = Math.max(times, this._left || 0); if (!this._timer) this._timer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 700, () => { this._arrange(); if (--this._left > 0) return true; this._timer = 0; return false; }); };
        look(12);
        this._on(Main.layoutManager, "monitors-changed", () => look(4));
        this._on(global.settings, "changed::enabled-applets", () => look(4)); this._on(Extension.Type.APPLET, "extension-loaded", () => look(4));      // the second: an applet was reloaded in place
        const later = () => { if (this.fadeClock && !this._clockT) this._clockT = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 220, () => { this._clockT = 0; this._clock(); return false; }); };
        this._on(global.display, "restacked", later); this._on(global.display, "grab-op-end", later); this._on(global.display, "notify::focus-window", later);
        for (let s of ["minimize", "unminimize", "map", "destroy", "size-changed", "switch-workspace"]) this._on(global.window_manager, s, later);
    }

    _on(obj, sig, fn, tag = "all") { try { this._sigs.push([obj, obj.connect(sig, fn), tag]); } catch (e) { global.logError(e); } }
    _drop(tag) { this._sigs = this._sigs.filter(([o, id, t]) => { if (t !== tag) return true; try { o.disconnect(id); } catch (e) {} return false; }); }

    // ---------- bar ----------
    _buildBar() {
        let up = this._orientation === St.Side.LEFT || this._orientation === St.Side.RIGHT;
        this.actor.set_style_class_name("sarovar-bar");
        this.actor.vertical = up;
        this._arrow = new St.Button({ style_class: "sarovar-arrow", reactive: true, track_hover: true });
        this._arrow.set_child(icon(up ? "xsi-pan-up" : "xsi-pan-start", 16));
        this._arrow.connect("clicked", () => { this._open = !this._open; this._arrange(); });
        this._arrowTip = new Tooltips.PanelItemTooltip({ actor: this._arrow, _applet: this }, "More icons", this._orientation);
        this._pill = new St.BoxLayout({ style_class: "sarovar-pill", vertical: up, reactive: true, track_hover: true });
        this._icons = {};
        this._batBar = new Battery.Icon("sarovar-pill-icon");
        this._sign = {};
        for (let [k, n, c] of [["mic", "xsi-microphone-sensitivity-high", "sarovar-sign-mic"], ["quiet", "xsi-notifications-disabled", "sarovar-sign-quiet"]]) { let i = this._sign[k] = icon(n, 17, "sarovar-pill-icon " + c); i.visible = false; this._pill.add(i, { x_align: St.Align.MIDDLE, x_fill: false, y_align: St.Align.MIDDLE, y_fill: false }); }
        for (let k of FOLD) { this._icons[k] = k === PWR ? this._batBar.actor : icon("xsi-network-offline", 17, "sarovar-pill-icon"); this._pill.add(this._icons[k], { x_align: St.Align.MIDDLE, x_fill: false, y_align: St.Align.MIDDLE, y_fill: false }); }
        this.actor.add(this._arrow, { x_align: St.Align.MIDDLE, x_fill: true });
        this.actor.add(this._pill, { x_align: St.Align.MIDDLE, x_fill: true });
        this.actor.connect("scroll-event", (a, e) => { let s = running(SND); if (s) s._onScrollEvent(a, e); return true; });
    }

    _arrange() {
        for (let [k, h] of this._holds) if (h.dead || !alive(h.applet)) { h.release(); this._holds.delete(k); }
        let mine = this.actor.get_parent(), tucked = 0;
        if (!mine) return;
        for (let a of mine.get_children().map(c => c._applet).filter(a => a && a !== this)) {
            let u = a._uuid, fold = FOLD.includes(u), tuck = !KEEP.includes(u);
            if (!fold && !tuck) continue;
            let key = u + ":" + a.instance_id, h = this._holds.get(key);
            if (!h || h.applet !== a) { h = new Hold(a); this._holds.set(key, h); if (fold) this._mirror(u, a); }
            if (fold || (this.tidy && !this._open)) { if (!h.held) h.hold(); } else if (h.held) h.show();
            if (tuck && h.want) tucked++;
        }
        this._guests();
        for (let k of FOLD) this._icons[k].visible = !!running(k) && !(k === PWR && !(this._power && this._power.now && this._power.now.present));
        this._arrow.visible = this.tidy && tucked > 0;
        if (this._open) this._arrow.add_style_pseudo_class("open"); else this._arrow.remove_style_pseudo_class("open");
        this._arrow.get_child().icon_name = (this._arrow.has_style_pseudo_class("open") ? "xsi-pan-down" : "xsi-pan-up") + "-symbolic";
        this._clock();
    }

    // The system asks online calendars for news once an hour. Ask every five minutes, and whenever a calendar is opened.
    _calSync() {
        let now = GLib.get_monotonic_time(); if ((this._syncing && now - this._syncAt < 90e6) || now - (this._syncAt || -1e12) < 20e6 || !every(CAL).length) return;
        this._syncAt = now; this._syncing = true; if (this._syncP) this._syncP.force_exit();
        let p; try { p = Gio.Subprocess.new(["/usr/bin/python3", this._path + "/calsync.py"], Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE); } catch (e) { this._syncing = false; return; }
        this._syncP = p; let s = new Gio.DataInputStream({ base_stream: p.get_stdout_pipe() });
        let next = () => s.read_line_async(GLib.PRIORITY_LOW, null, (o, r) => {
            let l = null; try { l = o.read_line_finish_utf8(r)[0]; } catch (e) {}
            if (l === null || this._gone) { if (this._syncP === p) { this._syncing = false; this._syncP = null; } return; }
            if (l !== this._syncMark) { this._syncMark = l; for (let a of every(CAL)) { let em = a.events_manager; if (em && em.is_active() && em.current_month_year) em.fetch_month_events(em.current_month_year, true); } }      // same month, same chosen day
            next();
        });
        next();
    }
    // Better insides for the calendar and weather pop-ups, on every bar that has one.
    _guests() {
        const keep = (g, end) => { if (!g.dead && alive(g.applet)) return true; try { end(); } catch (e) { global.logError(e); } return false; };
        this._agendas = (this._agendas || []).filter(g => keep(g, () => g.destroy())); this._mends = (this._mends || []).filter(m => keep(m, () => m.drop()));
        for (let a of this.agenda ? every(CAL) : []) if (a.event_list && a._calendar && !this._agendas.some(g => g.applet === a)) {
            try { let i = new Gio.Settings({ schema_id: "org.cinnamon.desktop.interface" }); this._agendas.push(new Agenda.Agenda(a, this._path, () => i.get_boolean("clock-use-24h"))); } catch (e) { global.logError(e); }
        }
        for (let a of every("weather@mockturtl")) if (!this._mends.some(m => m.applet === a)) { try { let m = Weather.mend(a); if (m) this._mends.push(m); } catch (e) { global.logError(e); } }
    }
    _guestsOff() { for (let g of this._agendas || []) g.destroy(); this._agendas = []; }

    // The bar icons copy whatever the original applets would show.
    _mirror(u, a) {
        if (u === PWR) return;                      // the battery is drawn from the system's own numbers
        let copy = () => {
            if (u === SND) { let s = a._output; this._icons[u].icon_name = this._volIcon(s) + "-symbolic"; return; }
            let src = a._applet_icon, to = this._icons[u]; if (!src) return;
            if (src.icon_name) to.icon_name = src.icon_name.replace(/-symbolic$/, "") + "-symbolic"; else if (src.gicon) to.gicon = src.gicon;
        };
        this._drop(u);
        if (u === SND) {
            let hook = () => { this._drop("sink"); let s = a._output; if (s) for (let p of ["volume", "is-muted"]) this._on(s, "notify::" + p, () => { copy(); this._syncVolume(); }, "sink"); copy(); };
            this._on(a._control, "default-sink-changed", () => GLib.idle_add(GLib.PRIORITY_DEFAULT, () => { if (!this._gone) hook(); return false; }), u);
            this._on(a._control, "state-changed", () => GLib.idle_add(GLib.PRIORITY_DEFAULT, () => { if (!this._gone) hook(); return false; }), u);
            hook();
            if (this._mic) this._mic.destroy();
            this._mic = new Signs.Mic(a._control, () => this._signs()); this._signs();
            this._sigs.push([{ disconnect: () => { if (this._mic) { this._mic.destroy(); this._mic = null; } } }, 0, u]);
            let ear = () => { this._drop("source"); let i = a._input; if (i) for (let p of ["volume", "is-muted"]) this._on(i, "notify::" + p, () => { this._signs(); this._syncMic(); }, "source"); this._signs(); this._syncMic(); };
            this._on(a._control, "default-source-changed", () => GLib.idle_add(GLib.PRIORITY_DEFAULT, () => { if (!this._gone) ear(); return false; }), u);
            this._on(a._control, "state-changed", () => GLib.idle_add(GLib.PRIORITY_DEFAULT, () => { if (!this._gone) ear(); return false; }), u); ear();
        } else {
            // these applets swap their icon object, so listen where they set it
            for (let m of ["set_applet_icon_symbolic_name", "set_applet_icon_name", "set_applet_icon_symbolic_path", "set_applet_icon_path"]) {
                a[m] = function (...x) { let r = Object.getPrototypeOf(this)[m].apply(this, x); copy(); return r; };
                this._sigs.push([{ disconnect: () => { delete a[m]; } }, 0, u]);
            }
            for (let w of [0, 1500]) GLib.timeout_add(GLib.PRIORITY_DEFAULT, w, () => { if (!this._gone && !a.actor.is_finalized()) copy(); return false; });
        }
    }

    _volIcon(s) {
        let snd = running(SND), v = s && snd ? s.volume / snd._control.get_vol_max_norm() : 0;
        return "xsi-audio-volume-" + (!s || s.is_muted || v < .005 ? "muted" : v < .34 ? "low" : v < .67 ? "medium" : "high");
    }

    // What deserves a glance: someone is listening, or alerts are off.
    _signs() {
        let who = this._mic ? this._mic.names : [], s = running(SND), off = s && s._input && s._input.is_muted, quiet = !this._notif.get_boolean("display-notifications");
        this._sign.mic.visible = who.length > 0; this._sign.mic.icon_name = "xsi-microphone-sensitivity-" + (off ? "muted" : "high") + "-symbolic";
        this._sign.quiet.visible = quiet;
        this._signText = [who.length ? "Microphone in use by " + who.slice(0, 2).join(", ") + (off ? " (muted)" : "") : "", quiet ? "Do not disturb is on" : ""].filter(x => x);
        if (this._mics) { this._mics.text = who.length ? "In use by " + who.slice(0, 2).join(", ") : ""; this._mics.visible = who.length > 0 && this._micRow.row.visible; }
        this._tip();
    }
    _tip() { let b = this._power && this._power.now; this.set_applet_tooltip(["Control panel", b && b.present ? "Battery " + Battery.words(b) : "", ...(this._signText || [])].filter(x => x).join("\n")); }

    // The small clock steps aside while the big desktop clock is in view on the same screen; it stays clickable and returns on hover.
    _clock() {
        if (this._gone) return;
        let def = DeskletManager.definitions.find(d => d.desklet && d.desklet._uuid === "sarovar-clock@sarovar"), big = def ? def.desklet : null, seen = false, on = -1, lm = Main.layoutManager;
        if (big && this.fadeClock) {
            let [x, y] = big.actor.get_transformed_position(), [w, h] = big.actor.get_transformed_size(), ws = global.workspace_manager.get_active_workspace();
            on = lm.findMonitorIndexForActor(big.actor);
            seen = !global.get_window_actors().some(a => {
                let m = a.meta_window; if (!m || m.minimized || m.is_override_redirect() || [1, 2].includes(m.get_window_type()) || !m.located_on_workspace(ws) || !a.visible) return false;
                let r = m.get_frame_rect(); return r.x < x + w && r.x + r.width > x && r.y < y + h && r.y + r.height > y;
            });
        }
        this._cals = (this._cals || []).filter(c => { if (!c.dead && alive(c.applet)) return true; this._drop(c.tag); return false; });
        for (let cal of every(CAL)) {
            let c = this._cals.find(k => k.actor === cal.actor);
            if (!c) { c = { applet: cal, actor: cal.actor, to: 255 }; this._cals.push(c); let tag = c.tag = "cal" + cal.instance_id; this._drop(tag); this._on(cal.menu, "open-state-changed", (m, open) => { if (open) this._calSync(); this._aside(); }, tag); this._on(cal.actor, "notify::hover", () => { if (this.fadeClock) this._clock(); }, tag); this._on(cal.actor, "destroy", () => { c.dead = true; }, tag); }
            let to = seen && lm.findMonitorIndexForActor(cal.actor) === on && !cal.actor.hover && !cal.menu.isOpen ? 0 : 255;
            if (c.to === to) continue;
            c.to = to; cal.actor.ease({ opacity: to, duration: 220, mode: Clutter.AnimationMode.EASE_OUT_QUAD });
        }
    }
    // The big desktop clock fades out while one of our pop-ups lies over it.
    _aside() {
        if (this._asideT) return;
        this._asideT = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 30, () => {
            this._asideT = 0; let def = DeskletManager.definitions.find(d => d.desklet && d.desklet._uuid === "sarovar-clock@sarovar"), big = def && def.desklet.actor; if (!big) return false;
            let box = a => { let [x, y] = a.get_transformed_position(), [w, h] = a.get_transformed_size(); return [x, y, x + w, y + h]; }, b = box(big);
            let over = [this, ...every(CAL)].some(p => { if (!p.menu || !p.menu.isOpen) return false; let m = box(p.menu.actor); return m[0] < b[2] && m[2] > b[0] && m[1] < b[3] && m[3] > b[1]; });
            big.ease({ opacity: over ? 0 : 255, duration: over ? 120 : 220, mode: Clutter.AnimationMode.EASE_OUT_QUAD }); return false;
        });
    }
    _second() { Util.spawn(["/usr/bin/python3", this._path + "/secondbar.py", this.secondBar ? "on" : "off"]); }

    // ---------- panel ----------
    _buildPanel() {
        let box = this._box = new St.BoxLayout({ vertical: true, style_class: "sc-main" });
        this.menu.box.add(box, { expand: true });
        const row = () => { let r = new St.BoxLayout({ style_class: "sc-row" }); box.add(r, { x_fill: true }); return r; };
        this._tiles = {};
        const tile = (parent, key, title, name, toggle, more) => {
            let t = new St.BoxLayout({ style_class: "sc-tile" });
            let b = new St.Button({ style_class: "sc-tile-main", reactive: true, track_hover: true, can_focus: true, x_fill: true, x_align: St.Align.START });
            let l = new St.BoxLayout({ style_class: "sc-tile-in" }), txt = new St.BoxLayout({ vertical: true });
            let i = icon(name, 18, "sc-tile-icon"), a = new St.Label({ text: title, style_class: "sc-title" }), s = new St.Label({ text: "", style_class: "sc-sub" });
            for (let x of [a, s]) x.clutter_text.ellipsize = Pango.EllipsizeMode.END;
            txt.add(a); txt.add(s);
            l.add(i, { y_align: St.Align.MIDDLE, y_fill: false }); l.add(txt, { expand: true, y_align: St.Align.MIDDLE, y_fill: false }); b.set_child(l);
            b.connect("clicked", toggle); t.add(b, { expand: true, x_fill: true, y_fill: true });
            if (more) {
                let m = new St.Button({ style_class: "sc-more", reactive: true, track_hover: true, can_focus: true });
                m.set_child(icon("xsi-pan-end", 14)); m.connect("clicked", () => this._toggle(key)); t.add(m, { y_fill: true });
            }
            parent.add(t, { expand: true, x_fill: true });
            this._tiles[key] = { box: t, icon: i, sub: s };
        };
        let r1 = this._row1 = row();
        tile(r1, "wifi", "Wi-Fi", "xsi-network-wireless", () => { let n = running(NET); if (n && n._client) { n._client.wireless_enabled = !n._client.wireless_enabled; } }, true);
        tile(r1, "bt", "Bluetooth", "xsi-bluetooth", () => this._btPower(), true);
        this._listBox = new St.BoxLayout({ vertical: true, style_class: "sc-list" }); box.add(this._listBox, { x_fill: true });
        let r2 = row();
        tile(r2, "night", "Night light", "xsi-night-light", () => { this._night.set_boolean("night-light-enabled", !this._night.get_boolean("night-light-enabled")); this._toggles(); });
        tile(r2, "quiet", "Do not disturb", "xsi-notifications-disabled", () => { this._notif.set_boolean("display-notifications", !this._notif.get_boolean("display-notifications")); this._toggles(); });
        let r3 = row();
        tile(r3, "focus", "Focus", "xsi-alarm", () => { this._focus.toggle(); if (this._focus.on) this.menu.close(); });
        tile(r3, "sound", "Sounds", "xsi-audio-volume-high", () => { this.settings.setValue("sounds", !this.settings.getValue("sounds")); this.sounds = this.settings.getValue("sounds"); this._sounds(); });

        const slider = (name, tip, press, more) => {
            let r = new St.BoxLayout({ style_class: "sc-slider" }), b = new St.Button({ style_class: "sc-round", reactive: true, track_hover: true, can_focus: !!press });
            let i = icon(name, 18); b.set_child(i); if (press) b.connect("clicked", press); new Tooltips.Tooltip(b, tip);
            let s = new Slider.Slider(0), v = new St.Label({ text: "", style_class: "sc-value" });
            r.add(b, { y_align: St.Align.MIDDLE, y_fill: false }); r.add(s.actor, { expand: true, x_fill: true, y_align: St.Align.MIDDLE, y_fill: false }); r.add(v, { y_align: St.Align.MIDDLE, y_fill: false });
            if (more) { let m = new St.Button({ style_class: "sc-more small", reactive: true, track_hover: true, can_focus: true }); m.set_child(icon("xsi-pan-end", 14)); m.connect("clicked", more); new Tooltips.Tooltip(m, name.includes("microphone") ? "Choose a microphone" : "Choose where sound plays"); r.add(m, { y_align: St.Align.MIDDLE, y_fill: false }); r.more = m; }
            box.add(r, { x_fill: true });
            return { row: r, icon: i, slider: s, value: v };
        };
        this._vol = slider("xsi-audio-volume-high", "Mute", () => { let s = running(SND); if (s && s._output) s._output.change_is_muted(!s._output.is_muted); }, () => this._toggle("out"));
        this._vol.slider.connect("value-changed", (a, v) => {
            let s = running(SND); if (!s || !s._output) return;
            s._output.volume = Math.round(v * s._control.get_vol_max_norm()); s._output.push_volume();
            if (s._output.is_muted && v > 0) s._output.change_is_muted(false);
        });
        this._outBox = new St.BoxLayout({ vertical: true, style_class: "sc-list" }); box.add(this._outBox, { x_fill: true });
        this._micRow = slider("xsi-microphone-sensitivity-high", "Mute microphone", () => { let s = running(SND); if (s && s._input) s._input.change_is_muted(!s._input.is_muted); }, () => this._toggle("in"));
        this._micRow.slider.connect("value-changed", (a, v) => {
            let s = running(SND); if (!s || !s._input) return;
            s._input.volume = Math.round(v * s._control.get_vol_max_norm()); s._input.push_volume();
            if (s._input.is_muted && v > 0) s._input.change_is_muted(false);
        });
        this._mics = new St.Label({ text: "", style_class: "sc-live", visible: false }); this._mics.clutter_text.ellipsize = Pango.EllipsizeMode.END; box.add(this._mics, { x_fill: true });
        this._inBox = new St.BoxLayout({ vertical: true, style_class: "sc-list" }); box.add(this._inBox, { x_fill: true });
        this._bri = slider("xsi-display-brightness", "Laptop screen brightness", null, null);
        this._bri.slider.connect("value-changed", (a, v) => {
            let p = running(PWR); if (!p || !p.brightness._proxy) return;
            this._briWant = Math.max(2, Math.round(v * 100)); this._bri.value.text = this._briWant + "%";
            if (!this._briT) this._briT = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 40, () => { this._briT = 0; if (p.brightness._proxy) p.brightness._proxy.SetPercentageRemote(this._briWant, () => {}); return false; });
        });

        this._ext = slider("xsi-video-display", "Monitor brightness", null, null); this._ext.row.hide();
        this._ext.slider.connect("value-changed", (a, v) => { this._ext.value.text = Math.round(v * 100) + "%"; this._screens.set(v); });

        this._profiles = new St.BoxLayout({ style_class: "sc-seg" }); box.add(this._profiles, { x_fill: true });
        this._music = new St.BoxLayout({ style_class: "sc-music" }); box.add(this._music, { x_fill: true });

        let foot = new St.BoxLayout({ style_class: "sc-foot" }); box.add(foot, { x_fill: true });
        this._batFoot = new Battery.Icon("sc-dim"); this._batIcon = this._batFoot.actor; this._batText = new St.Label({ text: "", style_class: "sc-foot-text" });
        foot.add(this._batIcon, { y_align: St.Align.MIDDLE, y_fill: false }); foot.add(this._batText, { expand: true, y_align: St.Align.MIDDLE, y_fill: false });
        const link = (name, tip, cmd) => { let b = new St.Button({ style_class: "sc-round", reactive: true, track_hover: true, can_focus: true }); b.set_child(icon(name, 17)); b.connect("clicked", () => { this.menu.close(); Util.spawnCommandLine(cmd); }); new Tooltips.Tooltip(b, tip); foot.add(b, { y_align: St.Align.MIDDLE, y_fill: false }); };
        link("xsi-audio-volume-control", "Sound settings", "cinnamon-settings sound");
        link("xsi-battery", "Power settings", "cinnamon-settings power");
        link("xsi-cog", "All settings", "cinnamon-settings");
    }

    _refresh() {
        this.menu.actor.style = (this.menu.actor.style || "") + ` background-color: ${Look.glass(this.glass)};`;
        let n = running(NET), s = running(SND), p = running(PWR);
        this._drop("live");
        this._tiles.wifi.box.visible = !!(n && this._wifiDev(n)); this._vol.row.visible = !!(s && s._output); this._micRow.row.visible = !!(s && s._input); this._signs();
        if (n && n._client) for (let q of ["wireless-enabled", "active-connections"]) this._on(n._client, "notify::" + q, () => this._wifi(), "live");
        this._wifi(); this._bt(); this._toggles(); this._syncVolume(); this._syncMic(); this._lists();
        this._screens.read((v) => { if (this._gone || !this._ext) return; this._ext.row.visible = v !== null; if (v !== null && !this._ext.slider._dragging) { this._ext.slider.setValue(v); this._ext.value.text = Math.round(v * 100) + "%"; } });
        this._bri.row.hide();
        if (p) {
            let px = p.brightness._proxy, get = () => px.GetPercentageRemote((b, err) => { if (err || this._gone) return; this._bri.row.show(); if (!this._briT) { this._bri.slider.setValue(b / 100); this._bri.value.text = b + "%"; } });
            if (px) get();
            this._power.read(); this._profile(p);
            if (p._profilesProxy) this._on(p._profilesProxy, "g-properties-changed", () => this._profile(p), "live");
        } else this._profiles.hide();
        this._musicSync();
        if (!this._tick) this._tick = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 1000, () => { if (!this.menu.isOpen) { this._tick = 0; return false; } this._musicSync(); return true; });
    }

    _set(key, on, sub, name) {
        let t = this._tiles[key]; t.sub.text = sub; if (name) t.icon.icon_name = name + "-symbolic";
        if (on) t.box.add_style_pseudo_class("active"); else t.box.remove_style_pseudo_class("active");
    }
    // Applet styles outrank the theme, and the first one loaded wins, so daylight swaps in its own set.
    _dayCss(off) {
        if (this._cssT) { GLib.source_remove(this._cssT); this._cssT = 0; }
        let go = () => {
            let c = St.ThemeContext.get_for_stage(global.stage), f = GLib.get_home_dir() + "/.themes/Sarovar-Daylight/cinnamon/applets.css", want = !off && Look.day() && GLib.file_test(f, GLib.FileTest.EXISTS), had = this._cssOn === c.get_theme();
            this._cssOn = null; if (!had && !want) return;
            // A clean theme with every applet's sheet exactly once: Cinnamon adds a copy at each reload and can only ever remove one.
            let t = new St.Theme({ fallback_stylesheet: GLib.build_filenamev([global.datadir, "theme", "cinnamon.css"]) }), list = Extension.extensions.filter(x => x && x.stylesheet), ours = /\/(sarovar-menu|sarovar-control|sarovar-clock)@[^/]*\/stylesheet\.css$/;
            t.load_stylesheet(Main.getThemeStylesheet());
            for (let x of new Set(list.map(e => e.stylesheet))) if (!want || !ours.test(x)) t.load_stylesheet(x);
            if (want) { t.load_stylesheet(f); this._cssOn = t; }
            for (let e of list) e.theme = t;
            c.set_theme(t);
        };
        if (off) go(); else this._cssT = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 500, () => { this._cssT = 0; go(); return false; });
    }
    // Daylight look: by hand, or from sunrise to sunset (the same hours the night light keeps).
    _sun() {
        let want = this.daylight === "on";
        if (this.daylight === "sun") { let n = new Date(), t = n.getHours() + n.getMinutes() / 60, up = this._night.get_double("night-light-schedule-to"), down = this._night.get_double("night-light-schedule-from"); want = t >= up && t < down; }
        if (want === Look.day()) return;
        let f = this._path + "/daylight.py"; if (GLib.file_test(f, GLib.FileTest.EXISTS)) Util.spawn(["/usr/bin/python3", f, want ? "on" : "off"]);
    }
    // Soft bells for alerts, volume and the charger; one switch for all of them.
    _sounds() {
        const set = (id, key, file) => { let s = new Gio.Settings({ schema_id: id }), f = s.get_string(file); if (/\/sarovar[^/]*\/sounds\//.test(f)) s.set_boolean(key, this.sounds); };     // only sounds that are ours
        set("org.cinnamon.sounds", "notification-enabled", "notification-file"); set("org.cinnamon.desktop.sound", "volume-sound-enabled", "volume-sound-file");
        this._toggles();
    }
    _play(name) {
        if (!this.sounds) return;
        let f = new Gio.Settings({ schema_id: "org.cinnamon.sounds" }).get_string("notification-file"); if (!/\/sarovar[^/]*\/sounds\//.test(f)) return;
        Main.soundManager.playSoundFile(0, GLib.path_get_dirname(f) + "/" + name + ".oga");
    }
    _toggles() {
        if (this._gone || !this._tiles || !this._tiles.sound) return;
        let f = this._focus && this._focus.on; this._set("focus", f, f ? this._focus.left() + " min left" : this.settings.getValue("focus-minutes") + " minutes"); this._set("sound", this.sounds, this.sounds ? "On" : "Off", this.sounds ? "xsi-audio-volume-high" : "xsi-audio-volume-muted");
        let n = this._night.get_boolean("night-light-enabled"), q = !this._notif.get_boolean("display-notifications");
        this._set("night", n, n ? "On" : "Off"); this._set("quiet", q, q ? "On" : "Off", q ? "xsi-notifications-disabled" : "xsi-notifications");
    }

    // ---------- Wi-Fi: the network applet's own client and device objects ----------
    _wifiDev(n) { let d = n && n._devices && n._devices.wireless ? n._devices.wireless.devices : []; return d.find(x => x.device && x.device.state !== NM.DeviceState.UNMANAGED) || null; }
    _wifi() {
        let n = running(NET), d = this._wifiDev(n); if (!d) return;
        let on = n._client.wireless_enabled, ap = on && d.device.get_active_access_point(), name = ap && ap.get_ssid() ? NM.utils_ssid_to_utf8(ap.get_ssid().get_data()) : "";
        this._set("wifi", on, !on ? "Off" : name || "Not connected", on ? "xsi-network-wireless" : "xsi-network-wireless-disabled");
        if (this._pane === "wifi") this._lists();
    }
    _wifiRows() {
        let n = running(NET), d = this._wifiDev(n), c = n && n._client; if (!d) return;
        if (!c.wireless_enabled) { this._note(this._listBox, "Wi-Fi is off"); return; }
        let act = d.device.get_active_access_point(), best = (o) => Math.max(...o.accessPoints.map(a => a.strength));
        let nets = d._networks.filter(o => o.accessPoints && o.accessPoints.length);
        nets.sort((a, b) => b.accessPoints.includes(act) - a.accessPoints.includes(act) || (b.connections.length > 0) - (a.connections.length > 0) || best(b) - best(a));
        if (!nets.length) this._note(this._listBox, "Looking for networks…");
        for (let o of nets.slice(0, 6)) {
            let s = best(o), lvl = s > 80 ? "excellent" : s > 55 ? "good" : s > 30 ? "ok" : s > 5 ? "weak" : "none", on = o.accessPoints.includes(act);
            this._item(this._listBox, "xsi-network-wireless-signal-" + lvl, o.ssidText || NM.utils_ssid_to_utf8(o.ssid.get_data()), on ? "Connected" : o.connections.length ? "Saved" : "", on, () => {
                if (on) return;
                let aps = o.accessPoints.slice().sort((a, b) => b.strength - a.strength);
                for (let k of o.connections) for (let a of aps) if (a.connection_valid(k)) { c.activate_connection_async(k, d.device, a.path, null, null); this.menu.close(); return; }
                if (aps[0].get_rsn_flags() & NM["80211ApSecurityFlags"].KEY_MGMT_802_1X || aps[0].get_wpa_flags() & NM["80211ApSecurityFlags"].KEY_MGMT_802_1X) Util.spawn(["cinnamon-settings", "network", "connect-8021x-wifi", d.device.get_path(), aps[0].path]);
                else c.add_and_activate_connection_async(d._createAutomaticConnection(o), d.device, aps[0].path, null, null);
                this.menu.close();
            });
        }
        this._item(this._listBox, "xsi-cog", "Network settings…", "", false, () => { this.menu.close(); Util.spawnCommandLine("cinnamon-settings network"); });
    }

    // ---------- Bluetooth: BlueZ ----------
    _bt() {
        this._tiles.bt.box.visible = !!this._adapter;
        Gio.DBus.system.call("org.bluez", "/", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects", null, null, Gio.DBusCallFlags.NO_AUTO_START, 3000, null, (c, r) => {
            if (this._gone) return;
            this._adapter = null; this._devs = [];
            try {
                let [o] = c.call_finish(r).recursiveUnpack();
                for (let [path, i] of Object.entries(o)) {
                    if (i["org.bluez.Adapter1"] && !this._adapter) this._adapter = { path, on: i["org.bluez.Adapter1"].Powered };
                    let d = i["org.bluez.Device1"]; if (d && d.Paired) this._devs.push({ path, name: d.Alias || d.Name || d.Address, on: d.Connected, kind: d.Icon || "", charge: i["org.bluez.Battery1"] ? i["org.bluez.Battery1"].Percentage : -1 });
                }
            } catch (e) {}
            let a = this._adapter; this._tiles.bt.box.visible = !!a; this._row1.visible = !!a || this._tiles.wifi.box.visible; if (!a) return;
            let on = this._devs.filter(d => d.on);
            this._set("bt", a.on, !a.on ? "Off" : on.length === 1 ? (on[0].charge >= 0 ? `${on[0].charge}%  ·  ` : "") + on[0].name : on.length ? on.length + " devices" : "On", a.on ? "xsi-bluetooth" : "xsi-bluetooth-disabled");
            if (this._pane === "bt") this._lists();
        });
    }
    _soon(ms) { GLib.timeout_add(GLib.PRIORITY_DEFAULT, ms, () => { if (!this._gone && this.menu.isOpen) this._bt(); return false; }); }
    _btPower() {
        let a = this._adapter; if (!a) return;
        let go = () => Gio.DBus.system.call("org.bluez", a.path, "org.freedesktop.DBus.Properties", "Set", new GLib.Variant("(ssv)", ["org.bluez.Adapter1", "Powered", new GLib.Variant("b", !a.on)]), null, 0, 8000, null, (c, r) => {
            try { c.call_finish(r); } catch (e) { global.logWarning("sarovar-control: " + e.message); } this._bt(); this._soon(900); });
        if (!a.on && GLib.find_program_in_path("rfkill")) Util.spawn_async(["rfkill", "unblock", "bluetooth"], () => go()); else go();
    }
    _btRows() {
        let a = this._adapter; if (!a) return;
        if (!a.on) this._note(this._listBox, "Bluetooth is off");
        else for (let d of this._devs.sort((x, y) => y.on - x.on).slice(0, 6)) this._item(this._listBox, /^audio-head/.test(d.kind) ? "xsi-audio-headphones" : /^input-(mouse|keyboard)/.test(d.kind) ? "xsi-" + d.kind : "xsi-bluetooth", d.name, d.on ? (d.charge >= 0 ? `Battery ${d.charge}%` : "Connected") : "", d.on, () => {
            this._set("bt", true, d.on ? "Disconnecting…" : "Connecting…");
            Gio.DBus.system.call("org.bluez", d.path, "org.bluez.Device1", d.on ? "Disconnect" : "Connect", null, null, 0, 20000, null, (c, r) => { try { c.call_finish(r); } catch (e) {} if (!this._gone) this._bt(); });
        });
        if (a.on && !this._devs.length) this._note(this._listBox, "No paired devices yet");
        let app = ["blueman-manager", "blueberry"].find(x => GLib.find_program_in_path(x));
        if (app) this._item(this._listBox, "xsi-cog", "Bluetooth settings…", "", false, () => { this.menu.close(); Util.spawnCommandLine(app); });
    }

    // ---------- expanding lists ----------
    _toggle(k) { this._pane = this._pane === k ? "" : k; this._lists(); }
    _lists() {
        this._row1.visible = this._tiles.wifi.box.visible || this._tiles.bt.box.visible;
        for (let b of [this._listBox, this._outBox, this._inBox]) b.destroy_all_children();
        if (this._pane === "wifi") this._wifiRows(); else if (this._pane === "bt") this._btRows(); else if (this._pane === "out") this._outRows(); else if (this._pane === "in") this._inRows();
        this._listBox.visible = this._pane === "wifi" || this._pane === "bt"; this._outBox.visible = this._pane === "out"; this._inBox.visible = this._pane === "in";
    }
    _note(box, text) { box.add(new St.Label({ text, style_class: "sc-note" })); }
    _item(box, ic, text, sub, on, fn) {
        let b = new St.Button({ style_class: "sc-item", reactive: true, track_hover: true, can_focus: true, x_fill: true, x_align: St.Align.START }), l = new St.BoxLayout({ style_class: "sc-item-in" });
        let t = new St.Label({ text, style_class: "sc-item-text" }); t.clutter_text.ellipsize = Pango.EllipsizeMode.END;
        l.add(icon(ic, 16), { y_align: St.Align.MIDDLE, y_fill: false }); l.add(t, { expand: true, y_align: St.Align.MIDDLE, y_fill: false });
        if (sub) l.add(new St.Label({ text: sub, style_class: "sc-sub" }), { y_align: St.Align.MIDDLE, y_fill: false });
        b.set_child(l); if (on) b.add_style_pseudo_class("active"); b.connect("clicked", fn); box.add(b, { x_fill: true });
    }

    // ---------- sound ----------
    _syncVolume() {
        let s = running(SND); if (!s || !s._output || !this.menu || !this.menu.isOpen) return;
        let o = s._output, v = o.is_muted ? 0 : o.volume / s._control.get_vol_max_norm();
        if (!this._vol.slider._dragging) this._vol.slider.setValue(Math.min(1, v));
        this._vol.value.text = o.is_muted ? "Off" : Math.round(v * 100) + "%"; this._vol.icon.icon_name = this._volIcon(o) + "-symbolic";
        this._vol.row.more.visible = s._devices.filter(d => d.type === "output").length > 1;
    }
    _syncMic() {
        let s = running(SND); if (!s || !this._micRow || !this.menu || !this.menu.isOpen) return;
        let i = s._input; this._micRow.row.visible = !!i; if (!i) return;
        let v = i.is_muted ? 0 : i.volume / s._control.get_vol_max_norm();
        if (!this._micRow.slider._dragging) this._micRow.slider.setValue(Math.min(1, v));
        this._micRow.value.text = i.is_muted ? "Off" : Math.round(v * 100) + "%"; this._micRow.icon.icon_name = "xsi-microphone-sensitivity-" + (i.is_muted || v < .005 ? "muted" : v < .34 ? "low" : v < .67 ? "medium" : "high") + "-symbolic";
        this._micRow.row.more.visible = s._devices.filter(d => d.type === "input").length > 1;
    }
    _inRows() {
        let s = running(SND); if (!s) return;
        for (let d of s._devices.filter(x => x.type === "input")) {
            let dev = s._control.lookup_input_id(d.id); if (!dev) continue;
            this._item(this._inBox, "xsi-audio-input-microphone", dev.description, dev.origin || "", !!d.item._dot, () => { s._control.change_input(dev); this._pane = ""; this._lists(); });
        }
    }
    _outRows() {
        let s = running(SND); if (!s) return;
        for (let d of s._devices.filter(x => x.type === "output")) {
            let dev = s._control.lookup_output_id(d.id); if (!dev) continue;
            let on = !!d.item._dot;
            this._item(this._outBox, "xsi-audio-volume-high", dev.description, dev.origin || "", on, () => { s._control.change_output(dev); this._pane = ""; this._lists(); });
        }
    }
    _musicSync() {
        let s = running(SND), p = s && s._players && s._activePlayer ? s._players[s._activePlayer] : null, ok = p && p._mediaServerPlayer && p._playerStatus && p._playerStatus !== "Stopped" && p._title;
        let key = ok ? [p._busName, p._title, p._artist, p._playerStatus, p._cover_path].join("|") : "";
        if (key === this._musicKey) { this._music.visible = !!ok; return; }
        this._musicKey = key; this._music.destroy_all_children(); this._music.visible = !!ok; if (!ok) return;
        let art = p._cover_path ? new St.Bin({ style_class: "sc-art", style: `background-image: url("${p._cover_path.replace(/"/g, "%22")}"); background-size: cover;` }) : new St.Bin({ style_class: "sc-art", child: icon("xsi-audio-x-generic", 20) });
        let txt = new St.BoxLayout({ vertical: true });
        for (let [t, c] of [[p._title, "sc-title"], [/^Unknown/.test(p._artist) ? p._name : p._artist, "sc-sub"]]) { let l = new St.Label({ text: t, style_class: c }); l.clutter_text.ellipsize = Pango.EllipsizeMode.END; txt.add(l); }
        this._music.add(art, { y_align: St.Align.MIDDLE, y_fill: false }); this._music.add(txt, { expand: true, y_align: St.Align.MIDDLE, y_fill: false });
        const b = (n, f) => { let x = new St.Button({ style_class: "sc-round", reactive: true, track_hover: true, can_focus: true }); x.set_child(icon(n, 17)); x.connect("clicked", () => { f(); GLib.timeout_add(GLib.PRIORITY_DEFAULT, 250, () => { if (!this._gone) this._musicSync(); return false; }); }); this._music.add(x, { y_align: St.Align.MIDDLE, y_fill: false }); };
        b("xsi-media-skip-backward", () => p._mediaServerPlayer.PreviousRemote()); b(p._playerStatus === "Playing" ? "xsi-media-playback-pause" : "xsi-media-playback-start", () => p._mediaServerPlayer.PlayPauseRemote()); b("xsi-media-skip-forward", () => p._mediaServerPlayer.NextRemote());
    }

    // ---------- power ----------
    _battery(s) {
        if (this._plug !== undefined && s.present && this._plug !== s.plugged) this._play(s.plugged ? "charge" : "unplug");
        this._plug = s.plugged;
        this._batBar.set(s); this._batFoot.set(s);
        this._batBar.actor.visible = s.present && !!running(PWR); this._batIcon.visible = s.present;
        this._batText.text = s.present ? Battery.words(s) : "Plugged in";
        this._tip();
    }
    _profile(p) {
        this._profiles.destroy_all_children();
        let list = p._profilesProxy && p._profilesProxy.Profiles; this._profiles.visible = !!list && list.length > 1; if (!list) return;
        for (let x of list) {
            let id = x.Profile.unpack(), [name, ic] = PROFILES[id] || [id, "balanced"], b = new St.Button({ style_class: "sc-seg-item", reactive: true, track_hover: true, can_focus: true }), l = new St.BoxLayout({ style_class: "sc-seg-in" });
            l.add(icon("xsi-power-profile-" + ic, 15), { y_align: St.Align.MIDDLE, y_fill: false }); l.add(new St.Label({ text: name }), { y_align: St.Align.MIDDLE, y_fill: false }); b.set_child(l);
            if (id === p._profilesProxy.ActiveProfile) b.add_style_pseudo_class("active");
            b.connect("clicked", () => { p._changeProfile(id); GLib.timeout_add(GLib.PRIORITY_DEFAULT, 150, () => { if (!this._gone) this._profile(p); return false; }); });
            this._profiles.add(b, { expand: true, x_fill: true });
        }
    }

    on_applet_clicked() { this.menu.toggle(); }
    on_orientation_changed(o) { this._orientation = o; this.menu.setOrientation(o); let up = o === St.Side.LEFT || o === St.Side.RIGHT; this.actor.vertical = up; this._pill.vertical = up; }
    _cards() {
        if (!this.cards) { Notify.disable(); return; }
        let i = new Gio.Settings({ schema_id: "org.cinnamon.desktop.interface" });
        Notify.enable(() => Math.min(1, this.glass + .07), () => i.get_boolean("clock-use-24h"));
    }
    _popups() { if (this.popups) Popups.enable(() => Math.min(1, this.glass + .05)); else Popups.disable(); }
    on_applet_removed_from_panel() {
        try { this._focus.stop(); this._dayCss(true); } catch (e) { global.logError(e); }      // whatever happens, the rest must still be put away
        this._gone = true; this._power.destroy(); if (this._syncP) { this._syncP.force_exit(); this._syncP = null; }
        for (let k of ["_timer", "_clockT", "_briT", "_tick", "_sunT", "_cssT", "_syncT", "_asideT"]) if (this[k]) { GLib.source_remove(this[k]); this[k] = 0; }
        for (let t of new Set(this._sigs.map(s => s[2]))) this._drop(t);
        { let def = DeskletManager.definitions.find(d => d.desklet && d.desklet._uuid === "sarovar-clock@sarovar"); if (def) { def.desklet.actor.remove_all_transitions(); def.desklet.actor.opacity = 255; } }
        for (let h of this._holds.values()) h.release();
        for (let c of this._cals || []) if (!c.dead) { c.actor.remove_all_transitions(); c.actor.opacity = 255; }
        this._screens.destroy(); this._guestsOff(); for (let m of this._mends || []) m.drop(); this._mends = [];
        Frost.disable(); Notify.disable(); Popups.disable(); this.settings.finalize();
        if (this._arrowTip) this._arrowTip.destroy();
        let m = this.menu; GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE, () => { try { m.destroy(); } catch (e) {} return false; });      // Cinnamon leaves it, and its tooltips, behind
    }
}
function main(metadata, orientation, panelHeight, instanceId) { return new SarovarControl(metadata, orientation, panelHeight, instanceId); }
