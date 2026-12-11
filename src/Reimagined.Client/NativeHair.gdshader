shader_type spatial;
render_mode cull_disabled;
uniform sampler2D source_normal : filter_linear_mipmap_anisotropic;
uniform sampler2D source_mask : filter_linear_mipmap_anisotropic;
uniform vec4 swatch : source_color;
uniform vec4 highlight_swatch : source_color;
uniform float coverage_cutoff;
uniform vec3 diffuse_multiplier;

void fragment() {
    vec4 hair=texture(source_normal,UV);
    vec4 mask=texture(source_mask,UV);
    ALPHA=hair.a;
    ALPHA_SCISSOR_THRESHOLD=coverage_cutoff;
    vec2 xy=hair.rg*2.0-1.0;
    vec3 mapped=vec3(xy,sqrt(max(0.0,1.0-dot(xy,xy))));
    // The native MDL supplies normals and UVs. Reconstruct tangents for its double-sided hair cards.
    vec3 p1=dFdx(VERTEX),p2=dFdy(VERTEX);
    vec2 uv1=dFdx(UV),uv2=dFdy(UV);
    vec3 a=cross(p2,NORMAL),b=cross(NORMAL,p1);
    vec3 t=a*uv1.x+b*uv2.x,bt=a*uv1.y+b*uv2.y;
    float scale=inversesqrt(max(1e-8,max(dot(t,t),dot(bt,bt))));
    NORMAL=normalize(NORMAL*mapped.z+scale*(t*mapped.x+bt*mapped.y));
    ALBEDO=mix(swatch.rgb,highlight_swatch.rgb,hair.b)*diffuse_multiplier*mix(0.48,1.12,mask.a);
    ROUGHNESS=mask.g;
    SPECULAR=mask.r;
    AO=mask.a*mask.a;
    AO_LIGHT_AFFECT=0.55;
}

void light() {
    // Hair cards share a two-sided lobe to avoid dark reverse faces at strand overlaps.
    float wrap=0.35+0.65*abs(dot(NORMAL,LIGHT));
    DIFFUSE_LIGHT+=ATTENUATION*LIGHT_COLOR*(wrap/PI);
    float highlight=pow(abs(dot(NORMAL,normalize(LIGHT+VIEW))),mix(56.0,18.0,ROUGHNESS));
    SPECULAR_LIGHT+=ATTENUATION*LIGHT_COLOR*highlight*SPECULAR_AMOUNT*0.012*mix(vec3(0.22),ALBEDO,0.55);
}
