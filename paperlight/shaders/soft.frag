#version 330
in vec2 uv; uniform sampler2D src; uniform float focus, aperture, aspect, half_view; out vec4 o;
void main() {
    vec2 off = (uv * 2.0 - 1.0) * vec2(aspect, 1.0) * half_view; float here = texture(src, uv).a / sqrt(1.0 + dot(off, off)), c0 = clamp(abs(here - focus) / here * aperture, 0.0, 0.016); vec3 a = vec3(0.0); float w = 0.0;
    for (int i = 0; i < 15; i++) {
        float r = sqrt((float(i) + 0.5) / 15.0), t = float(i) * 2.39996;
        vec4 s = texture(src, uv + vec2(cos(t), sin(t) * aspect) * r * max(c0, 0.003));
        float k = 0.2 + dot(s.rgb, vec3(0.3)); a += s.rgb * k; w += k;
    }
    o = vec4(a / w, c0);
}
