shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled, blend_mix;

uniform sampler2D first : source_color, repeat_disable, filter_linear_mipmap;
uniform sampler2D second : source_color, repeat_disable, filter_linear_mipmap;
uniform bool dual;
uniform bool billboard;
uniform bool primary_mask;
uniform bool secondary_mask;
uniform ivec2 color_alpha_op;
uniform ivec2 border_a;
uniform ivec2 border_b;
uniform vec4 uv_a=vec4(1,1,0,0);
uniform vec4 uv_b=vec4(1,1,0,0);
uniform vec4 tint : source_color=vec4(1);
uniform float intensity=1.0;

void vertex() {
    if (billboard) {
        MODELVIEW_MATRIX=VIEW_MATRIX*mat4(vec4(INV_VIEW_MATRIX[0].xyz*length(MODEL_MATRIX[0].xyz),0),
            vec4(INV_VIEW_MATRIX[1].xyz*length(MODEL_MATRIX[1].xyz),0),vec4(INV_VIEW_MATRIX[2].xyz*length(MODEL_MATRIX[2].xyz),0),MODEL_MATRIX[3]);
    }
}

float boundary(float uv, int mode) {
    if (mode==1) return clamp(uv,0.0,1.0);
    if (mode==2) return 1.0-abs(mod(uv,2.0)-1.0);
    return fract(uv);
}
vec2 transform_uv(vec2 p,vec4 stage,ivec2 mode) {
    vec2 q=(p-.5)*stage.xy+.5+stage.zw;
    return vec2(boundary(q.x,mode.x),boundary(q.y,mode.y));
}
vec4 rgba(vec4 color,bool mask) {
    return mask ? vec4(vec3(1),color.a*max(color.r,max(color.g,color.b))) : color;
}
void fragment() {
    vec4 c=rgba(texture(first,transform_uv(UV,uv_a,border_a)),primary_mask);
    if (dual) {
        vec4 b=rgba(texture(second,transform_uv(UV,uv_b,border_b)),secondary_mask);
        if (color_alpha_op.x==0) c.rgb*=b.rgb;
        else if (color_alpha_op.x==1) c.rgb+=b.rgb;
        else if (color_alpha_op.x==2) c.rgb=max(vec3(0),c.rgb-b.rgb);
        else if (color_alpha_op.x==3) c.rgb=max(c.rgb,b.rgb);
        else if (color_alpha_op.x==4) c.rgb=min(c.rgb,b.rgb);
        if (color_alpha_op.y==0) c.a*=b.a;
        else if (color_alpha_op.y==1) c.a=max(c.a,b.a);
        else if (color_alpha_op.y==2) c.a=min(c.a,b.a);
    }
    ALBEDO=c.rgb*tint.rgb*intensity*COLOR.rgb;
    ALPHA=c.a*tint.a*COLOR.a;
}
