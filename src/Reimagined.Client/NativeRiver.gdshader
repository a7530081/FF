shader_type spatial;
render_mode cull_disabled;

uniform sampler2D wave : filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D whitecap : filter_linear_mipmap_anisotropic,repeat_enable;
uniform vec3 tint0;
uniform vec3 tint1;
uniform vec3 surface_tint;
uniform float flow;

void fragment() {
    vec2 stream=UV+vec2(0.0,TIME*flow);
    vec2 slopes=texture(wave,stream).rg*2.0-1.0;
    float ripple=texture(wave,stream*1.7+slopes*0.025).g;
    float foam=smoothstep(0.66,0.92,texture(whitecap,stream+slopes*0.02).r);
    float grazing=pow(1.0-clamp(dot(NORMAL,VIEW),0.0,1.0),2.5);
    vec3 color=mix(tint0,tint1,0.14+0.33*ripple);
    color=mix(color,surface_tint,0.12+0.38*grazing);
    color=mix(color,tint1,0.43*foam);
    ALBEDO=OUTPUT_IS_SRGB?sqrt(color):color;
    NORMAL_MAP=normalize(vec3(slopes*0.43,1.0))*0.5+0.5;
    ROUGHNESS=0.24;
    SPECULAR=0.68;
    ALPHA=0.52+0.2*grazing+0.13*foam;
}
