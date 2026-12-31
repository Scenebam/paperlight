#version 330
// How much nearby paper stands above this point: the dark that gathers under lifted edges.
in vec2 uv; uniform sampler2D height; uniform float scale, aspect; out vec4 o;
void main() {
    float z = texture(height, uv).r, a = 0.0, w = 0.0;
    for (int i = 0; i < 24; i++) {
        float r = sqrt((float(i) + 0.5) / 24.0), t = float(i) * 2.39996;
        vec2 d = vec2(cos(t), sin(t) * aspect) * r * scale;
        float up = texture(height, uv + d).r - z;
        a += clamp(up / (r * 0.16 + 0.02), 0.0, 1.0); w += 1.0;
    }
    o = vec4(1.0 - a / w);
}
