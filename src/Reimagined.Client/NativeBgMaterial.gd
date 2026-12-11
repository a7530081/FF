extends RefCounted

# Adapter for the installed bg.shpk / bgprop.shpk material shaders (TerritoryStream.gd and apply() for NativeScene).
# Approximate normal basis; native lighting, specular, detail and anti-tiling layers are not reproduced.
#
# Colour convention (2026-12-05, evidence/territories/bg-variants/colour/, docs/territory-pipeline.md "Colour
# convention"): the shared texture store holds the native texel bytes unchanged (AssetBridge Png.Write, no gamma
# transform, no sRGB chunk) and the game's pixel shader squares the sampled colour, i.e. decodes it to linear,
# before lighting. This Godot 4.7.2 gl_compatibility set-up already treats ALBEDO as encoded colour: a lit ALBEDO
# 0.5 under light energy 0.25 / 1 / 2 with no ambient reads 0.255 / 0.502 / 0.686 (decode, light, encode), and a
# StandardMaterial3D albedo texture reads the same as a plain ShaderMaterial sample. Squaring here as well decoded
# twice (dark, over-saturated). ALBEDO therefore receives the native colour in the shader's own (encoded) space:
# layer multipliers, the layer lerp / height blend and the vertex-paint formula are applied there exactly as the
# native shader applies them before its square; only the square itself is left to the engine. The engine decode is
# the sRGB curve, the native one an exponent of 2 (approximation, not identical).

# ---------------------------------------------------------------------------------------------------
# Material-key variants (2026-12-05). Evidence: installed bg.shpk / bgprop.shpk (D:/Download/nj4h96/raw/shpk,
# identified by the SqPack index2 hash of shader/sm5/shpk/<name>.shpk; bg.shpk sha256 af25cf80...), node
# pixel shaders disassembled with D3DDisassemble into evidence/territories/bg-variants/shpk/. Rules and
# their evidence level: docs/territory-pipeline.md, "BG material variants".
#   b616dc5a (texture/layer mode)  absent/669a451b: single layer, ColorMap1 never sampled (no reachable
#                                  pixel shader of the 36,964 nodes declares it);  1df2985c: lerp layers by
#                                  saturate(vertex alpha);  941820be: height blend (normal-map alpha, 07eda444).
#   4f4f0636=bd94649a (vertex paint) colour = max(layer colour * multiplier + vertex RGB - 0.5, 0), then squared by
#                                  the native shader (here: by the engine's decode, see the colour convention above).
#   a9a3ee25=72aaa9ae (alpha test)   discard when lerp(ColorMap alpha) < 29ac0223 (bg and bgprop).
#   36f72d5f (distance-faded anti-tiling noise, runtime noise table) is not reproduced: plain sampling.
#   bgprop.shpk: single layer, same constant layout; its only material key is a9a3ee25.
# Keys a material lists that are not in the package's material-key table (cbdfd5ec, 575ca84c, 0b59cee7,
# bfc2e0f7, 1a43d949, and 4f4f0636/575ca84c on bgprop) do not select a material shader and are ignored.
const VARIANT_CODE := """
shader_type spatial;
render_mode cull_disabled;
uniform sampler2D color0: filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D color1: filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal0: filter_linear_mipmap, repeat_enable;
uniform sampler2D normal1: filter_linear_mipmap, repeat_enable;
uniform sampler2D mask0: filter_linear_mipmap, repeat_enable;
uniform sampler2D mask1: filter_linear_mipmap, repeat_enable;
uniform vec4 common_scale = vec4(1.0);
uniform vec4 color_scale = vec4(1.0);
uniform vec4 mask_scale = vec4(1.0);
uniform vec3 multiplier0 = vec3(1.0);
uniform vec3 multiplier1 = vec3(1.0);
uniform float strength0 = 1.0;
uniform float strength1 = 1.0;
uniform vec4 height_params = vec4(0.0, 0.0, 0.0, 0.0);
uniform float alpha_threshold = 0.0;
// Emissive constant 38a64362 (mtrl constant, cbuffer g_MaterialParameter offset 208 = cb0[13].xyz), already passed through sqrt on the CPU:
// the native shader adds colour^2 * constant as linear emission and writes it sqrt-encoded, i.e. colour * sqrt(constant) in the encoded
// space used here. Zero for the 99 % of materials without the constant (no emission). See docs/territory-pipeline.md "Emissive".
uniform vec3 emissive = vec3(0.0);
vec3 unpack_normal(vec2 xy, float strength) {
    xy -= vec2(0.5);
    return normalize(vec3(xy * strength, max(sqrt(max(0.25-dot(xy,xy),0.0)),0.0001)));
}
void fragment() {
    vec4 uv = vec4(UV,UV2) * common_scale;
    vec4 cuv = uv * color_scale;
    vec4 muv = uv * mask_scale;
    vec4 c0 = texture(color0,cuv.xy);
    vec4 n0 = texture(normal0,uv.xy);
#if LAYER_MODE == 0
    vec4 c = vec4(c0.rgb * multiplier0, c0.a);
    vec3 n = unpack_normal(n0.rg,strength0);
    float rough = texture(mask0,muv.xy).g;
#else
    vec4 c1 = texture(color1,cuv.zw);
    vec4 n1 = texture(normal1,uv.zw);
#if LAYER_MODE == 1
    float blend = clamp(COLOR.a,0.0,1.0);
#else
    float va = COLOR.a - 0.5;
    float h = mix(n0.a, n1.a, height_params.y);
    float blend = clamp(clamp(abs(2.0*va) - height_params.x,0.0,1.0) * height_params.w * sign(va) + h,0.0,1.0);
#endif
    vec4 c = mix(vec4(c0.rgb * multiplier0, c0.a), vec4(c1.rgb * multiplier1, c1.a), blend);
    vec3 n = normalize(mix(unpack_normal(n0.rg,strength0),unpack_normal(n1.rg,strength1),blend));
    float rough = mix(texture(mask0,muv.xy).g,texture(mask1,muv.zw).g,blend);
#endif
#ifdef VERTEX_PAINT
    c.rgb = max(c.rgb + COLOR.rgb - vec3(0.5), vec3(0.0));
#endif
    // Encoded colour: the engine decodes ALBEDO (the native square), see the colour convention above.
    ALBEDO = c.rgb;
    EMISSION = c.rgb * emissive;
    NORMAL_MAP = n*0.5+0.5;
    ROUGHNESS = clamp(rough,0.0,1.0);
    METALLIC = 0.0;
#ifdef ALPHA_TEST
    ALPHA = c.a;
    ALPHA_SCISSOR_THRESHOLD = alpha_threshold;
#endif
}
"""

const DRAWN_SHADERS := ["bg.shpk", "bgprop.shpk"]
const LAYER_SINGLE := 0
const LAYER_VERTEX_ALPHA := 1
const LAYER_HEIGHT := 2
# Neutral tone for fallback surfaces without any albedo map (water/river): labelled, never white.
const NEUTRAL_WATER := Color(0.20, 0.27, 0.29)

# Debug switch for before/after frames (tests/client/DayNightCheck.gd env EMISSION=off); production leaves it on.
static var emission_enabled := true
# Emissive constants on layered (vertex-alpha / height) materials are NOT applied by default: the layered pixel shaders (ps 1815-1818,
# 1833+) multiply the constant by a per-instance value (v6.w, from the instance buffer) that a static scene does not have, and with the
# constant alone stone fences (w1f1 mtst1a) and wall trims glow like lamps (evidence/territories/lighting/daynight/sheet-emission-w1f1.png).
# The single-layer materials (lamp glass, lanterns, lights, crystal) carry the same constant and are drawn with it. Project choice, labelled.
static var emission_layered := false
static var _variant_shaders: Dictionary = {}
static var _shader_mutex := Mutex.new()

# Decide how a sidecar material is drawn. Returns {"draw": bool, "key": shader-variant key, "layer", "paint",
# "alpha", "reason": "adapter:<shader>|..." or "fallback:<why>", "notes": [unreproduced features]}.
static func classify(source: Dictionary) -> Dictionary:
    var shader := str(source.get("shader", ""))
    var keys: Dictionary = source.get("keys", {})
    var samplers := {}
    for texture in source.get("textures", []):
        samplers[str(texture.sampler)] = true
    var result := {"draw": false, "key": "", "layer": LAYER_SINGLE, "paint": false, "alpha": false, "notes": []}
    if not DRAWN_SHADERS.has(shader):
        result["reason"] = "fallback:shader " + shader
        return result
    if not samplers.has("g_SamplerColorMap0"):
        result["reason"] = "fallback:no ColorMap0"
        return result
    result["alpha"] = str(keys.get("a9a3ee25", "")) == "72aaa9ae"
    if shader == "bg.shpk":
        result["paint"] = str(keys.get("4f4f0636", "")) == "bd94649a"
        var mode := str(keys.get("b616dc5a", "669a451b"))
        if mode == "1df2985c" or mode == "941820be":
            if samplers.has("g_SamplerColorMap1"):
                result["layer"] = LAYER_HEIGHT if mode == "941820be" else LAYER_VERTEX_ALPHA
            else:
                # The game binds an engine default for the missing layer 1; unknown here (inferred: layer 0 only).
                result.notes.append("layer-1 maps absent: drawn as layer 0")
        elif samplers.has("g_SamplerColorMap1"):
            result.notes.append("ColorMap1 unused in texture mode " + mode)
        if keys.has("36f72d5f") and str(keys["36f72d5f"]) != "88a3965a":
            result.notes.append("36f72d5f anti-tiling not reproduced")
    result["draw"] = true
    result["key"] = "L%d%s%s" % [result.layer, "P" if result.paint else "", "A" if result.alpha else ""]
    result["reason"] = "adapter:" + shader + (" paint" if result.paint else "") + (" alpha-test" if result.alpha else "") \
        + ["", " layers-vertex-alpha", " layers-height"][result.layer]
    return result

static func variant_shader(key: String) -> Shader:
    _shader_mutex.lock()
    var shader: Shader = _variant_shaders.get(key)
    if shader == null:
        var defines := "#define LAYER_MODE %s\n" % key.substr(1, 1)
        if key.contains("P"):
            defines += "#define VERTEX_PAINT\n"
        if key.contains("A"):
            defines += "#define ALPHA_TEST\n"
        shader = Shader.new()
        # Normalise line endings first: with CRLF in this file the multi-line string keeps "\r\n", the insertion
        # point is not found, LAYER_MODE stays undefined and the shader fails to compile (seen 2026-12-05).
        shader.code = VARIANT_CODE.replace("\r\n", "\n").replace("shader_type spatial;\n", "shader_type spatial;\n" + defines)
        if not shader.code.contains("#define LAYER_MODE"):
            push_error("NativeBgMaterial: variant defines not inserted for " + key)
        _variant_shaders[key] = shader
    _shader_mutex.unlock()
    return shader

static func variant_keys() -> Array[String]:
    var keys: Array[String] = []
    for layer in [0, 1, 2]:
        for paint in ["", "P"]:
            for alpha in ["", "A"]:
                keys.append("L%d%s%s" % [layer, paint, alpha])
    return keys

# Create every variant shader up front (call on the main thread before worker builds).
static func warm_shaders() -> void:
    for key in variant_keys():
        variant_shader(key)

# The emissive constant 38a64362 as the shader's encoded-space factor (sqrt per channel; zero without the constant).
# Candidate reading (docs "Emissive"): the constant is the only emissive source the mtrl carries; the layered-variant pixel shaders
# multiply the colour by it (DXBC ps 1815/1833/1847), the default single-layer variant 1813 was not seen reading its xyz.
static func emissive_of(constants: Dictionary) -> Vector3:
    var value: Array = constants.get("38a64362", [0, 0, 0])
    if value.size() < 3 or (float(value[0]) <= 0.0 and float(value[1]) <= 0.0 and float(value[2]) <= 0.0):
        return Vector3.ZERO
    return Vector3(sqrt(maxf(float(value[0]), 0.0)), sqrt(maxf(float(value[1]), 0.0)), sqrt(maxf(float(value[2]), 0.0)))

# True when the material selects a layered texture mode (b616dc5a = vertex-alpha or height blend), even if its layer-1 maps are absent
# and the adapter therefore draws layer 0 only.
static func _layered_mode(source: Dictionary) -> bool:
    return str(source.get("keys", {}).get("b616dc5a", "669a451b")) in ["1df2985c", "941820be"]

# Build the adapter material for a classified sidecar material. load_texture(texture_entry: Dictionary,
# kind: String) -> Texture2D, kind is "color", "normal", "normal_height" (normal map whose alpha is read:
# height blend; must keep alpha, so not RGTC) or "mask". Returns null when the material is not drawable.
static func build(source: Dictionary, load_texture: Callable, info: Dictionary = {}) -> Material:
    if info.is_empty():
        info = classify(source)
    if not info.draw:
        return null
    var entries := {}
    for texture in source.get("textures", []):
        entries[str(texture.sampler)] = texture
    var material := ShaderMaterial.new()
    material.shader = variant_shader(info.key)
    material.resource_name = str(source.name)
    var layers := [0] if info.layer == LAYER_SINGLE else [0, 1]
    for layer in layers:
        for pair in [["color", "Color", "color"], ["normal", "Normal", "normal_height" if info.layer == LAYER_HEIGHT else "normal"], ["mask", "Specular", "mask"]]:
            var sampler := "g_Sampler" + str(pair[1]) + "Map" + str(layer)
            if not entries.has(sampler) and layer == 1:
                sampler = "g_Sampler" + str(pair[1]) + "Map0"
            if entries.has(sampler):
                var texture: Texture2D = load_texture.call(entries[sampler], str(pair[2]))
                if texture == null and pair[0] == "color" and layer == 0:
                    return null
                material.set_shader_parameter(str(pair[0]) + str(layer), texture)
    var constants: Dictionary = source.get("constants", {})
    for pair in [["common_scale", "bb99cf76"], ["color_scale", "a5d02c52"], ["mask_scale", "8d03a782"]]:
        var value: Array = constants.get(pair[1], [1, 1, 1, 1])
        material.set_shader_parameter(pair[0], Vector4(value[0], value[1], value[2], value[3]))
    for pair in [["multiplier0", "2c2a34dd"], ["multiplier1", "3f8ac211"]]:
        var value: Array = constants.get(pair[1], [1, 1, 1])
        material.set_shader_parameter(pair[0], Vector3(value[0], value[1], value[2]))
    material.set_shader_parameter("strength0", float(constants.get("b5545fbb", [1])[0]))
    material.set_shader_parameter("strength1", float(constants.get("793ac5a3", [1])[0]))
    # Package defaults (bg.shpk/bgprop.shpk defaults block): 07eda444 = 0,0,0,0; 29ac0223 = 0.
    var height: Array = constants.get("07eda444", [0, 0, 0, 0])
    material.set_shader_parameter("height_params", Vector4(height[0], height[1], height[2], height[3]))
    material.set_shader_parameter("alpha_threshold", float(constants.get("29ac0223", [0])[0]))
    var glow := emissive_of(constants) if emission_enabled and (not _layered_mode(source) or emission_layered) else Vector3.ZERO
    material.set_shader_parameter("emissive", glow)
    if glow != Vector3.ZERO:
        material.set_meta("bg_emissive", glow)
    material.set_meta("bg_variant", info.reason)
    return material

# Labelled fallback for a surface the adapter does not draw. `source` is the sidecar entry or {} (no sidecar);
# `old` the glTF material; `albedo` the bound glTF base-colour texture or null.
static func fallback(source: Dictionary, old: StandardMaterial3D, albedo: Texture2D) -> Material:
    var shader := str(source.get("shader", ""))
    var material: StandardMaterial3D = old.duplicate()
    material.vertex_color_use_as_albedo = false
    material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
    material.albedo_texture = albedo
    if shader in ["verticalfog.shpk", "lightshaft.shpk"]:
        # Volume effects: an opaque stand-in would be wrong; not drawn (label kept for the census).
        material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
        material.albedo_texture = null
        material.albedo_color = Color(0, 0, 0, 0)
        material.set_meta("bg_variant", "fallback:hidden " + shader)
    elif albedo == null and shader in ["water.shpk", "river.shpk"]:
        # No albedo map exists (WaveMap/WhitecapMap only): neutral labelled tone instead of white.
        material.transparency = BaseMaterial3D.TRANSPARENCY_DISABLED
        material.albedo_color = NEUTRAL_WATER
        material.roughness = 0.15
        material.set_meta("bg_variant", "fallback:neutral " + shader)
    else:
        if shader != "" and str(source.get("keys", {}).get("a9a3ee25", "")) != "72aaa9ae":
            material.transparency = BaseMaterial3D.TRANSPARENCY_DISABLED
        material.set_meta("bg_variant", "fallback:diffuse " + (shader if shader != "" else "no sidecar"))
    material.resource_name = old.resource_name
    return material

static func apply(model: Node, model_path: String) -> Dictionary:
    var sidecar := model_path.get_base_dir().path_join("bg-materials.json")
    if not FileAccess.file_exists(sidecar):
        return {"surfaces":0}
    var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(sidecar))
    var materials := {}
    var sources := {}
    var issues: Array[String] = []
    var cache := {}
    var loader := func(entry: Dictionary, _kind: String) -> Texture2D:
        var path := sidecar.get_base_dir().path_join(str(entry.file))
        if not cache.has(path):
            var image := Image.load_from_file(path)
            if image == null or image.is_empty():
                cache[path] = null
            else:
                image.generate_mipmaps()
                cache[path] = ImageTexture.create_from_image(image)
        return cache[path]
    for source in data.materials:
        sources[source.name] = source
        var info := classify(source)
        if not info.draw:
            issues.append(str(info.reason) + ": " + str(source.name))
            continue
        var material := build(source, loader, info)
        if material == null:
            issues.append("Missing Map0 texture: " + str(source.name))
            continue
        materials[source.name] = material
    var changed := 0
    for mesh in model.find_children("*","MeshInstance3D",true,false):
        for surface in range(mesh.mesh.get_surface_count()):
            var old: Material = mesh.get_active_material(surface)
            if old != null and materials.has(old.resource_name):
                mesh.set_surface_override_material(surface,materials[old.resource_name])
                changed += 1
            elif old is StandardMaterial3D:
                # Vertex colour must not tint or erase fallback surfaces.
                mesh.set_surface_override_material(surface,fallback(sources.get(old.resource_name, {}), old, old.albedo_texture))
    return {"surfaces":changed,"materials":materials.size(),"issues":issues,
        "scope":"bg/bgprop material-key variants (layer mode, vertex paint, alpha test) per installed DXBC; approximate normal basis, native lighting/specular/detail/anti-tiling layers not reproduced."}
