extends Node3D

# Standing original NPCs of a territory (docs/territory-npcs.md "Appearance conversion"): every placement of
# data/territories/npcs/<bg>.appearance.json with a non-null appearance is drawn at its original position (native world
# metres), yaw and scale, playing "idle", with its TC name (and title) as a name plate.
#
# Streaming: placements within LOAD_RADIUS of the player are requested on loader threads (at most MAX_PENDING at a time,
# nearest first); a finished scene is instantiated at most once per frame and only while the frame's attach budget lasts;
# placements beyond FREE_RADIUS are freed and their scene released once no placement uses it. Appearances are loaded
# lazily by path and a missing or failing scene is tolerated (logged once, the placement is not drawn): another agent
# rebuilds some appearances under the same paths.
#
# Pop conditions (layer sets, festival, weather, time) are NOT interpreted: the server does not tell the client their state
# yet, so tier 1, 2 and 3 placements are always drawn (docs/client-v31.md). The node is positioned by set_origin(): a child
# at native coordinates N appears where the client's world frame draws N (town: N - town.origin, field: N - map_center).

const LOAD_RADIUS := 55.0
const FREE_RADIUS := 80.0
const MAX_PENDING := 3
const ATTACH_BUDGET_MS := 4.0
const PLATE_HEIGHT := 2.25

var project_root := ""
var bg := ""
var asset_root := ""
var placements: Array = []
var by_instance: Dictionary = {}       # instanceId -> placement
var appearances: Dictionary = {}       # key -> manifest entry
var nodes: Dictionary = {}             # instanceId -> Node3D (drawn)
var pending: Dictionary = {}           # instanceId -> scene path (threaded load running)
var scene_cache: Dictionary = {}       # key -> {"scene": PackedScene, "users": int}
var missing: Dictionary = {}           # instanceId -> reason (not drawn)
var attach_ms_frame := 0.0
var stats := {"requested": 0, "attached": 0, "freed": 0, "maxAttachMs": 0.0, "peakDrawn": 0, "peakPending": 0, "missing": 0, "attachMs": []}
var log_lines: Array = []

func _log(line: String) -> void:
    log_lines.append("%d %s" % [Time.get_ticks_msec(), line])
    if log_lines.size() > 200: log_lines.pop_front()

func set_origin(native_to_world_offset: Vector3) -> void:
    position = -native_to_world_offset

# Loads the manifest of a territory bg. A territory without a manifest still opens: the authority's placements are then shown as name
# plates only (`plate_only`); no body is substituted. Returns true when a manifest exists.
# A manifest generated while the client is already standing in the territory is picked up: Main calls `manifest_due()` every frame and
# reopens (a file-exists check every 3 s, no pack list anywhere).
var manifest_missing := false
var _manifest_checked_msec := 0
func manifest_due() -> bool:
    if not manifest_missing or bg.is_empty(): return false
    var now := Time.get_ticks_msec()
    if now - _manifest_checked_msec < 3000: return false
    _manifest_checked_msec = now
    return FileAccess.file_exists(project_root.path_join("data/territories/npcs/%s.appearance.json" % bg))

func open(root: String, bg_name: String) -> bool:
    close()
    project_root = root
    bg = bg_name
    var path := root.path_join("data/territories/npcs/%s.appearance.json" % bg_name)
    manifest_missing = false
    _manifest_checked_msec = Time.get_ticks_msec()
    if not FileAccess.file_exists(path):
        manifest_missing = true
        _log("no appearance manifest for " + bg_name + " (placements from the authority are plates only)")
        return false
    var data = JSON.parse_string(FileAccess.get_file_as_string(path))
    if not data is Dictionary: return false
    asset_root = root.path_join(str(data.get("assetRoot", "state/conversion-cache")))
    appearances = data.get("appearances", {})
    placements = data.get("placements", [])
    for p in placements: by_instance[int(p.instanceId)] = p
    _log("opened %s: %d placements, %d appearances" % [bg, placements.size(), appearances.size()])
    return true

# The authority's `npcs` (state.territory.npcs / state.world.npcs: original EventNPC placements within 40 m, nearest 32): which
# placements are shown and the ids a talk may address. The manifest keeps the appearance, name and pose. null = the snapshot has
# no list (older authority, loading): the manifest radius decides as before. A drawn placement stays until FREE_RADIUS.
var server_active := false
var server_ids: Dictionary = {}        # instanceId -> server entry (visible ones)
var server_hidden: Dictionary = {}     # instanceId -> true: the authority lists it with visible:false (pop condition not met)
var plate_only: Dictionary = {}        # instanceId -> reason: drawn as a name plate without a body
func set_server_list(list) -> void:
    server_active = list is Array
    server_ids = {}
    server_hidden = {}
    if not server_active: return
    for entry in list:
        if not entry is Dictionary: continue
        var id := int(entry.get("instanceId", 0))
        if entry.has("visible") and not bool(entry.get("visible")): server_hidden[id] = str(entry.get("pop", ""))
        else: server_ids[id] = entry

func server_entry(instance_id: int) -> Dictionary:
    return server_ids.get(instance_id, {})

func close() -> void:
    server_active = false
    server_ids = {}
    for id in nodes.keys(): _free_node(int(id))
    nodes.clear()
    plate_only.clear()
    pending.clear()
    scene_cache.clear()
    missing.clear()
    placements = []
    by_instance = {}
    appearances = {}
    bg = ""

func drawn_count() -> int:
    return nodes.size()

func _path_for(placement: Dictionary) -> String:
    var key = placement.get("appearance")
    if key == null or not appearances.has(key): return ""
    return asset_root.path_join(str(appearances[key].get("scene", "")))

# Per-frame streaming around the player's native position.
func update(player_native: Vector3) -> void:
    attach_ms_frame = 0.0
    if placements.is_empty() and not server_active: return
    # Pop conditions the authority reports (visible:false) take effect at once: a drawn placement is removed, none is requested.
    for id in nodes.keys():
        if server_hidden.has(int(id)):
            _free_node(int(id))
            nodes.erase(id)
    _plates_for_unbodied(player_native)
    var want: Array = []
    for p in placements:
        var id := int(p.instanceId)
        if p.get("appearance") == null or nodes.has(id) or pending.has(id) or missing.has(id): continue
        if server_active and not server_ids.has(id): continue
        var d := Vector2(float(p.position[0]) - player_native.x, float(p.position[2]) - player_native.z).length()
        if d <= LOAD_RADIUS: want.append([d, p])
    want.sort_custom(func(a, b): return a[0] < b[0])
    for entry in want:
        if pending.size() >= MAX_PENDING: break
        _request(entry[1])
    # Finished loads: at most one instantiate per frame, inside the budget.
    for id in pending.keys():
        var path: String = pending[id]
        var status := ResourceLoader.load_threaded_get_status(path)
        if status == ResourceLoader.THREAD_LOAD_FAILED or status == ResourceLoader.THREAD_LOAD_INVALID_RESOURCE:
            pending.erase(id)
            missing[id] = "load failed"
            stats.missing += 1
            _log("load failed %s" % path.get_file())
            continue
        if status != ResourceLoader.THREAD_LOAD_LOADED or attach_ms_frame > 0.0: continue
        var started := Time.get_ticks_usec()
        var scene = ResourceLoader.load_threaded_get(path)
        pending.erase(id)
        if not scene is PackedScene:
            missing[id] = "not a scene"
            stats.missing += 1
            continue
        _attach(int(id), scene)
        attach_ms_frame = (Time.get_ticks_usec() - started) / 1000.0
        stats.maxAttachMs = maxf(float(stats.maxAttachMs), attach_ms_frame)
        if stats.attachMs.size() < 400: stats.attachMs.append(snappedf(attach_ms_frame, 0.01))
    # Free the far ones.
    for id in nodes.keys():
        var p: Dictionary = by_instance[int(id)]
        var d := Vector2(float(p.position[0]) - player_native.x, float(p.position[2]) - player_native.z).length()
        if d > FREE_RADIUS:
            _free_node(int(id))
            nodes.erase(id)
    _fade_plates()
    stats.peakDrawn = maxi(int(stats.peakDrawn), nodes.size())
    stats.peakPending = maxi(int(stats.peakPending), pending.size())

func _request(p: Dictionary) -> void:
    var id := int(p.instanceId)
    var key := str(p.appearance)
    if scene_cache.has(key):
        if attach_ms_frame > 0.0: return    # one instantiate per frame; retried next frame
        var started := Time.get_ticks_usec()
        _attach(id, scene_cache[key].scene)
        attach_ms_frame = (Time.get_ticks_usec() - started) / 1000.0
        stats.maxAttachMs = maxf(float(stats.maxAttachMs), attach_ms_frame)
        if stats.attachMs.size() < 400: stats.attachMs.append(snappedf(attach_ms_frame, 0.01))
        return
    var path := _path_for(p)
    if path.is_empty() or not FileAccess.file_exists(path):
        missing[id] = "scene missing"
        stats.missing += 1
        _log("scene missing for %s (%s)" % [p.get("name"), path.get_file()])
        return
    if ResourceLoader.load_threaded_request(path) != OK:
        missing[id] = "request refused"
        stats.missing += 1
        return
    pending[id] = path
    stats.requested += 1

func _attach(id: int, scene: PackedScene) -> void:
    var p: Dictionary = by_instance[id]
    var key := str(p.appearance)
    if not scene_cache.has(key): scene_cache[key] = {"scene": scene, "users": 0}
    scene_cache[key].users += 1
    var holder := Node3D.new()
    holder.name = "Npc_%d" % id
    holder.set_meta("instance_id", id)
    holder.set_meta("placement", p)
    var visual: Node3D = scene.instantiate()
    visual.name = "Visual"
    var entry: Dictionary = appearances.get(key, {})
    var height_scale = entry.get("heightScale")   # null in manifests whose height scale is unknown
    var placement_scale = p.get("scale")
    var scale_factor := (float(height_scale) if height_scale is float or height_scale is int else 1.0) * (float(placement_scale[0]) if placement_scale is Array and placement_scale.size() > 0 else 1.0)
    visual.scale = Vector3.ONE * scale_factor
    holder.add_child(visual)
    holder.position = Vector3(float(p.position[0]), float(p.position[1]), float(p.position[2]))
    holder.rotation.y = float(p.get("yaw", 0.0))
    holder.set_meta("home_position", holder.position)
    holder.set_meta("home_yaw", holder.rotation.y)
    holder.add_child(_plate(p, PLATE_HEIGHT * scale_factor))
    add_child(holder)
    nodes[id] = holder
    stats.attached += 1
    play(id, "idle")

# Name plate (TC name, title on a second line): screen-constant size, fades with distance (NamePlate.gd, per frame in `update`).
func _plate(p: Dictionary, height: float) -> Label3D:
    var label := Label3D.new()
    label.name = "Nameplate"
    var title = p.get("title")
    var shown_name := "" if p.get("name") == null else str(p.name)
    label.text = shown_name + ("\n" + str(title) if title != null and str(title) != "" else "")
    label.visible = not label.text.is_empty()
    label.position.y = height
    preload("NamePlate.gd").style(label)
    return label

# Authority placements that have no body to draw (no manifest, appearance null, or the scene is missing): a name plate stands at the
# placement and nothing replaces the body. Placements without a name get nothing. Counted in `stats.plateOnly`.
func _plates_for_unbodied(player_native: Vector3) -> void:
    if not server_active: return
    for id in server_ids:
        if nodes.has(id) or pending.has(id): continue
        var entry: Dictionary = server_ids[id]
        var p: Dictionary = by_instance.get(id, {})
        var bodied: bool = not p.is_empty() and p.get("appearance") != null and not missing.has(id)
        if bodied: continue
        if entry.get("name") == null: continue
        if Vector2(float(entry.x) - player_native.x, float(entry.z) - player_native.z).length() > LOAD_RADIUS: continue
        var synthetic := {"instanceId": id, "position": [float(entry.x), float(entry.y), float(entry.z)], "yaw": float(entry.get("yaw", 0.0)),
            "name": entry.get("name"), "title": entry.get("title"), "appearance": null, "scale": [1, 1, 1], "plateOnly": true}
        by_instance[id] = synthetic
        var holder := Node3D.new()
        holder.name = "NpcPlate_%d" % id
        holder.set_meta("instance_id", id)
        holder.set_meta("placement", synthetic)
        holder.position = Vector3(synthetic.position[0], synthetic.position[1], synthetic.position[2])
        holder.rotation.y = float(synthetic.yaw)
        var plate := _plate(synthetic, PLATE_HEIGHT)
        holder.add_child(plate)
        add_child(holder)
        nodes[id] = holder
        plate_only[id] = "no appearance manifest" if (p.is_empty() or p.get("appearance") == null) else "scene missing"
        stats["plateOnly"] = plate_only.size()

func _fade_plates() -> void:
    var camera := get_viewport().get_camera_3d()
    for id in nodes:
        var holder: Node3D = nodes[id]
        var label := holder.get_node_or_null("Nameplate") as Label3D
        if label == null: continue
        if plate_only.has(id):
            # The quest-layer placement of a person who also stands there as a drawn body (same name within a metre, e.g. 莫莫蒂 1003988 on
            # top of the station NPC 1001353) keeps no plate of its own: the body's plate is the one shown, and a click still reaches it.
            var mine: Dictionary = by_instance.get(int(id), {})
            var duplicate := false
            for other in nodes:
                var o: Dictionary = by_instance.get(int(other), {})
                if int(other) == int(id) or o.is_empty() or o.has("plateOnly") or str(o.get("name", "")) != str(mine.get("name", "")): continue
                if Vector2(float(o.position[0]) - float(mine.position[0]), float(o.position[2]) - float(mine.position[2])).length() < 1.0:
                    duplicate = true
                    break
            label.set_meta("duplicate", duplicate)
            if duplicate:
                label.visible = false
                continue
            label.visible = not label.text.is_empty()
        preload("NamePlate.gd").fade(label, camera)

func _free_node(id: int) -> void:
    var node: Node3D = nodes.get(id)
    if node == null: return
    var p: Dictionary = by_instance.get(id, {})
    var key := str(p.get("appearance", ""))
    plate_only.erase(id)
    if p.has("plateOnly"): by_instance.erase(id)
    elif scene_cache.has(key):
        scene_cache[key].users -= 1
        if scene_cache[key].users <= 0: scene_cache.erase(key)
    node.queue_free()
    stats.freed += 1

# Plays a clip of a drawn NPC when its scene has it (idle loops).
func play(id: int, clip: String) -> bool:
    var node: Node3D = nodes.get(id)
    if node == null: return false
    var visual: Node = node.get_node_or_null("Visual")
    if visual == null: return false
    var p: Dictionary = by_instance.get(id, {})
    if clip == "idle":
        # Human scenes name the clip "idle"; non-human scenes keep the native take (cbbm_id0 / cbnm_id0): the manifest names it.
        clip = str(appearances.get(str(p.get("appearance", "")), {}).get("clip", "idle"))
    var player: AnimationPlayer = null
    if visual.has_meta("animation_player_path"): player = visual.get_node_or_null(visual.get_meta("animation_player_path")) as AnimationPlayer
    if player == null: player = _find_player(visual)
    if player == null or not player.has_animation(clip): return false
    if clip.contains("id0") or clip == "idle": player.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
    if player.current_animation != clip: player.play(clip, 0.15)
    return true

func _find_player(root: Node) -> AnimationPlayer:
    if root is AnimationPlayer: return root
    for child in root.get_children():
        var found := _find_player(child)
        if found != null: return found
    return null

func node_for(id: int) -> Node3D:
    return nodes.get(id)

func placement_for(id: int) -> Dictionary:
    return by_instance.get(id, {})

# NPC id the journal guide points at (set by Main): when placements overlap (a station NPC and the quest-layer placement of the same
# person stand on one spot), the one the guide names is the one a click or F reaches.
var preferred_npc_id := 0
const PREFER_BONUS := 0.8
func _bonus(instance_id: int) -> float:
    return PREFER_BONUS if preferred_npc_id != 0 and int(server_ids.get(instance_id, {}).get("id", 0)) == preferred_npc_id else 0.0

# Instance id of the drawn placement nearest to a native position inside the radius (planar), or 0.
func nearest(native: Vector3, radius: float) -> int:
    var best := 0
    var best_score := radius
    for id in nodes:
        if server_active and not server_ids.has(int(id)): continue    # only placements the authority lists can be addressed
        var p: Dictionary = by_instance[int(id)]
        var d := Vector2(float(p.position[0]) - native.x, float(p.position[2]) - native.z).length()
        if d > radius: continue
        var score := d - _bonus(int(id))
        if score <= best_score:
            best_score = score
            best = int(id)
    return best

# The drawn placement closest to a screen ray (within `reach` metres of the ray), nearest to the camera first.
func pick(camera: Camera3D, screen: Vector2, native_player: Vector3, radius: float) -> int:
    var origin := camera.project_ray_origin(screen)
    var direction := camera.project_ray_normal(screen)
    var best := 0
    var best_distance := 1.0e9
    for id in nodes:
        var node: Node3D = nodes[id]
        if not node.visible or (server_active and not server_ids.has(int(id))): continue
        var p: Dictionary = by_instance[int(id)]
        if Vector2(float(p.position[0]) - native_player.x, float(p.position[2]) - native_player.z).length() > radius: continue
        var centre := node.global_position + Vector3.UP * 0.95
        var along := (centre - origin).dot(direction)
        if along <= 0.0: continue
        var off := (origin + direction * along).distance_to(centre)
        var rank := along - _bonus(int(id)) * 4.0          # overlapping placements: the guide's NPC first
        if off < 0.8 and rank < best_distance:
            best_distance = rank
            best = int(id)
    return best

func evidence() -> Dictionary:
    var copy := stats.duplicate(true)
    copy["drawn"] = nodes.size()
    copy["pending"] = pending.size()
    copy["cachedScenes"] = scene_cache.size()
    copy["missingNow"] = missing.size()
    copy["bg"] = bg
    copy["plateOnlyNow"] = plate_only.size()
    copy["hiddenByPop"] = server_hidden.size()
    return copy
