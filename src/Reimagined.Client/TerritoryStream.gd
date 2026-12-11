extends Node3D

# Streams a territory scene built by tools/territory/build_scene.py.
#
# Cells are read, meshes built and textures decoded on WorkerThreadPool tasks; the main
# thread only attaches finished MultiMeshInstance3D nodes under a per-frame time budget.
# Materials: NativeBgMaterial.classify()/build()/fallback(), the same rules as NativeBgMaterial.apply()
# (bg.shpk / bgprop.shpk material-key variants drawn by the adapter, labelled fallback otherwise; see
# docs/territory-pipeline.md, "BG material variants"). Differences from apply(): shared variant shaders,
# textures cached by shared-store path (one GPU texture per native texture), and optional VRAM
# compression cached under shared/textures-godot. Height-blend normal maps, whose alpha is read, are
# loaded separately from the PNG and kept uncompressed RGBA8 (the RGTC cache drops alpha).
# Coordinates: children are in native world coordinates; this node sits at -origin.

const BgMaterial = preload("NativeBgMaterial.gd")
const MAX_SURFACES := 250   # an ArrayMesh holds at most 256 surfaces (MAX_MESH_SURFACES); larger glTF meshes are split into parts of this size

signal cell_attached(key: String, groups: int, msec: float)

var manifest: Dictionary = {}
var scene_dir := ""
var shared_dir := ""
var load_radius := 256.0
var unload_radius := 320.0
var max_tasks := 3
var frame_budget_usec := 2000
var compress_textures := true
var cast_shadows := true
# Fallback surfaces of bg.shpk materials without the opacity key a9a3ee25 are drawn OPAQUE,
# as the current town (prepare_town_district.pack_models) does: native default bg.shpk ignores
# diffuse alpha. false = keep the glTF MASK 0.2 exactly as NativeScene + NativeBgMaterial.
var bg_fallback_opaque := true
# Opt-in: drop surfaces whose material is a LOD placeholder (`lod_dummy*.mtrl`: bg.shpk with the 4x4
# white bgcommon dummy textures; see docs/territory-pipeline.md, "Probable white polygons"). A model left
# with no surface is not drawn. Off by default so the standalone stream check is unchanged.
var hide_lod_dummy := false
var condition_visible: Dictionary = {}
var lod_dummy_models: Dictionary = {}   # model index -> path, models with a lod_dummy surface (diagnostic)

var _mutex := Mutex.new()
# Process-wide: model builds of every TerritoryStream instance are serialised together (precaution; see
# _model_mesh). This lock alone did NOT fix the second-stream crash of 2026-12-04 (still 2 of 2); the shared
# texture cache below did.
static var _build_mutex := Mutex.new()
# Absolute png path -> Texture2D, shared by every TerritoryStream in the process (130 and 131 share the
# twn/common textures). Loading the same compressed .res a second time through ResourceLoader on a worker
# thread (a second stream instance) crashed Godot 4.7.2 with signal 11 in every rendered run (2026-12-04,
# traced to ResourceLoader.load in _texture_image); a texture is therefore decoded at most once per process.
# Textures are never released (see docs/territory-pipeline.md, "Client integration").
static var _textures: Dictionary = {}
static var _texture_mutex := Mutex.new()
var _materials: Dictionary = {}     # material key -> Material
var _meshes: Dictionary = {}        # model index -> Mesh
var _extra_meshes: Dictionary = {}  # model index -> Array[Mesh]: further parts of a model split at MAX_SURFACES
var _model_refs: Dictionary = {}    # model index -> loaded cell count
var _cells: Dictionary = {}         # key -> Node3D (attached)
var _tasks: Dictionary = {}         # key -> WorkerThreadPool task id
var _pending: Dictionary = {}       # key -> true from request until attached or dropped
var _ready_queue: Array = []        # finished task results (guarded by _mutex)
var _attach_queue: Array = []       # [key, node, groups[], index]
var _focus := Vector3.ZERO
var _origin := Vector3.ZERO
var _base_requested := false
var issues: Array[String] = []
var stats := {"cellsAttached":0, "cellsUnloaded":0, "groupsAttached":0, "modelsLoaded":0, "texturesLoaded":0,
    "textureCacheHits":0, "texturesCompressedOnLoad":0, "opaqueFallbacks":0, "bgAdapterSurfaces":0, "fallbackSurfaces":0,
    "taskMsec":0.0, "attachMsecThisFrame":0.0, "attachedThisFrame":[], "lodDummySurfacesHidden":0, "lodDummyModelsHidden":0,
    "heightTexturesLoaded":0, "heightTextureBytes":0,
    "gltfPrimitives":0, "surfacesBuilt":0, "modelsSplit":0, "splitParts":0}

func open(manifest_path: String, origin: Vector3 = Vector3.ZERO) -> bool:
    var parsed = JSON.parse_string(FileAccess.get_file_as_string(manifest_path))
    if not parsed is Dictionary:
        issues.append("Missing territory scene manifest: " + manifest_path)
        return false
    manifest = parsed
    scene_dir = manifest_path.get_base_dir()
    shared_dir = scene_dir.path_join(str(manifest.get("sharedRoot", "../../../shared"))).simplify_path()
    _origin = origin
    position = -origin
    BgMaterial.warm_shaders()   # variant shaders are created here, on the main thread, not in worker builds
    var cell := float(manifest.get("cellSize", 64.0))
    # Optional manifest overrides (e.g. fields whose terrain plates move from the base pack into cells).
    load_radius = float(manifest.get("loadRadius", cell * 4.0))
    unload_radius = float(manifest.get("unloadRadius", load_radius + cell))
    var conditions: Array = manifest.get("conditions", [])
    for i in conditions.size():
        condition_visible[i] = bool(conditions[i].get("visibleByDefault", true))
    condition_visible[-1] = true
    return true

# Set when the stream leaves the tree: queued and running cell tasks return before their next model build, so
# leaving a territory mid-load waits for at most one build instead of every queued one (a 4.5-9.0 s frame when the
# town check left the 140/141 fields right after the hand-over, town-client-r6).
var retired := false

func _exit_tree() -> void:
    retired = true
    for id in _tasks.values():
        WorkerThreadPool.wait_for_task_completion(id)
    _tasks.clear()

func set_focus(native_position: Vector3) -> void:
    _focus = native_position

func set_condition_visible(index: int, value: bool) -> void:
    condition_visible[index] = value
    for node in _cells.values():
        for child in node.get_children():
            if int(child.get_meta("condition", -1)) == index:
                child.visible = value

func is_idle() -> bool:
    _mutex.lock()
    var pending := _ready_queue.size()
    _mutex.unlock()
    return _tasks.is_empty() and _pending.is_empty() and pending == 0 and _attach_queue.is_empty() and _wanted().is_empty()

func loaded_cells() -> Array:
    return _cells.keys()

func _cell_distance(info: Dictionary) -> float:
    var box: Array = info.get("aabb", [[0,0,0],[0,0,0]])
    var dx := maxf(0.0, maxf(float(box[0][0]) - _focus.x, _focus.x - float(box[1][0])))
    var dz := maxf(0.0, maxf(float(box[0][2]) - _focus.z, _focus.z - float(box[1][2])))
    return sqrt(dx * dx + dz * dz)

func _wanted() -> Array:
    var result := []
    var cells: Dictionary = manifest.get("cells", {})
    for key in cells:
        if _cells.has(key) or _tasks.has(key) or _pending.has(key):
            continue
        var d := _cell_distance(cells[key])
        if d <= load_radius:
            result.append([d, key])
    result.sort()
    return result

func _process(_delta: float) -> void:
    if manifest.is_empty():
        return
    if not _cells.has("base") and not _tasks.has("base") and not _base_requested:
        _base_requested = true
        _request("base")
    stats.attachedThisFrame = []
    # Finished worker tasks.
    for key in _tasks.keys():
        if WorkerThreadPool.is_task_completed(_tasks[key]):
            WorkerThreadPool.wait_for_task_completion(_tasks[key])
            _tasks.erase(key)
    _mutex.lock()
    var finished := _ready_queue.duplicate()
    _ready_queue.clear()
    _mutex.unlock()
    for result in finished:
        _attach_queue.append(result)
    # New requests, nearest first.
    for item in _wanted():
        if _tasks.size() >= max_tasks:
            break
        _request(item[1])
    # Unload distant cells.
    var cells: Dictionary = manifest.get("cells", {})
    for key in _cells.keys():
        if key != "base" and _cell_distance(cells[key]) > unload_radius:
            _unload(key)
    _attach_some()

func _request(key: String) -> void:
    var info: Dictionary = manifest.base if key == "base" else manifest.cells[key]
    _pending[key] = true
    _tasks[key] = WorkerThreadPool.add_task(_task_cell.bind(key, scene_dir.path_join(info.json)), false, "TerritoryStream " + key)

# ---------------------------------------------------------------- worker side

func _task_cell(key: String, json_path: String) -> void:
    if retired: return
    var started := Time.get_ticks_usec()
    var cell = JSON.parse_string(FileAccess.get_file_as_string(json_path))
    if not cell is Dictionary:
        _push({"key": key, "error": "cell json " + json_path})
        return
    var floats := FileAccess.get_file_as_bytes(scene_dir.path_join(cell.bin)).to_float32_array()
    var groups := []
    for group in cell.groups:
        if retired: return
        var mid := int(group.model)
        var mesh := _model_mesh(mid)
        if mesh == null:
            continue
        # A model whose glTF mesh holds more primitives than an ArrayMesh can (256) is built as several meshes (_split_oversize_meshes);
        # each part is drawn by its own MultiMesh with the same instance transforms.
        _mutex.lock()
        var parts: Array = [mesh] + (_extra_meshes.get(mid, []) as Array)
        _mutex.unlock()
        for part in parts:
            var mm := MultiMesh.new()
            mm.transform_format = MultiMesh.TRANSFORM_3D
            mm.mesh = part
            mm.instance_count = int(group.count)
            var offset := int(group.offset) * 12
            mm.buffer = floats.slice(offset, offset + int(group.count) * 12)
            var box: Array = group.aabb
            var lo := Vector3(box[0][0], box[0][1], box[0][2])
            var hi := Vector3(box[1][0], box[1][1], box[1][2])
            # Group AABB is in world space; the MultiMesh AABB must contain every instance.
            mm.custom_aabb = AABB(lo, hi - lo)
            groups.append({"multimesh": mm, "model": mid, "condition": int(group.condition),
                "visibilityEnd": float(group.visibilityEnd), "count": int(group.count)})
    _push({"key": key, "groups": groups, "msec": (Time.get_ticks_usec() - started) / 1000.0})

func _push(result: Dictionary) -> void:
    _mutex.lock()
    _ready_queue.append(result)
    _mutex.unlock()

func _model_mesh(mid: int) -> Mesh:
    _mutex.lock()
    var cached = _meshes.get(mid)
    _mutex.unlock()
    if cached != null:
        return cached
    var info: Dictionary = manifest.models[mid]
    if info.get("status") != "converted":
        return null
    # Whole model builds (glTF import, materials, texture binding) are serialised.
    # With concurrent builds Godot 4.7.2 (compatibility renderer) crashed with signal 11
    # in 3 of 3 runs; locking only the GLTFDocument part still crashed; locking the whole
    # build ran clean in every later run. Exact cause not isolated. Cell IO and MultiMesh
    # buffer setup stay parallel.
    _build_mutex.lock()
    if retired:
        _build_mutex.unlock()
        return null
    var built := _build_model(mid, info)
    _build_mutex.unlock()
    return built

func _build_model(mid: int, info: Dictionary) -> Mesh:
    _mutex.lock()
    var again = _meshes.get(mid)
    _mutex.unlock()
    if again != null:
        return again
    var gltf_path := shared_dir.path_join(info.gltf)
    var doc = JSON.parse_string(FileAccess.get_file_as_string(gltf_path))
    if not doc is Dictionary:
        _issue("glTF unreadable: " + gltf_path)
        return null
    # Strip image references so GLTFDocument does not decode a private copy of every
    # texture; the same files are bound from the shared cache below.
    var images: Array = doc.get("images", [])
    var textures: Array = doc.get("textures", [])
    var albedo_uri := {}
    for material in doc.get("materials", []):
        var pbr: Dictionary = material.get("pbrMetallicRoughness", {})
        if pbr.has("baseColorTexture"):
            var source := int(textures[int(pbr.baseColorTexture.index)].source)
            albedo_uri[material.name] = images[source].uri
            pbr.erase("baseColorTexture")
        pbr.erase("metallicRoughnessTexture")
        for slot in ["normalTexture", "occlusionTexture", "emissiveTexture"]:
            material.erase(slot)
    doc.erase("images")
    doc.erase("textures")
    doc.erase("samplers")
    var split := _split_oversize_meshes(doc)
    var gltf := GLTFDocument.new()
    var state := GLTFState.new()
    if gltf.append_from_buffer(JSON.stringify(doc).to_utf8_buffer(), gltf_path, state) != OK:
        _issue("glTF parse failed: " + gltf_path)
        return null
    var scene := gltf.generate_scene(state)
    var mesh: Mesh = null
    var extras: Array = []
    for node in scene.find_children("*", "MeshInstance3D", true, false):
        if mesh == null: mesh = node.mesh
        elif str(node.name).begins_with(SPLIT_NODE) and node.mesh != null: extras.append(node.mesh)
    if mesh == null and scene is MeshInstance3D:
        mesh = scene.mesh
    scene.free()
    if mesh == null:
        _issue("No mesh: " + gltf_path)
        return null
    var built := 0
    for part in [mesh] + extras:
        built += part.get_surface_count() if part is ArrayMesh else 0
    _mutex.lock()
    stats.gltfPrimitives += int(split.primitives)
    stats.surfacesBuilt += built
    if not extras.is_empty():
        stats.modelsSplit += 1
        stats.splitParts += extras.size() + 1
    _mutex.unlock()
    if built != int(split.primitives): _issue("surface count differs for %s: %d primitives in the glTF, %d surfaces built" % [gltf_path, int(split.primitives), built])
    var finished: Array = []
    for part in [mesh] + extras:
        var done := _finish_mesh(part, mid, gltf_path, albedo_uri)
        if done != null: finished.append(done)
    if finished.is_empty(): return null
    _mutex.lock()
    _meshes[mid] = finished[0]
    if finished.size() > 1: _extra_meshes[mid] = finished.slice(1)
    stats.modelsLoaded += 1
    _mutex.unlock()
    return finished[0]

const SPLIT_NODE := "__split"

# glTF meshes with more primitives than MAX_SURFACES: the extra primitives move into further meshes, each on a new sibling node named
# `__split<mesh index>`; returns {primitives: total primitive count of the document (before and after the split are equal)}.
func _split_oversize_meshes(doc: Dictionary) -> Dictionary:
    var meshes: Array = doc.get("meshes", [])
    var nodes: Array = doc.get("nodes", [])
    var total := 0
    var original := meshes.size()
    for mi in original:
        var prims: Array = meshes[mi].primitives
        total += prims.size()
        if prims.size() <= MAX_SURFACES: continue
        var parts: Array = []
        for start in range(MAX_SURFACES, prims.size(), MAX_SURFACES):
            var extra: Dictionary = (meshes[mi] as Dictionary).duplicate(true)
            extra["primitives"] = prims.slice(start, mini(start + MAX_SURFACES, prims.size()))
            extra["name"] = "%s%s%d" % [str(meshes[mi].get("name", "mesh")), SPLIT_NODE, parts.size() + 1]
            meshes.append(extra)
            parts.append(meshes.size() - 1)
        meshes[mi]["primitives"] = prims.slice(0, MAX_SURFACES)
        var count := nodes.size()
        for ni in count:
            if int(nodes[ni].get("mesh", -1)) != mi: continue
            for part in parts:
                nodes.append({"name": SPLIT_NODE + str(part), "mesh": part})
                var placed := false
                for other in count:
                    if (nodes[other].get("children", []) as Array).has(ni):
                        nodes[other]["children"].append(nodes.size() - 1)
                        placed = true
                        break
                if not placed:
                    var scenes: Array = doc.get("scenes", [])
                    if not scenes.is_empty(): scenes[int(doc.get("scene", 0))]["nodes"].append(nodes.size() - 1)
    return {"primitives": total}

func _finish_mesh(mesh: Mesh, mid: int, gltf_path: String, albedo_uri: Dictionary) -> Mesh:
    if mesh is ArrayMesh:
        # Diagnostic (both modes): models carrying a lod_dummy surface, for the before/after comparison.
        for surface in mesh.get_surface_count():
            var dummy_material: Material = mesh.surface_get_material(surface)
            if dummy_material != null and dummy_material.resource_name.get_file().begins_with("lod_dummy"):
                _mutex.lock()
                lod_dummy_models[mid] = str(info_path_for(mid, gltf_path))
                _mutex.unlock()
                break
    if hide_lod_dummy and mesh is ArrayMesh:
        for surface in range(mesh.get_surface_count() - 1, -1, -1):
            var source_material: Material = mesh.surface_get_material(surface)
            if source_material != null and source_material.resource_name.get_file().begins_with("lod_dummy"):
                mesh.surface_remove(surface)
                _count("lodDummySurfacesHidden")
        if mesh.get_surface_count() == 0:
            _mutex.lock()
            stats.lodDummyModelsHidden += 1
            _mutex.unlock()
            return null
    var folder := gltf_path.get_base_dir()
    # Parsed per model build and dropped afterwards (kept for all loaded models it cost ~50 MB per territory).
    var sources := _sources(folder)
    var bg := _bg_materials(folder, sources)
    for surface in mesh.get_surface_count():
        var old: Material = mesh.surface_get_material(surface)
        if old == null:
            continue
        var name := old.resource_name
        if bg.has(name):
            mesh.surface_set_material(surface, bg[name])
            _count("bgAdapterSurfaces")
        elif old is StandardMaterial3D:
            mesh.surface_set_material(surface, _fallback(old, folder, albedo_uri.get(name, ""), sources))
            _count("fallbackSurfaces")
    return mesh

func info_path_for(mid: int, gltf_path: String) -> String:
    var info: Dictionary = manifest.models[mid]
    return str(info.get("path", info.get("gltf", gltf_path)))

func _sources(folder: String) -> Dictionary:
    var result := {}
    var sidecar := folder.path_join("bg-materials.json")
    if FileAccess.file_exists(sidecar):
        var data = JSON.parse_string(FileAccess.get_file_as_string(sidecar))
        if data is Dictionary:
            for source in data.get("materials", []):
                result[source.name] = source
    return result

func _bg_materials(folder: String, sources: Dictionary) -> Dictionary:
    # NativeBgMaterial.classify()/build(): the same rules as NativeBgMaterial.apply().
    var result := {}
    var loader := func(entry: Dictionary, kind: String) -> Texture2D:
        var path := folder.path_join(str(entry.file)).simplify_path()
        return _height_texture(path) if kind == "normal_height" else _texture(path, kind == "normal")
    for source in sources.values():
        var info := BgMaterial.classify(source)
        if not info.draw:
            continue
        var key: String = "bg:" + str(source.name)
        _mutex.lock()
        var cached = _materials.get(key)
        _mutex.unlock()
        if cached == null:
            cached = BgMaterial.build(source, loader, info)
            if cached == null:
                continue
            _mutex.lock()
            if _materials.has(key):
                cached = _materials[key]
            else:
                _materials[key] = cached
            _mutex.unlock()
        result[source.name] = cached
    return result

func _fallback(old: StandardMaterial3D, folder: String, uri: String, sources: Dictionary) -> Material:
    # NativeBgMaterial.fallback(): labelled; bg/bgprop surfaces without the alpha-test key are drawn opaque, as
    # the native shader ignores diffuse alpha there (bg_fallback_opaque = false keeps the glTF alpha mode).
    var path := folder.path_join(uri).simplify_path() if uri != "" else ""
    var key := "fb:" + folder + "|" + old.resource_name + "|" + path
    _mutex.lock()
    var cached = _materials.get(key)
    _mutex.unlock()
    if cached != null:
        return cached
    var material: StandardMaterial3D = BgMaterial.fallback(sources.get(old.resource_name, {}), old,
        _texture(path, false) if path != "" else null)
    if not bg_fallback_opaque and not str(material.get_meta("bg_variant", "")).begins_with("fallback:hidden"):
        material.transparency = old.transparency
    elif material.transparency == BaseMaterial3D.TRANSPARENCY_DISABLED and old.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
        _count("opaqueFallbacks")
    _mutex.lock()
    if _materials.has(key):
        material = _materials[key]
    else:
        _materials[key] = material
    _mutex.unlock()
    return material

func _height_texture(path: String) -> Texture2D:
    # Normal map whose alpha (height) the height blend reads: decoded from the PNG, uncompressed RGBA8 with mipmaps.
    # Not the RGTC .res (no alpha) and not compressed here: Image.compress(S3TC) of these maps on a worker build
    # crashed Godot 4.7.2 with signal 11 once (2026-12-05). Process-wide like _textures, under the same lock.
    var key := path + "|rgba"
    _texture_mutex.lock()
    var texture = _textures.get(key)
    var hit: bool = texture != null
    var bytes := 0
    if texture == null:
        # Bake-time BC3 copy (tools/territory/bake_height_normals.py) keeps alpha at a quarter of the size.
        var baked := compressed_path(path).trim_suffix(".res") + ".rgba.res"
        var image: Image = null
        if FileAccess.file_exists(baked):
            var loaded = ResourceLoader.load(baked, "Image", ResourceLoader.CACHE_MODE_IGNORE)
            if loaded is Image:
                image = loaded
        if image == null:
            image = Image.load_from_file(path)
            if image != null and not image.is_empty():
                image.convert(Image.FORMAT_RGBA8)
                image.generate_mipmaps()
        if image != null and not image.is_empty():
            bytes = image.get_data().size()
            texture = ImageTexture.create_from_image(image)
            _textures[key] = texture
    _texture_mutex.unlock()
    if texture == null:
        _issue("Height normal map unreadable: " + path)
        return null
    if hit:
        _count("textureCacheHits")
    else:
        _mutex.lock()
        stats.heightTexturesLoaded += 1
        stats.heightTextureBytes += bytes
        _mutex.unlock()
    return texture

func _texture(path: String, normal: bool) -> Texture2D:
    # Decoding happens under the process-wide texture lock (it already runs under the build lock).
    _texture_mutex.lock()
    var texture = _textures.get(path)
    var hit: bool = texture != null
    if texture == null:
        var image := _texture_image(path, normal)
        if image != null:
            texture = ImageTexture.create_from_image(image)
            _textures[path] = texture
    _texture_mutex.unlock()
    if texture == null:
        _issue("Texture unreadable: " + path)
        return null
    _count("textureCacheHits" if hit else "texturesLoaded")
    return texture

func compressed_path(png_path: String) -> String:
    var rel := png_path.trim_prefix(shared_dir.path_join("textures") + "/")
    return shared_dir.path_join("textures-godot").path_join(rel.get_basename() + ".res")

func _texture_image(path: String, normal: bool) -> Image:
    if compress_textures:
        var cached_path := compressed_path(path)
        if FileAccess.file_exists(cached_path):
            var img = ResourceLoader.load(cached_path, "Image", ResourceLoader.CACHE_MODE_IGNORE)
            if img is Image:
                return img
    var image := Image.load_from_file(path)
    if image == null or image.is_empty():
        return null
    image.generate_mipmaps()
    if compress_textures:
        var source := Image.COMPRESS_SOURCE_NORMAL if normal else Image.COMPRESS_SOURCE_GENERIC
        if image.compress(Image.COMPRESS_S3TC, source) == OK:
            var cached_path := compressed_path(path)
            DirAccess.make_dir_recursive_absolute(cached_path.get_base_dir())
            ResourceSaver.save(image, cached_path, ResourceSaver.FLAG_COMPRESS)
            _count("texturesCompressedOnLoad")
    return image

func _count(key: String) -> void:
    _mutex.lock()
    stats[key] += 1
    _mutex.unlock()

func _issue(text: String) -> void:
    _mutex.lock()
    issues.append(text)
    _mutex.unlock()

# ---------------------------------------------------------------- main thread side

func _attach_some() -> void:
    var started := Time.get_ticks_usec()
    while not _attach_queue.is_empty() and Time.get_ticks_usec() - started < frame_budget_usec:
        var result: Dictionary = _attach_queue[0]
        if result.has("error"):
            issues.append(result.error)
            _pending.erase(result.key)
            _attach_queue.pop_front()
            continue
        var key: String = result.key
        if key != "base" and _cell_distance(manifest.cells[key]) > unload_radius:
            _attach_queue.pop_front()   # moved away before it finished
            _pending.erase(key)
            if result.has("node"):
                _release(result.node)
            continue
        var node: Node3D = result.get("node")
        if node == null:
            node = Node3D.new()
            node.name = "Cell_" + key.replace(",", "_").replace("-", "m")
            result["node"] = node
            result["next"] = 0
            add_child(node)
        var groups: Array = result.groups
        while int(result.next) < groups.size() and Time.get_ticks_usec() - started < frame_budget_usec:
            var group: Dictionary = groups[int(result.next)]
            var mmi := MultiMeshInstance3D.new()
            mmi.multimesh = group.multimesh
            mmi.set_meta("condition", group.condition)
            mmi.set_meta("model", group.model)
            mmi.visible = bool(condition_visible.get(group.condition, true))
            if float(group.visibilityEnd) > 0.0:
                mmi.visibility_range_end = group.visibilityEnd
                mmi.visibility_range_end_margin = float(group.visibilityEnd) * 0.1
            mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if cast_shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
            node.add_child(mmi)
            _model_refs[group.model] = int(_model_refs.get(group.model, 0)) + 1
            result.next = int(result.next) + 1
            stats.groupsAttached += 1
        if int(result.next) >= groups.size():
            _attach_queue.pop_front()
            _pending.erase(key)
            _cells[key] = node
            stats.cellsAttached += 1
            stats.taskMsec += float(result.get("msec", 0.0))
            stats.attachedThisFrame.append(key)
            cell_attached.emit(key, groups.size(), float(result.get("msec", 0.0)))
    stats.attachMsecThisFrame = (Time.get_ticks_usec() - started) / 1000.0

func _unload(key: String) -> void:
    var node: Node3D = _cells[key]
    _cells.erase(key)
    _release(node)
    stats.cellsUnloaded += 1

func _release(node: Node3D) -> void:
    for child in node.get_children():
        var mid := int(child.get_meta("model", -1))
        _model_refs[mid] = int(_model_refs.get(mid, 1)) - 1
        if _model_refs[mid] <= 0:
            _model_refs.erase(mid)
            _mutex.lock()
            _meshes.erase(mid)   # geometry freed once no loaded cell uses it
            _extra_meshes.erase(mid)
            _mutex.unlock()
    node.queue_free()

func preload_all_textures() -> int:
    # Bake helper: decode/compress every texture referenced by the manifest (worker pool).
    var paths := {}
    for model in manifest.get("models", []):
        for rel in model.get("textures", []):
            paths[shared_dir.path_join(rel)] = str(rel).ends_with("_n.png")
    var list := paths.keys()
    var group := WorkerThreadPool.add_group_task(func(i: int): _texture(list[i], paths[list[i]]), list.size(), -1, false, "TerritoryStream bake")
    WorkerThreadPool.wait_for_group_task_completion(group)
    return list.size()
