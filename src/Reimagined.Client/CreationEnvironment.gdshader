shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled;
uniform sampler2D native_map : repeat_enable, filter_linear;
uniform vec3 particle_tint;
uniform bool mask_only;
uniform float intensity;
uniform float drift;

void fragment() {
    vec4 sample_color = texture(native_map, UV + vec2(TIME * drift, 0.0));
    ALBEDO = (mask_only ? vec3(1.0) : sample_color.rgb) * particle_tint * intensity;
    ALPHA = sample_color.a * COLOR.a;
}
