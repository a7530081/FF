shader_type spatial;
render_mode cull_disabled;
uniform sampler2D source_base : source_color, filter_linear_mipmap;
uniform sampler2D original_mask : filter_linear_mipmap;
uniform vec4 swatch : source_color = vec4(1.0);
uniform bool iris = false;

void fragment() {
    vec3 base = texture(source_base, UV).rgb;
    float influence = texture(original_mask, UV).r;
    ALBEDO = base * mix(vec3(1.0), swatch.rgb, influence);
    ROUGHNESS = iris ? 0.24 : 0.79;
    SPECULAR = iris ? 0.56 : 0.31;
}
