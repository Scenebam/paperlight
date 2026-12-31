#version 330
in vec2 v_uv; uniform sampler2D tex; uniform vec4 uv_rect; uniform float wipe; uniform vec2 wipe_dir; uniform float solid;  // solid: least cover that counts as paper
void main() {
    if (texture(tex, uv_rect.xy + v_uv * uv_rect.zw).r < solid) discard;
    if (wipe < 1.0 && dot(v_uv - 0.5, wipe_dir) + 0.5 > (solid > 0.9 ? wipe - 0.02 : wipe)) discard;
}
