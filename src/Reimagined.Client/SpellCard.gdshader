shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;

uniform sampler2D sprite_map : source_color, filter_linear, repeat_disable;
uniform bool alpha_mask = false;
uniform vec4 tint : source_color = vec4(1.0);
uniform vec2 card_size = vec2(1.0);
uniform float angle = 0.0;

void vertex() {
	float c = cos(angle);
	float s = sin(angle);
	vec2 card = VERTEX.xy * card_size;
	vec2 offset = mat2(vec2(c, s), vec2(-s, c)) * card;
	MODELVIEW_MATRIX = mat4(vec4(1.0, 0.0, 0.0, 0.0), vec4(0.0, 1.0, 0.0, 0.0),
		vec4(0.0, 0.0, 1.0, 0.0), VIEW_MATRIX * MODEL_MATRIX[3]);
	VERTEX = vec3(offset, 0.0);
}

void fragment() {
	vec4 texel = texture(sprite_map, UV);
	vec2 edge = abs(UV - vec2(0.5));
	float feather = 1.0 - smoothstep(0.34, 0.5, max(edge.x, edge.y));
	ALBEDO = tint.rgb * (alpha_mask ? vec3(1.0) : texel.rgb);
	ALPHA = tint.a * texel.a * feather;
}
