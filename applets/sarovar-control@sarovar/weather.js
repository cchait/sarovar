const { St } = imports.gi;
const Util = imports.misc.util;

// Two repairs to the "weather@mockturtl" applet while it runs; its own files stay as they are.
//  1. It measures labels that are not on screen, which floods the log. Skip those.
//  2. When it only knows coordinates, it prints them. Offer to set the city instead.
function mend(applet) {
    let undo = [], dead = false, ui = applet.ui; if (!ui) return null;
    for (let part of Object.values(ui)) {
        if (!part || typeof part !== "object") continue;
        let hourly = typeof part.GetHourlyBoxItemWidth === "function" ? part : part.HourlyWeather; if (!hourly || typeof hourly.GetHourlyBoxItemWidth !== "function" || hourly._mended) continue;
        for (let m of ["GetHourlyBoxItemWidth", "GetScrollViewHeight"]) {
            let was = hourly[m]; if (typeof was !== "function") continue;
            // same sum as the original, minus a "Summary" label that it measures but never shows or uses
            hourly[m] = m === "GetHourlyBoxItemWidth"
                ? function () { let w = 0; for (let f of (this.hourlyForecasts || []).slice(0, this.hourlyContainers.length)) for (let l of [f.Hour, f.Icon, f.Temperature, f.PrecipPercent]) if (l && l.get_stage()) w = Math.max(w, l.get_preferred_width(-1)[1] || 0); return w; }
                : function (...x) { let f = this.hourlyForecasts; return !f || !f.length || !f[0].Hour.get_stage() ? 0 : was.apply(this, x); };
            undo.push(() => { delete hourly[m]; });
        }
        hourly._mended = true; undo.push(() => { delete hourly._mended; });
    }
    let menu = ui.menu, id = menu ? menu.connect("open-state-changed", (m, open) => { if (open) place(menu.actor); }) : 0;
    if (id) undo.push(() => menu.disconnect(id));
    applet.actor.connect("destroy", () => { dead = true; });
    const place = (a) => {
        for (let c of a.get_children()) {
            let l = c instanceof St.Label ? c : c instanceof St.Button && c.get_label() ? c : null, s = l ? (l instanceof St.Label ? l.text : l.get_label()) : "";
            if (/^\s*-?\d+\.\d+,\s*-?\d+\.\d+\s*$/.test(s || "")) {
                if (l instanceof St.Label) l.text = "Set your city…"; else l.set_label("Set your city…");
                let b = l instanceof St.Button ? l : l.get_parent();
                if (b instanceof St.Button && !b._cityHook) { b._cityHook = true; b.reactive = true; b.connect("clicked", () => { menu.close(); Util.spawn(["xlet-settings", "applet", applet._uuid, "-i", String(applet.instance_id)]); }); }
            } else place(c);
        }
    };
    return { applet, get dead() { return dead; }, drop: () => { if (!dead) for (let f of undo) { try { f(); } catch (e) {} } } };
}
