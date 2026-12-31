#version 330
in vec2 uv; uniform sampler2D place; uniform vec2 texel; out vec4 o;
void main() { float a = 0.0; for (int y = -1; y < 2; y++) for (int x = -1; x < 2; x++) a += texture(place, uv + vec2(x, y) * texel * 1.4).r; o = vec4(a / 9.0); }
