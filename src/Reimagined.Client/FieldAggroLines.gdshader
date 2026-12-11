shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, fog_disabled;

void fragment() {
    float edge = abs(UV.y * 2.0 - 1.0);
    float glow = 1.0 - smoothstep(0.08, 1.0, edge);
    float core = 1.0 - smoothstep(0.03, 0.30, edge);
    ALBEDO = mix(vec3(1.0, 0.87, 0.15), vec3(1.0, 0.99, 0.55), core);
    ALPHA = glow * 0.85 + core * 0.15;
}
