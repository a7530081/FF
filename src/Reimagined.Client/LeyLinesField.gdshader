shader_type spatial;
render_mode unshaded, cull_disabled, blend_add, depth_draw_never;

uniform sampler2D primary_map : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D secondary_map : source_color, repeat_disable, filter_linear_mipmap;
uniform vec2 primary_scale=vec2(1.0);
uniform vec2 secondary_scale=vec2(1.0);
uniform vec2 primary_pan=vec2(0.0);
uniform vec2 secondary_pan=vec2(0.0);
uniform bool use_secondary=false;
uniform bool primary_is_mask=false;
uniform bool secondary_is_mask=false;
uniform vec4 tint : source_color=vec4(1.0);
uniform float brightness=1.0;

void fragment() {
    vec2 uv=(UV-vec2(0.5))*primary_scale+vec2(0.5)+primary_pan;
    vec3 color=texture(primary_map,uv).rgb;
    float mask=1.0;
    if (primary_is_mask) {
        mask=max(max(color.r,color.g),color.b);
        color=vec3(1.0);
    }
    if (use_secondary) {
        vec2 uv2=(UV2-vec2(0.5))*secondary_scale+vec2(0.5)+secondary_pan;
        vec3 secondary=texture(secondary_map,uv2).rgb;
        if (secondary_is_mask) mask*=max(max(secondary.r,secondary.g),secondary.b);
        else color*=secondary;
    }
    ALBEDO=color*tint.rgb*brightness;
    ALPHA=tint.a*mask;
}
