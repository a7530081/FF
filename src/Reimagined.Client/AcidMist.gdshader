shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;

uniform sampler2D smoke : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D cloud : source_color, repeat_disable, filter_linear_mipmap;
uniform sampler2D scene_depth : hint_depth_texture, repeat_disable, filter_nearest;
uniform bool use_cloud=false;
uniform bool billboard=false;
uniform vec4 tint : source_color;
uniform float brightness=1.0;
uniform vec2 uv_scale=vec2(1.0);
uniform vec2 uv_scroll=vec2(0.0);

void vertex() {
    if (billboard) {
        MODELVIEW_MATRIX=VIEW_MATRIX*mat4(
            vec4(INV_VIEW_MATRIX[0].xyz*length(MODEL_MATRIX[0].xyz),0.0),
            vec4(INV_VIEW_MATRIX[1].xyz*length(MODEL_MATRIX[1].xyz),0.0),
            vec4(INV_VIEW_MATRIX[2].xyz*length(MODEL_MATRIX[2].xyz),0.0),MODEL_MATRIX[3]);
    }
}

void fragment() {
    // The embedded model's triangles wind counterclockwise on its outer face.
    if (!billboard && FRONT_FACING) discard;
    vec4 sample_color=texture(smoke,(UV-0.5)*uv_scale+0.5+uv_scroll);
    if (use_cloud) sample_color*=texture(cloud,UV);
    float raw_depth=texture(scene_depth,SCREEN_UV).r;
    vec2 xy=2.0*SCREEN_UV-1.0;
    float z=mix(CLIP_SPACE_FAR,1.0,raw_depth);
    vec4 background=INV_PROJECTION_MATRIX*vec4(xy,z,1.0);
    float separation=VERTEX.z-background.z/background.w;
    ALBEDO=sample_color.rgb*tint.rgb*brightness*COLOR.rgb;
    ALPHA=sample_color.a*tint.a*COLOR.a*smoothstep(0.0,1.0,separation);
}
