const Gio = imports.gi.Gio;
let S = null;
// Which of the two Sarovar looks is on, and the glass tint that goes with it.
var day = () => { S = S || new Gio.Settings({ schema_id: "org.cinnamon.theme" }); return /Daylight$/.test(S.get_string("name")); };
var glass = (a) => day() ? `rgba(240,246,241,${Math.min(.97, Number(a) + .33).toFixed(2)})` : `rgba(6,29,28,${a})`;
