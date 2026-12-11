extends MeshInstance3D

# Isolated native Quad component evaluation. This is deliberately not an AVFX
# emitter/scheduler replacement. The caller advances ORIGINAL FRAME VALUES.
var native_particle: Dictionary
var source_effect: String
var source_particle_index: int
var shader_material: ShaderMaterial
const Curves = preload("NativeVfxCurves.gd")
static var shared_shader: Shader
static var texture_cache: Dictionary = {}

static func nonzero_keys(curve: Variant, expected: float = 0.0) -> bool:
    if curve == null:
        return false
    for key in curve.get("keys", []):
        if absf(float(key["data"][2]) - expected) > 0.00001:
            return true
    for nested in curve.get("components", {}).values():
        if nonzero_keys(nested, expected):
            return true
    return false

static func capability(effect: Dictionary, particle_index: int) -> Dictionary:
    var p: Dictionary = effect["particles"][particle_index]
    var failures: Array = []
    if p["type"] != 8: failures.append("non-Quad geometry")
    if p["drawMode"] != 2: failures.append("non-Add blend equation")
    if p["fields"].get("RBDT") != 5: failures.append("non-ScreenBillboard direction")
    if p["life"].get("value") == null or p["life"].get("random", 0.0) != 0.0: failures.append("non-deterministic lifetime")
    if nonzero_keys(p["transform"].get("rotation")): failures.append("rotation curves")
    if p["fields"].get("DsSp", 0) != 0: failures.append("soft particle depth shader")
    for transform_name in ["position", "rotation", "scale"]:
        var transform_curve: Variant = p["transform"].get(transform_name)
        if transform_curve != null:
            for axis in ["XR", "YR", "ZR"]:
                if nonzero_keys(transform_curve.get("components", {}).get(axis)):
                    failures.append(transform_name + " random " + axis)
    var color: Dictionary = p["transform"]["color"].get("components", {})
    for tag in ["RanR", "RanG", "RanB", "RanA", "RBri"]:
        if nonzero_keys(color.get(tag)): failures.append("color random " + tag)
    for tag in ["SclR", "SclG", "SclB", "Bri"]:
        if nonzero_keys(color.get(tag), 1.0): failures.append("unimplemented color multiplier " + tag)
    for uv in p["uvSets"]:
        if uv["fields"].get("CUvT", 0) != 0: failures.append("position-derived UV")
        if nonzero_keys(uv.get("scale"), 1.0): failures.append("UV scale animation")
        if nonzero_keys(uv.get("scroll")): failures.append("UV scroll animation")
        if nonzero_keys(uv.get("rotation")): failures.append("UV rotation animation")
    for channel in ["TC2", "TC3", "TC4", "TN", "TR", "TD", "TP"]:
        if p["textures"][channel]["fields"].get("bEna", 0): failures.append("active " + channel)
    var tc1: Dictionary = p["textures"]["TC1"]
    if tc1["fields"].get("bEna") != 1 or tc1["textureIndices"].size() != 1: failures.append("non-single-mask TC1")
    if tc1["fields"].get("bUSC", 0) or tc1["fields"].get("bPFC", 0): failures.append("screen-copy texture")
    return {"component_supported": failures.is_empty(), "unsupported": failures, "shader_parity": false, "scope": "Narrow source component; exact game shader and implicit quad units unaccepted"}

func configure(effect: Dictionary, particle_index: int) -> Error:
    if not capability(effect, particle_index)["component_supported"]:
        return ERR_UNAVAILABLE
    var particle: Dictionary = effect["particles"][particle_index]
    if particle["type"] != 8 or particle["drawMode"] != 2 or particle["fields"].get("RBDT") != 5:
        return ERR_UNAVAILABLE
    var tc1: Dictionary = particle["textures"]["TC1"]
    if tc1["fields"].get("bEna") != 1 or tc1["textureIndices"].size() != 1:
        return ERR_UNAVAILABLE
    for channel in ["TC2", "TC3", "TC4", "TN", "TR", "TD", "TP"]:
        if particle["textures"][channel]["fields"].get("bEna", 0):
            return ERR_UNAVAILABLE
    native_particle = particle
    source_effect = effect["nativePath"]
    source_particle_index = particle_index
    var texture: Dictionary = effect["textures"][int(tc1["textureIndices"][0])]
    if not texture_cache.has(texture["path"]):
        var image := Image.load_from_file(texture["path"])
        if image == null:
            return ERR_CANT_OPEN
        texture_cache[texture["path"]] = ImageTexture.create_from_image(image)
    var quad := QuadMesh.new()
    quad.size = Vector2.ONE
    mesh = quad
    var shader := shared_shader
    if shader == null:
        shader = Shader.new()
        shader.code = """shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never;
uniform sampler2D native_texture : source_color, filter_linear, repeat_disable;
uniform vec4 native_color = vec4(1.0);
uniform bool native_alpha_mask_only = false;
void vertex() {
    MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
    MODELVIEW_MATRIX[0] *= length(MODEL_MATRIX[0].xyz);
    MODELVIEW_MATRIX[1] *= length(MODEL_MATRIX[1].xyz);
}
void fragment() {
    vec4 source = texture(native_texture, UV);
    ALBEDO = (native_alpha_mask_only ? vec3(1.0) : source.rgb) * native_color.rgb;
    ALPHA = source.a * native_color.a;
}
"""
        shared_shader = shader
    shader_material = ShaderMaterial.new()
    shader_material.shader = shader
    shader_material.set_shader_parameter("native_texture", texture_cache[texture["path"]])
    shader_material.set_shader_parameter("native_alpha_mask_only", texture.get("maskOnly", false))
    material_override = shader_material
    return OK

static func evaluate(curve: Variant, frame: float, component: int = 2, fallback: float = 1.0) -> float:
    return Curves.evaluate(curve, frame, component, fallback, component != 2)

static func legacy_linear_evaluate(curve: Variant, frame: float, component: int = 2, fallback: float = 1.0) -> float:
    if curve == null or curve.get("keys", []).is_empty():
        return fallback
    var keys: Array = curve["keys"]
    if frame <= float(keys[0]["time"]):
        return float(keys[0]["data"][component])
    for index in range(1, keys.size()):
        var next: Dictionary = keys[index]
        if frame <= float(next["time"]):
            var previous: Dictionary = keys[index - 1]
            if int(next["type"]) == 2:
                return float(previous["data"][component]) if frame < float(next["time"]) else float(next["data"][component])
            if int(next["type"]) != 1:
                push_error("Spline is outside this narrow linear-curve capability probe")
                return fallback
            var amount := inverse_lerp(float(previous["time"]), float(next["time"]), frame)
            return lerpf(float(previous["data"][component]), float(next["data"][component]), amount)
    return float(keys[-1]["data"][component])

func advance_native_frame(frame: float) -> Dictionary:
    var transform_data: Dictionary = native_particle["transform"]
    var scale_curve: Dictionary = transform_data["scale"]
    var axes: Dictionary = scale_curve.get("components", {})
    var source_scale := Curves.vector(scale_curve, frame, Vector3.ONE)
    var sx := source_scale.x
    var sy := source_scale.y
    scale = source_scale
    position = Curves.vector(transform_data["position"], frame, Vector3.ZERO)
    var color_curves: Dictionary = transform_data["color"].get("components", {})
    var rgb: Variant = color_curves.get("RGB")
    var color := Color(Curves.evaluate(rgb, frame, 0, 1.0, true), Curves.evaluate(rgb, frame, 1, 1.0, true), Curves.evaluate(rgb, frame, 2, 1.0, true), evaluate(color_curves.get("A"), frame))
    color.a *= evaluate(color_curves.get("SclA"), frame)
    shader_material.set_shader_parameter("native_color", color)
    visible = frame >= 0 and frame <= float(native_particle["life"]["value"])
    return {"source_effect": source_effect, "particle_index": source_particle_index, "native_frame": frame, "scale": [sx, sy], "rgba": [color.r, color.g, color.b, color.a], "visible": visible}
