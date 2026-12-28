const { Gio, GLib, Cvc } = imports.gi;

// Who is listening right now. Sound-level meters (volume settings and the like) are not recordings.
const METERS = /pavucontrol|cinnamon-settings|org\.gnome\.VolumeControl|libcanberra|peak detect/i;
class Mic {
    constructor(control, changed) {
        this.control = control; this.changed = changed; this.live = new Map();
        this.ids = [control.connect("stream-added", (c, id) => this._add(id)), control.connect("stream-removed", (c, id) => { if (this.live.delete(id)) changed(); })];
        for (let s of control.get_source_outputs()) this._add(s.id);
    }
    _add(id) {
        let s = this.control.lookup_stream_id(id); if (!(s instanceof Cvc.MixerSourceOutput) || s.is_virtual) return;
        let app = s.application_id || "", name = s.name || "", what = s.description || "";
        if (METERS.test(app + " " + name + " " + what)) return;
        this.live.set(id, (name || what || "an app").replace(/^PipeWire ALSA \[(.+)\]$/, "$1")); this.changed();
    }
    get names() { return [...new Set(this.live.values())]; }
    destroy() { for (let i of this.ids) this.control.disconnect(i); this.ids = []; this.live.clear(); }
}

// Brightness of an external screen over its video cable. Needs the free "ddcutil" program and a screen that answers; otherwise it stays quiet.
class Screens {
    constructor() { this.buses = null; this.busy = false; this.want = null; }
    get able() { return !!GLib.find_program_in_path("ddcutil"); }
    _run(args, done) {
        try {
            let p = Gio.Subprocess.new(["timeout", "15", "ddcutil", ...args], Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE);
            p.communicate_utf8_async(null, null, (o, r) => { let t = ""; try { t = o.communicate_utf8_finish(r)[1] || ""; } catch (e) {} if (!this.gone) done(o.get_successful() ? t : "", t); });
        } catch (e) { done("", ""); }
    }
    forget() { this.buses = null; }                          // screens were plugged in or out
    read(done) {
        if (!this.able || this.busy || this.asking) return;       // a screen can take seconds to answer: one question at a time
        this.asking = true; const tell = done; done = (v) => { this.asking = false; tell(v); };
        const ask = () => {
            if (!this.buses || !this.buses.length) { done(null); return; }
            this._run(["--brief", "--bus", this.buses[0], "getvcp", "10"], (t) => { let m = t.match(/VCP 10 C (\d+) (\d+)/); this.max = m ? Number(m[2]) || 100 : 100; done(m ? Number(m[1]) / this.max : null); });
        };
        if (this.buses) { ask(); return; }
        this._run(["--brief", "detect"], (ok, t) => { this.buses = t.split(/\n(?=\S)/).filter(b => /^Display \d/.test(b)).map(b => (b.match(/\/dev\/i2c-(\d+)/) || [])[1]).filter(x => x); ask(); });
    }
    set(v) {                                                 // slow link: send one value at a time, always ending on the last one
        this.want = Math.round(v * (this.max || 100)); if (this.busy || !this.buses || !this.buses.length) return;
        let send = this.want, left = this.buses.length; this.busy = true;
        for (let b of this.buses) this._run(["--bus", b, "--noverify", "setvcp", "10", String(send)], () => { if (--left) return; this.busy = false; if (this.want !== send) this.set(this.want / (this.max || 100)); });
    }
    destroy() { this.gone = true; }
}
