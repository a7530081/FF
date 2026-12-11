extends Node3D

const Assets = preload("NativeAssetResolver.gd")
const ActionLibrary = preload("NativeActionLibrary.gd")

var phase: String
var element: String
var age: float
var lifetime: float
var tracked_actor: Node3D
var anchor: Vector3
var layers: Array[Dictionary] = []

static func load_library(project_root: String, job: String) -> Dictionary:
    var data = Assets.load_presentation(project_root, job)
    if data.is_empty(): return {}
    for native_path in data.textures:
        var entry: Dictionary = data.textures[native_path]
        var image = Image.load_from_file(entry.resolvedFile)
        if image == null or image.is_empty():
            var report: Dictionary = Assets.reports[project_root.path_join(job)]
            report.status = "import_unverified"
            report.issues.append({"status":"image_decode_failed","nativePath":native_path,"file":entry.resolvedFile})
            return {}
        if entry.format == "A8":
            # The source stores opacity only. Supply white RGB for modulation.
            image.convert(Image.FORMAT_RGBA8)
            var pixels = image.get_data()
            for offset in range(0,pixels.size(),4):
                pixels[offset] = 255
                pixels[offset+1] = 255
                pixels[offset+2] = 255
            image = Image.create_from_data(image.get_width(),image.get_height(),false,Image.FORMAT_RGBA8,pixels)
        image.generate_mipmaps()
        entry.texture = ImageTexture.create_from_image(image)
    for effect in data.effects.values():
        var converted = []
        for model in effect.models:
            converted.append(_native_mesh(model))
        effect.meshes = converted
    return data

static func _native_mesh(model: Dictionary) -> ArrayMesh:
    if model.indices.is_empty(): return null
    var points = PackedVector3Array()
    var uv = PackedVector2Array()
    var colors = PackedColorArray()
    for v in model.positions: points.append(Vector3(v[0],v[1],v[2]))
    # Draw UVs for a full native AVFX panel span -0.5..+0.5 around the pivot.
    # Godot samples textures from 0..1. Keep authored tiling outside that span.
    for t in model.uv: uv.append(Vector2(t[0]+0.5,t[1]+0.5))
    for c in model.colors: colors.append(Color8(int(c[0]),int(c[1]),int(c[2]),int(c[3])))
    var arrays = []
    arrays.resize(Mesh.ARRAY_MAX)
    arrays[Mesh.ARRAY_VERTEX] = points
    arrays[Mesh.ARRAY_TEX_UV] = uv
    arrays[Mesh.ARRAY_COLOR] = colors
    arrays[Mesh.ARRAY_INDEX] = PackedInt32Array(model.indices)
    var mesh = ArrayMesh.new()
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
    return mesh

func _layer(data: Dictionary, path: String, index: int, motion: String, quad: QuadMesh, copy: int = 0) -> void:
    var effect: Dictionary = data.effects[path]
    var p: Dictionary = effect.particles[index]
    if p.texture == null: return
    var surface: Texture2D = texture_of(data,p.texture)
    if surface == null: return
    var node = MeshInstance3D.new()
    if p.model != null and int(p.model) < effect.meshes.size(): node.mesh = effect.meshes[int(p.model)]
    if node.mesh == null: node.mesh = quad
    var mat = StandardMaterial3D.new()
    mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    mat.cull_mode = BaseMaterial3D.CULL_DISABLED
    mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD if int(p.blend) in [2,4] or motion == "gust" else BaseMaterial3D.BLEND_MODE_MIX
    mat.albedo_texture = surface
    if node.mesh == quad:
        mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
        mat.billboard_keep_scale = true
    else: mat.vertex_color_use_as_albedo = true
    node.material_override = mat
    node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    add_child(node)
    layers.append({"node":node,"mat":mat,"particle":p,"motion":motion,"copy":copy})

# Libraries loaded by load_library hold every texture; the shared action library decodes on demand.
static func texture_of(data: Dictionary, native: String) -> Texture2D:
    var entry: Dictionary = data.textures.get(native,{})
    if entry.has("texture"): return entry.texture
    if data.has("enemyAttacks"): return ActionLibrary.texture(native)
    return null

static func _channel(keys: Array, frame: float, channel: int, fallback: float) -> float:
    if keys.is_empty(): return fallback
    if frame <= float(keys[0].time): return float(keys[0].data[channel])
    for i in range(1,keys.size()):
        var right: Dictionary = keys[i]
        if frame <= float(right.time):
            var left: Dictionary = keys[i-1]
            # AVFX key type 2 holds its value until the next key.
            if int(left.get("type",1)) == 2: return float(left.data[channel])
            var weight = (frame-float(left.time))/maxf(1.0,float(right.time)-float(left.time))
            return lerpf(float(left.data[channel]),float(right.data[channel]),weight)
    return float(keys.back().data[channel])

