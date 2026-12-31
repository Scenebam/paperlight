#version 330
in vec2 uv; uniform sampler2D src, soft; uniform mat4 inv_view_proj, prev_view_proj; uniform vec3 eye; uniform vec2 res; uniform float seed, exposure; uniform float shutter; uniform vec3 grade;
out vec3 o;
float hash(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
void main() {
    vec4 b = texture(soft, uv); ivec2 at = ivec2(gl_FragCoord.xy); vec4 here = texelFetch(src, at, 0); float k = smoothstep(0.0009, 0.0028, b.a);
    vec3 c = mix(here.rgb, b.rgb, k); vec2 v = vec2(0.0);
#ifdef BLUR
    if (shutter > 0.0) {
        vec4 f = inv_view_proj * vec4(uv * 2.0 - 1.0, 1, 1); vec4 q = prev_view_proj * vec4(eye + normalize(f.xyz / f.w - eye) * here.a, 1); v = (uv - (q.xy / q.w * 0.5 + 0.5)) * shutter;
    }
    if (length(v * res) > 2.0) {
        float j = hash(gl_FragCoord.xy + seed), w = 0.5; c *= 0.5; ivec2 top = ivec2(res) - 1;
        for (int i = 0; i < 6; i++) { vec2 u = uv - v * ((float(i) + j) / 6.0 - 0.5); c += k > 0.6 ? texelFetch(soft, clamp(ivec2(u * res * 0.5), ivec2(0), top / 2), 0).rgb : texelFetch(src, clamp(ivec2(u * res), ivec2(0), top), 0).rgb; w += 1.0; }
        c /= w;
    } else
#endif
    if (k < 0.5) {
        ivec2 top = ivec2(res) - 1;
        vec3 m = texelFetch(src, min(at + ivec2(1, 0), top), 0).rgb + texelFetch(src, max(at - ivec2(1, 0), ivec2(0)), 0).rgb + texelFetch(src, min(at + ivec2(0, 1), top), 0).rgb + texelFetch(src, max(at - ivec2(0, 1), ivec2(0)), 0).rgb;
        c = max(c + (here.rgb - m * 0.25) * 0.35 * (1.0 - k), 0.0);
    }
    c += b.rgb * 0.05;
    vec2 e = uv - 0.5; c *= 1.0 - dot(e, e) * 0.62; c *= exposure * grade;
    c = (c * (2.51 * c + 0.03)) / (c * (2.43 * c + 0.59) + 0.14);
    c = pow(clamp(c, 0.0, 1.0), vec3(1.0 / 2.2));
    c = mix(vec3(dot(c, vec3(0.3, 0.59, 0.11))), c, 0.86);
    o = c + (hash(gl_FragCoord.xy + seed * 17.0) - 0.5) * 0.014;
}
