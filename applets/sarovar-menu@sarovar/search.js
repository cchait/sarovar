// What the menu's search box can find besides apps: sums, settings pages, power actions, folders and files.
const { Gio, GLib } = imports.gi;
const text8 = (b) => b ? new TextDecoder().decode(b.toArray()) : "";       // one oddly encoded file name must not hide all the others

const words = (s) => s.toLowerCase().split(/[^\p{L}\p{N}+#]+/u).filter(x => x);

// small typing slips: one wrong, missing, extra or swapped letter (two in long words)
function slip(a, b) {
    let most = a.length < 4 ? 0 : a.length < 8 ? 1 : 2; if (!most || Math.abs(a.length - b.length) > most || a[0] !== b[0]) return false;
    let d = []; for (let i = 0; i <= a.length; i++) { d[i] = [i]; for (let j = 1; j <= b.length; j++) d[i][j] = i ? 0 : j; }
    for (let i = 1; i <= a.length; i++) for (let j = 1; j <= b.length; j++) {
        d[i][j] = Math.min(d[i-1][j] + 1, d[i][j-1] + 1, d[i-1][j-1] + (a[i-1] === b[j-1] ? 0 : 1));
        if (i > 1 && j > 1 && a[i-1] === b[j-2] && a[i-2] === b[j-1]) d[i][j] = Math.min(d[i][j], d[i-2][j-2] + 1);
    }
    return d[a.length][b.length] <= most;
}

// 0 is best, -1 is no match
function rank(q, name, keys, about) {
    let n = name.toLowerCase(), nw = words(name), qw = words(q); if (!qw.length) return -1;
    let first = nw.map(w => w[0]).join("");
    if (n.startsWith(q)) return 0;
    if (nw.some(w => w.startsWith(q))) return 1;
    if (n.includes(q)) return 2;
    if (qw.every(w => nw.some(x => x.startsWith(w)) || (w.length > 1 && first.includes(w)))) return 2.5;
    if (q.length > 1 && first.startsWith(q)) return 2.7;
    let kw = words(keys || "");
    if (qw.every(w => kw.some(x => x.startsWith(w)) || nw.some(x => x.startsWith(w)))) return 3;
    if (q.length > 2 && (about || "").toLowerCase().includes(q)) return 4;
    if (qw.every(w => nw.concat(kw).some(x => slip(w, x) || (x.length > w.length && slip(w, x.slice(0, w.length)))))) return 5;
    return -1;
}

// a sum, worked out by hand so nothing typed is ever run as code
function sum(text) {
    let s = text.replace(/,/g, "").replace(/[×x](?=\s*[\d(.])/g, "*").replace(/÷/g, "/").replace(/=\s*$/, "").trim();
    if (/^(\d{4}-\d{1,2}-\d{1,2}|\d{1,2}-\d{1,2}-\d{4})$/.test(s) || /^\d{1,2}-\d{1,2}$/.test(s) && /^0|-0/.test(s)) return null;      // a date, not a sum
    if (!/^[\d\s.+\-*\/^%()]+$/.test(s) || !/\d/.test(s) || !/[+*\/^%]|\d\s*-/.test(s)) return null;
    let t = s.match(/\d+\.?\d*|\.\d+|[+\-*\/^%()]/g) || [], i = 0;
    if (t.join("") !== s.replace(/\s/g, "")) return null;
    const bad = () => { throw new Error("not a sum"); };
    const atom = () => { let x = t[i++]; if (x === "(") { let v = add(); if (t[i++] !== ")") bad(); return after(v); } if (x === undefined || !/\d/.test(x)) bad(); return after(Number(x)); };
    const after = (v) => { while (t[i] === "%" && (i + 1 >= t.length || /[+\-*\/^)]/.test(t[i + 1]))) { i++; v /= 100; } return v; };
    const pow = () => { let b = atom(); if (t[i] === "^") { i++; b = Math.pow(b, sign()); } return b; };
    const sign = () => { if (t[i] === "-") { i++; return -sign(); } if (t[i] === "+") { i++; return sign(); } return pow(); };
    const mul = () => { let v = sign(); for (;;) { if (t[i] === "*") { i++; v *= sign(); } else if (t[i] === "/") { i++; v /= sign(); } else if (t[i] === "%") { i++; v %= sign(); } else return v; } };
    const add = () => { let v = mul(); for (;;) { if (t[i] === "+") { i++; v += mul(); } else if (t[i] === "-") { i++; v -= mul(); } else return v; } };
    try { let v = add(); if (i !== t.length || !isFinite(v)) return null; return String(Number(v.toPrecision(12))); } catch (e) { return null; }
}

// page title, cinnamon-settings module, icon, other words people use
const PAGES = [
    ["Wallpaper", "backgrounds", "cs-backgrounds", "background desktop picture slideshow"], ["Themes", "themes", "cs-themes", "look appearance icons cursor pointer dark colours colors"],
    ["Fonts", "fonts", "cs-fonts", "text size font"], ["Sound", "sound", "cs-sound", "volume audio speaker microphone mic headphones output input"],
    ["Displays", "display", "cs-display", "monitor screen resolution scale scaling second external refresh"], ["Night light", "nightlight", "cs-nightlight", "blue light warm evening redshift"],
    ["Keyboard and shortcuts", "keyboard", "cs-keyboard", "shortcuts hotkeys keys layout typing language"], ["Mouse and touchpad", "mouse", "cs-mouse", "trackpad scroll tap click speed cursor"],
    ["Touchpad gestures", "gestures", "cs-gestures", "swipe pinch"], ["Notifications", "notifications", "cs-notifications", "alerts do not disturb"], ["Power", "power", "cs-power", "battery sleep lid suspend energy"],
    ["Date and time", "calendar", "cs-date-time", "clock timezone time zone 24 hour"], ["Screen lock", "screensaver", "cs-screensaver", "lock screen screensaver timeout"], ["Startup apps", "startup", "cs-startup-programs", "autostart login boot"],
    ["Side bar", "panel", "cs-panel", "panel taskbar dock"], ["Applets", "applets", "cs-applets", "widgets"], ["Desklets", "desklets", "cs-desklets", "widgets clock"], ["Extensions", "extensions", "cs-extensions", ""],
    ["Default apps", "default", "cs-default-applications", "preferred browser mail"], ["Windows", "windows", "cs-windows", "alt tab snapping tiling title bar"], ["Workspaces", "workspaces", "cs-workspaces", "virtual desktops"],
    ["Hot corners", "hotcorner", "cs-overview", "corners"], ["Window motion", "effects", "cs-desktop-effects", "animations effects speed"], ["Desktop icons", "desktop", "cs-desktop", "trash home computer"],
    ["Privacy", "privacy", "cs-privacy", "recent files history"], ["Accessibility", "accessibility", "cs-universal-access", "zoom magnifier large text contrast"], ["Your account", "user", "cs-user", "password picture avatar name"], ["About this computer", "info", "cs-details", "system info version specs memory ram processor"]
];
function pages(q) {
    return PAGES.map(p => [rank(q, p[0], p[3], ""), p]).filter(x => x[0] >= 0 && GLib.file_test(`/usr/share/cinnamon/cinnamon-settings/modules/cs_${x[1][1]}.py`, GLib.FileTest.EXISTS)).sort((a, b) => a[0] - b[0]).slice(0, 4);
}

const PLACES = [["Home", null, "user-home", "folder"], ["Desktop", 0, "user-desktop", "folder"], ["Documents", 1, "folder-documents", "folder files"], ["Downloads", 2, "folder-download", "folder files"], ["Music", 3, "folder-music", "folder songs"], ["Pictures", 4, "folder-pictures", "folder photos images screenshots"], ["Videos", 7, "folder-videos", "folder movies"]];
function places(q) {
    let home = GLib.get_home_dir();
    return PLACES.map(([n, d, i, k]) => ({ rank: rank(q, n, k, ""), name: n, icon: i, path: d === null ? home : GLib.get_user_special_dir(d) }))
        .filter(x => x.rank >= 0 && x.rank < 5 && x.path && (x.name === "Home" || x.path !== home)).sort((a, b) => a.rank - b.rank).slice(0, 3);
}

// Files and folders by name. The system's own index answers at once; a shallow look adds files made since it was last built.
class Files {
    constructor() { this.turn = 0; this.live = []; }
    stop() { this.turn++; for (let p of this.live) p.force_exit(); this.live = []; }
    find(q, done) {
        this.stop(); let turn = this.turn, home = GLib.get_home_dir(), qw = words(q); if (q.length < 3 || !qw.length) { done([]); return; }
        let long = qw.slice().sort((a, b) => b.length - a.length)[0], jobs = [], got = new Map(), left;
        let near = [0, 1, 2, 3, 4, 7].map(d => GLib.get_user_special_dir(d)).filter((d, i, all) => d && d !== home && all.indexOf(d) === i && GLib.file_test(d, GLib.FileTest.IS_DIR));
        if (GLib.find_program_in_path("plocate")) jobs.push(["plocate", "-i", "-b", "-l", "600", "--", long]);
        if (near.length) jobs.push(["timeout", "2", "find", ...near, "-maxdepth", "3", "-not", "-path", "*/.*", "-iname", `*${long.replace(/[\\*?\[\]]/g, "\\$&")}*`]);
        left = jobs.length; const none = () => { if (left < 1) done([]); }; none();
        for (let argv of jobs) {
            let p; try { p = Gio.Subprocess.new(argv, Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE); } catch (e) { left--; none(); continue; }
            this.live.push(p);
            p.communicate_async(null, null, (o, r) => {
                let text = ""; try { text = text8(o.communicate_finish(r)[1]); } catch (e) {}
                if (turn !== this.turn) return;
                for (let f of text.split("\n")) {
                    if (!f.startsWith(home + "/") || got.has(f)) continue;
                    let rel = f.slice(home.length + 1); if (/(^|\/)(\.|node_modules\/|__pycache__|snap\/|venv\/|site-packages\/)/.test(rel)) continue;
                    let base = GLib.path_get_basename(f), low = base.toLowerCase(); if (!qw.every(w => low.includes(w))) continue;
                    got.set(f, (low.startsWith(q) ? 0 : words(base).some(w => w.startsWith(qw[0])) ? 1 : 2) + rel.split("/").length * .25);
                }
                if (--left) return;
                this.live = [];
                let out = [...got].sort((a, b) => a[1] - b[1] || a[0].length - b[0].length).filter(([f]) => GLib.file_test(f, GLib.FileTest.EXISTS)).slice(0, 6);
                done(out.map(([f]) => ({ path: f, name: GLib.path_get_basename(f), dir: GLib.path_get_dirname(f).replace(home, "Home").replace(/^Home\//, "") })));
            });
        }
    }
}
