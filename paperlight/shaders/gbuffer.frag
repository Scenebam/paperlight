#version 330
in vec3 v_pos; in vec3 v_nrm; in vec3 v_tan; in vec2 v_uv;
uniform sampler2D tex, fibre;     // fibre: rg = scanned paper normal, b = scanned tone
uniform vec3 eye, back_tint;
uniform vec4 uv_rect;
uniform float fibre_scale, fibre_depth, gloss, wipe, ink, photo;
uniform vec2 wipe_dir;
layout(location = 0) out vec4 albedo; layout(location = 1) out vec4 normal; layout(location = 2) out vec4 place;
void main() {
    vec4 c = texture(tex, uv_rect.xy + v_uv * uv_rect.zw);
    if (wipe < 1.0) c.a *= smoothstep(wipe, wipe - 0.02, dot(v_uv - 0.5, wipe_dir) + 0.5);
    if (c.a < 0.02) discard;
    vec3 n = normalize(v_nrm), t = normalize(v_tan - n * dot(v_tan, n));
    if (dot(n, eye - v_pos) < 0.0) { n = -n; if (back_tint.r >= 0.0) c.rgb = back_tint; }
    vec3 f = texture(fibre, v_uv * fibre_scale).rgb;
    vec2 g = (f.rg - 0.5) * 2.0 * fibre_depth;
    n = normalize(n + t * g.x + cross(n, t) * g.y);
    c.rgb *= mix(1.0, 0.72 + 0.56 * f.b, min(fibre_depth * 1.2, 1.0));
    albedo = vec4(c.rgb, c.a); normal = vec4(n, c.a);
    if (ink > 0.5) { normal.a = 0.0; place = vec4(0.0); return; }
    place = vec4(v_pos.z, gloss, photo, c.a);
}
