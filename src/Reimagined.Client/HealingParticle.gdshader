shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;

uniform sampler2D source_texture : source_color, filter_linear_mipmap;
uniform sampler2D scene_color : hint_screen_texture, repeat_disable, filter_nearest;
uniform vec4 tint : source_color = vec4(1.0);
uniform bool billboard = true;
uniform float turn = 0.0;
uniform bool screen_blend = false;
uniform bool mirror_quadrants = false;
uniform float brightness = 1.0;

void vertex() {
    if (billboard) {
        vec3 scale = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
        mat2 rotation = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn)));
        VERTEX.xy = rotation * VERTEX.xy;
        MODELVIEW_MATRIX = VIEW_MATRIX * mat4(
            vec4(INV_VIEW_MATRIX[0].xyz * scale.x, 0.0),
            vec4(INV_VIEW_MATRIX[1].xyz * scale.y, 0.0),
            vec4(INV_VIEW_MATRIX[2].xyz * scale.z, 0.0), MODEL_MATRIX[3]);
    }
}

void fragment() {
    vec2 sample_uv = UV;
    if (mirror_quadrants) {
        vec2 half_texel = 0.5 / vec2(textureSize(source_texture, 0));
        sample_uv = clamp(1.0 - abs(2.0 * UV - 1.0), half_texel, 1.0 - half_texel);
    }
    vec4 source = texture(source_texture, sample_uv) * tint;
    if (!billboard) { source *= COLOR; }
    vec3 background = textureLod(scene_color, SCREEN_UV, 0.0).rgb;
    vec3 light = source.rgb * brightness;
    vec3 glow = screen_blend ? background + (1.0 - background) * light : background + light;
    // Preserve the native hue on very bright arena floors where additive light clips to white.
    float bright = smoothstep(0.68, 0.98, dot(background, vec3(0.2126, 0.7152, 0.0722)));
    float energy = max(source.r, max(source.g, source.b));
    vec3 hue = source.rgb / max(0.001, energy);
    ALBEDO = mix(glow, hue * 0.72, bright);
    ALPHA = source.a * mix(1.0, clamp(energy * brightness, 0.0, 1.0), bright);
}
