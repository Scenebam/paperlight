#version 330
// One vertex path for everything: flat sheets that can roll along two lines, and solid props (roll off).
in vec3 in_pos; in vec3 in_nrm; in vec2 in_uv;
uniform mat4 model, view_proj;
uniform vec4 curl_a, curl_b;      // xy = point on the crease, zw = unit direction the paper rolls towards
uniform vec2 curl_ra, curl_rb;    // x = roll radius (0 = off), y = most it may turn, radians
uniform vec4 wave;                // amplitude, frequency x, frequency y, phase
invariant gl_Position;
out vec3 v_pos; out vec3 v_nrm; out vec3 v_tan; out vec2 v_uv;

vec3 roll(vec3 p, vec4 line, vec2 r) {
    if (r.x <= 0.0) return p;
    float s = dot(p.xy - line.xy, line.zw);
    if (s <= 0.0) return p;
    float turn = min(s / r.x, r.y), rest = max(s - r.x * r.y, 0.0);
    float along = (r.x + p.z * -1.0) * sin(turn) + rest * cos(turn);
    float up = r.x - (r.x - p.z) * cos(turn) + rest * sin(turn);
    up += 0.0015 * max(turn - 3.1416, 0.0);
    return vec3(p.xy + line.zw * (along - s), up);
}
vec3 bend(vec3 p) {
    p.z += wave.x * (sin(p.x * wave.y + wave.w) * cos(p.y * wave.z + wave.w * 1.7) + 1.0);
    return roll(roll(p, curl_a, curl_ra), curl_b, curl_rb);
}
void main() {
    vec3 p = bend(in_pos), n = in_nrm, t = abs(in_nrm.x) > 0.99 ? vec3(0, 1, 0) : vec3(1, 0, 0);
    if (abs(in_nrm.z) > 0.99 && (curl_ra.x > 0.0 || curl_rb.x > 0.0 || wave.x > 0.0)) {
        float e = 0.004;
        vec3 dx = bend(in_pos + vec3(e, 0, 0)) - p, dy = bend(in_pos + vec3(0, e, 0)) - p;
        n = normalize(cross(dx, dy)); t = normalize(dx);
    }
    vec4 w = model * vec4(p, 1);
    v_pos = w.xyz; v_nrm = mat3(model) * n; v_tan = mat3(model) * t; v_uv = in_uv;
    gl_Position = view_proj * w;
}
