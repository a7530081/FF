shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;

uniform sampler2D destination : source_color, filter_linear;

void fragment() {
    vec2 edge = min(UV, vec2(1.0) - UV);
    ALBEDO = texture(destination, UV).rgb;
    ALPHA = smoothstep(0.0, 0.19, edge.x) * smoothstep(0.0, 0.16, edge.y);
}
