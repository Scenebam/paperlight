#version 330
in vec2 uv;
uniform sampler2D albedo, normal, place, crowd, shadow;
uniform mat4 inv_view_proj, light_proj; uniform vec3 eye, sun, sun_tint, sky_tint; uniform vec4 pool; uniform vec2 res; uniform float seed;
uniform float softness; uniform vec3 front;
out vec4 o;
float ign(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
void main() {
    vec4 a = texture(albedo, uv), n4 = texture(normal, uv), pl = texture(place, uv);
    vec4 far = inv_view_proj * vec4(uv * 2.0 - 1.0, 1, 1); vec3 ray = normalize(far.xyz / far.w - eye);
    float dist = (pl.r - eye.z) / min(ray.z, -1e-3); vec3 p = eye + ray * dist, n = normalize(n4.xyz);
    vec4 l = light_proj * vec4(p + n * 0.004, 1); vec3 s = l.xyz * 0.5 + 0.5;
    float phi = ign(gl_FragCoord.xy) * 6.2831853, near = 0.0, hits = 0.0;
    float bias = 0.0006;
    // Blockers first: the higher the paper, the wider and softer its shadow.
    for (int i = 0; i < 9; i++) {
        float r = sqrt((float(i) + 0.5) / 9.0) * softness, t = float(i) * 2.39996 + phi;
        float d = texture(shadow, s.xy + vec2(cos(t), sin(t)) * r).r;
        if (d < s.z - bias) { near += d; hits += 1.0; }
    }
    float lit = 1.0;
    if (s.z > 1.0 || min(s.x, s.y) < 0.0 || max(s.x, s.y) > 1.0) hits = 0.0;   // further off than shadows are worked out
    if (hits > 8.5 && s.z - near / hits > 0.004) lit = 0.0;
    else if (hits > 0.5) {
        float wide = clamp((s.z - near / hits) * 6.0 * softness * 4.0, 0.0007, softness); lit = 0.0;
        for (int i = 0; i < 11; i++) {
            float r = sqrt((float(i) + 0.5) / 11.0) * wide, t = float(i) * 2.39996 + phi;
            lit += step(s.z - bias - r * 0.15, texture(shadow, s.xy + vec2(cos(t), sin(t)) * r).r);
        }
        lit /= 11.0;
    }
    float d = dot(n, sun), wrap = max((d + 0.12) / 1.12, 0.0), ao = texture(crowd, uv).r;
    float fall = mix(0.62, 1.08, exp(-dot((p.xy - pool.xy) / pool.zw, (p.xy - pool.xy) / pool.zw)));
    vec3 base = pow(a.rgb, vec3(2.2));
    vec3 c = base * (sun_tint * wrap * lit * fall + sky_tint * (0.55 + 0.45 * n.z) * ao * ao);
    c += base * base * vec3(1.0, 0.72, 0.45) * 0.10 * (1.0 - ao);
    if (pl.b > 0.01) {
        // A picture of a lit scene: keep its own light, add only what its new bend changes.
        vec3 flat_n = front;
        float k = (wrap * lit + 0.28 * ao) / (max((dot(flat_n, sun) + 0.12) / 1.12, 0.0) + 0.28);
        o = vec4(mix(c, base * 2.2 * mix(1.0, k, 0.9), pl.b), dist); return;
    }
    vec3 h = normalize(sun - ray);
    c += pl.g * lit * fall * sun_tint * (pow(max(dot(n, h), 0.0), 48.0) * 0.55 + pow(max(dot(n, h), 0.0), 9.0) * 0.06);
    o = vec4(c, dist);
}
