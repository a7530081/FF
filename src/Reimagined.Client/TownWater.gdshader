shader_type spatial;
render_mode cull_disabled;

uniform sampler2D wave0 : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D wave1 : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 tint0;
uniform vec3 tint1;
uniform vec3 surfaceTint;
varying vec2 water_position;

void vertex() {
    water_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
    vec2 small = texture(wave0, water_position * 0.06 + vec2(TIME * 0.009, TIME * 0.003)).rg * 2.0 - 1.0;
    vec2 broad = texture(wave1, water_position * 0.026 + vec2(-TIME * 0.002, TIME * 0.005)).rg * 2.0 - 1.0;
    vec2 slope = small * 0.23 + broad * 0.4;
    NORMAL_MAP = normalize(vec3(slope,1.0)) * 0.5 + 0.5;
    float grazing = pow(1.0-clamp(dot(NORMAL,VIEW),0.0,1.0),3.0);
    vec3 body = mix(tint0, tint1, clamp(0.5+0.5*broad.y,0.0,1.0));
    float moving_glint = smoothstep(0.22, 0.58, abs(small.x * 0.60 + broad.y * 0.40));
    vec3 surface = mix(body, surfaceTint, 0.025 + 0.21 * grazing + moving_glint * 0.14);
    if (OUTPUT_IS_SRGB) {
        surface = sqrt(surface);
    }
    ALBEDO = surface;
    EMISSION = surface*(0.18+0.14*grazing);
    ROUGHNESS = mix(0.3,0.13,grazing);
    SPECULAR = 0.85;
}
