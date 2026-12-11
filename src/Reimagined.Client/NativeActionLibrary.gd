extends RefCounted

# Shared Action -> ActionTimeline/TMB -> AVFX/SCD library built by tools/engine_route/prepare_action_library.py.
# The manifest is parsed and its textures are decoded on worker threads; the game thread only adopts finished
# results. Every skipped or late dependency is counted so a missing effect is never silent.

const FOLDER = "state/conversion-cache/vfx/actions"
# Source PAP take -> clip name in the packed player scenes (prepare_player_motions.py selected these takes).
const CLIP_NAMES = {"cbbm_mgc_thm_1":"cast_start","cbbm_mgc_thm_2lp":"cast_loop","cbbm_mgc_thm_3":"cast_release",
    "cbbm_mgc_thm_3b":"cast_release_blizzard","cbbm_mgc_thm_3c":"cast_release_thunder"}

static var data: Dictionary = {}
static var base := ""
static var state := "unloaded"      # unloaded / loading / ready / missing / invalid
static var load_task := -1
static var lock := Mutex.new()
static var parsed: Dictionary = {}
static var finished_images: Dictionary = {}   # native texture path -> Image (worker output)
static var texture_tasks: Dictionary = {}     # native texture path -> worker task id
static var requested_actions: Dictionary = {}
static var counters := {"backgroundTextures":0,"synchronousTextures":0,"textureFailures":0,"meshes":0,
    "parseMsec":0,"prefetchRequests":0}
static var issues: Array = []

static func configure(project_root: String) -> void:
    if state != "unloaded": return
    base = project_root.path_join(FOLDER)
    if not FileAccess.file_exists(base.path_join("presentation.json")):
        state = "missing"
        return
    state = "loading"
    load_task = WorkerThreadPool.add_task(_parse.bind(base.path_join("presentation.json")),false,"action library")

static func _parse(path: String) -> void:
    var began := Time.get_ticks_msec()
    var value = JSON.parse_string(FileAccess.get_file_as_string(path))
    lock.lock()
    parsed = value if value is Dictionary else {"invalid":true}
    counters.parseMsec = Time.get_ticks_msec()-began
    lock.unlock()

# Adopt the worker results. Cheap; called once per frame by SpellEffects.
static func poll() -> void:
    if state == "loading" and WorkerThreadPool.is_task_completed(load_task):
        WorkerThreadPool.wait_for_task_completion(load_task)
        lock.lock()
        var value := parsed
        parsed = {}
        lock.unlock()
        var complete := true
        for section in ["actions","timelines","effects","textures","sources"]:
            if not value.get(section) is Dictionary: complete = false
        if not complete:
            state = "invalid"
            return
        data = value
        state = "ready"
        for id in requested_actions.keys(): prefetch([id])
    if texture_tasks.is_empty(): return
    for native in texture_tasks.keys():
        if not WorkerThreadPool.is_task_completed(texture_tasks[native]): continue
        WorkerThreadPool.wait_for_task_completion(texture_tasks[native])
        texture_tasks.erase(native)
        lock.lock()
        var image: Image = finished_images.get(native)
        finished_images.erase(native)
        lock.unlock()
        _adopt(native,image,"backgroundTextures")

static func ready() -> bool:
    return state == "ready"

static func action(id: int) -> Dictionary:
    return data.get("actions",{}).get(str(id),{}) if state == "ready" else {}

static func has_action(id: int) -> bool:
    return not action(id).is_empty()

# Encounter attacks are named by the encounter configuration; the builder records the Action row it resolved.
static func enemy_action(attack_id: String, presentation_id: String = "") -> int:
    if state != "ready": return 0
    var attacks: Dictionary = data.get("enemyAttacks",{})
    var row = attacks.get(attack_id,{}).get("sourceActionId")
    if row == null and not presentation_id.is_empty(): row = attacks.get(presentation_id,{}).get("sourceActionId")
    return int(row) if row != null else 0

static func clip_for(source_take: String, player: AnimationPlayer) -> String:
    if player == null: return ""
    var local := str(CLIP_NAMES.get(source_take,source_take))
    return local if player.has_animation(local) else ""

# Release takes exported by tools/engine_route/prepare_release_motions.py: one AnimationLibrary per body code, clip
# names "r<Action row>_<take>". Returns the namespaced clip name, or "" when the row/take has none or the body has no library.
static var release_index: Dictionary = {}
static var release_index_loaded := false
static func release_clip(source_id: int, take: String, player: AnimationPlayer, node: Node3D) -> String:
    if player == null or base.is_empty(): return ""
    var folder := base.get_base_dir().path_join("release-motions")
    if not release_index_loaded:
        release_index_loaded = true
        var path := folder.path_join("index.json")
        if FileAccess.file_exists(path):
            var parsed = JSON.parse_string(FileAccess.get_file_as_string(path))
            if parsed is Dictionary: release_index = parsed.get("rows",{})
    var clip: String = str(release_index.get(str(source_id),{}).get("takes",{}).get(take,{}).get("clip",""))
    if clip.is_empty(): return ""
    if not player.has_animation_library("release"):
        var code := str(node.get_meta("native_asset_manifest",{}).get("race_model","c0101"))
        var file := folder.path_join(code).path_join("release.res")
        if not FileAccess.file_exists(file): return ""
        var library := load(file) as AnimationLibrary
        if library == null: return ""
        player.add_animation_library("release",library)
    return "release/"+clip if player.has_animation("release/"+clip) else ""

static func _effect_paths(id: int) -> Array:
    var paths := {}
    for calls in action(id).get("visualCalls",{}).values():
        for call in calls: paths[str(call.path)] = true
    return paths.keys()

static func _texture_paths(id: int) -> Array:
    var found := {}
    for path in _effect_paths(id):
        for particle in data.effects.get(path,{}).get("particles",[]):
            if particle.texture != null: found[str(particle.texture)] = true
            for channel in particle.get("channels",[]): found[str(channel.map)] = true
    return found.keys()

# Decode every texture the given Action rows can show, off the game thread.
static func prefetch(ids: Array) -> void:
    for id in ids:
        requested_actions[int(id)] = true
        counters.prefetchRequests += 1
        if state != "ready": continue
        for native in _texture_paths(int(id)):
            var entry: Dictionary = data.textures.get(native,{})
            if entry.is_empty() or entry.has("texture") or entry.has("failed") or texture_tasks.has(native): continue
            texture_tasks[native] = WorkerThreadPool.add_task(_decode.bind(native,base.path_join("textures").path_join(str(entry.file)),
                str(entry.format),str(entry.get("outputSha256",""))),false,"action texture")
        for path in _effect_paths(int(id)): meshes(data.effects.get(path,{}))

static func pending_textures() -> int:
    return texture_tasks.size()

static func _image(file: String, format: String, digest: String) -> Image:
    if not FileAccess.file_exists(file) or (digest.length() == 64 and FileAccess.get_sha256(file) != digest): return null
    var image := Image.load_from_file(file)
    if image == null or image.is_empty(): return null
    if format == "A8":
        # The source stores opacity only. Supply white RGB for modulation.
        image.convert(Image.FORMAT_RGBA8)
        var pixels := image.get_data()
        for offset in range(0,pixels.size(),4):
            pixels[offset] = 255
            pixels[offset+1] = 255
            pixels[offset+2] = 255
        image = Image.create_from_data(image.get_width(),image.get_height(),false,Image.FORMAT_RGBA8,pixels)
    image.generate_mipmaps()
    return image

static func _decode(native: String, file: String, format: String, digest: String) -> void:
    var image := _image(file,format,digest)
    lock.lock()
    finished_images[native] = image
    lock.unlock()

static func _adopt(native: String, image: Image, counter: String) -> void:
    var entry: Dictionary = data.textures[native]
    if image == null:
        entry.failed = true
        counters.textureFailures += 1
        issues.append({"status":"texture_unavailable","nativePath":native,"file":entry.get("file","")})
        return
    entry.texture = ImageTexture.create_from_image(image)
    counters[counter] += 1

# Texture for a native path, or null when the local artifact is missing or fails its recorded hash.
static func texture(native: String) -> Texture2D:
    var entry: Dictionary = data.get("textures",{}).get(native,{})
    if entry.is_empty() or entry.has("failed"): return null
    if entry.has("texture"): return entry.texture
    if texture_tasks.has(native):
        # Already decoding: wait for that one task instead of decoding twice.
        WorkerThreadPool.wait_for_task_completion(texture_tasks[native])
        texture_tasks.erase(native)
        lock.lock()
        var image: Image = finished_images.get(native)
        finished_images.erase(native)
        lock.unlock()
        _adopt(native,image,"synchronousTextures")
    else:
        _adopt(native,_image(base.path_join("textures").path_join(str(entry.file)),str(entry.format),str(entry.get("outputSha256",""))),"synchronousTextures")
    return entry.get("texture")

static func meshes(effect: Dictionary) -> Array:
    if effect.is_empty(): return []
    if not effect.has("meshes"):
        var converted := []
        for model in effect.get("models",[]):
            converted.append(_native_mesh(model))
            counters.meshes += 1
        effect.meshes = converted
    return effect.meshes

# Same conversion as NativeSkillVisual._native_mesh (kept here so the library has no script dependency).
static func _native_mesh(model: Dictionary) -> ArrayMesh:
    if model.indices.is_empty(): return null
    var points := PackedVector3Array()
    var uv := PackedVector2Array()
    var colors := PackedColorArray()
    for v in model.positions: points.append(Vector3(v[0],v[1],v[2]))
    for t in model.uv: uv.append(Vector2(t[0]+0.5,t[1]+0.5))
    for c in model.colors: colors.append(Color8(int(c[0]),int(c[1]),int(c[2]),int(c[3])))
    var arrays := []
    arrays.resize(Mesh.ARRAY_MAX)
    arrays[Mesh.ARRAY_VERTEX] = points
    arrays[Mesh.ARRAY_TEX_UV] = uv
    arrays[Mesh.ARRAY_COLOR] = colors
    arrays[Mesh.ARRAY_INDEX] = PackedInt32Array(model.indices)
    var mesh := ArrayMesh.new()
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
    return mesh

static func diagnostics() -> Dictionary:
    return {"state":state,"folder":base,"actions":data.get("actions",{}).size(),"effects":data.get("effects",{}).size(),
        "textures":data.get("textures",{}).size(),"pendingTextures":texture_tasks.size(),"counters":counters.duplicate(),
        "issues":issues.duplicate(true),"unresolvedActions":data.get("unresolvedActions",{}),
        "failedDependencies":data.get("failedDependencies",{})}
