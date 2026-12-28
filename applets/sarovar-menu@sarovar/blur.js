const { Clutter, GObject } = imports.gi;
// One graphics program for every piece of frosted glass, for as long as the desktop runs. Building a new one each time
// a menu opens looks the same, but the system keeps every one of them, and memory grows with each opening.
const NAME = "SarovarBlur1";          // a changed program needs a new name: the first one registered stays
const SOURCE = `uniform sampler2D tex;
uniform float dx, dy, w, h, r;
void main() {
  vec2 d = vec2(dx, dy), uv = cogl_tex_coord_in[0].st;
  vec4 c = vec4(0.0); float t = 0.0;
  for (int i = -12; i <= 12; i++) { float g = exp(-float(i * i) / 60.0); c += g * texture2D(tex, clamp(uv + d * float(i), 0.004, 0.996)); t += g; }
  float m = 1.0;
  if (r > 0.0) { vec2 s = vec2(w, h), q = abs(uv * s - s * 0.5) - s * 0.5 + r; m = clamp(0.5 - (length(max(q, 0.0)) - r), 0.0, 1.0); }
  cogl_color_out = c / t * m * cogl_color_in;
}`;
const kinds = global._sarovarKinds = global._sarovarKinds || {};
const Blur = kinds[NAME] = kinds[NAME] || GObject.registerClass({ GTypeName: NAME }, class extends Clutter.ShaderEffect {
    vfunc_get_static_shader_source() { return SOURCE; }
});
// Blur along x or y (1 or 0 each) of a w by h picture; with a radius, the corners are rounded off as well.
var blur = (x, y, w, h, radius = 0) => {
    let e = new Blur({ shader_type: Clutter.ShaderType.FRAGMENT_SHADER });
    for (let [k, n] of Object.entries({ dx: x * 2.5 / w, dy: y * 2.5 / h, w, h, r: radius })) { let v = new GObject.Value(); v.init(GObject.TYPE_FLOAT); v.set_float(n); e.set_uniform_value(k, v); }
    return e;
};
