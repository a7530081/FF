extends Node3D

# Full-size Ul'dah town: Steps of Nald (TerritoryType 130, bg w1t1) and Steps of Thal (131, w1t2) rendered
# through TerritoryStream and walked with TerritoryCollision (client port of the shared movement rule).
# Used by Main for the Ul'dah origin instead of SafeTown (the cropped 11 x 15 m district), which stays in
# use for Limsa Lominsa and Gridania. Duck-typed with SafeTown: Main, StoryCutscene, PerfProbe and the
# engine-route checks call the same members.
#
# Coordinates: "town-local" = native world - ORIGIN, the same frame SafeTown used for Ul'dah
# (district.json centre (-47, 4, -141), facing 1, no rotation), so Main's town_position, camera framing
# and the conversation close-up keep working. Both territories use that one offset.
#
# Two position sources:
#  - Authority (normal play): the server's `state.territory` (docs/server-v31.md "Territory location and
#    original collision"). Main sends `town-move` and predicts the own character with LocalPredictor using
#    `predict_move` (this collision) as its mover, reconciled to `territory.self`. Exits, 130 <-> 131
#    transfers and field entry are decided by the server only; the scene follows `territoryId`; the quest,
#    gear and route stations stand at the server's station points and use its `inRange`.
#  - LocalMotion (fallback when the authority sends no territory): client-local walking on the same
#    collision with the client-side ExitRange trigger in update().

const Stream = preload("TerritoryStream.gd")
const Collision = preload("TerritoryCollision.gd")
const SafeTown = preload("SafeTown.gd")

# Station ids of the authority's `stations` (docs/server-v31.md): quest 莫莫蒂, guild 帕帕斯, gear 勞力士, route 米米古恩 and the
# aetheryte, all at their original placements. Roles/accents are the project's own labels (SafeTown's for the old three).
const STATIONS = {
    "quest": {"role": "冒險委託", "accent": Color("e9be7c")},
    "guild": {"role": "冒險者行會", "accent": Color("d6c08a")},
    "gear": {"role": "裝備整備", "accent": Color("8acbe4")},
    "route": {"role": "出發", "accent": Color("b0d9a2")},
    "aetheryte": {"role": "乙太之光", "accent": Color("9ddde7")},
}
# The residents this client built for the cropped district (roster.json); used only without the authority.
const LEGACY_RESIDENTS := ["quest", "gear", "route"]
const CRYSTAL_ID := 9              # Aetheryte row of the plaza crystal in state.territory.aethernet (shards are 33 and 34)
const SPAWN = SafeTown.SPAWN
const HOME := 130
const TERRITORY_BG := {130: "w1t1", 131: "w1t2"}     # Ul'dah pair (checks); the served set is `served_bg`
# Every served town and indoor pack, territoryId -> bg (data/territories/served-index.json, `load_served`). Any of them is entered through
# this same stream / collision / music / NPC path; Ul'dah's stations stay Ul'dah-only (HOME).
static var served_bg: Dictionary = {130: "w1t1", 131: "w1t2"}
static var served_names: Dictionary = {}
static var served_kind: Dictionary = {}          # territoryId -> "town" / "indoor" / "field"
static var served_field_bg: Dictionary = {}      # territoryId -> bg of every served field
static var _served_loaded := false

static func load_served(root: String) -> void:
    if _served_loaded: return
    _served_loaded = true
    var data = JSON.parse_string(FileAccess.get_file_as_string(root.path_join("data/territories/served-index.json")))
    if not data is Dictionary: return
    for bg in data.get("territories", {}):
        var row: Dictionary = data.territories[bg]
        if str(row.get("served", "")) in ["town", "indoor"]:
            served_bg[int(row.territoryId)] = str(bg)
            served_names[int(row.territoryId)] = str(row.get("placeName", ""))
        if str(row.get("served", "")) != "":
            served_kind[int(row.territoryId)] = str(row.served)
        if str(row.get("served", "")) == "field": served_field_bg[int(row.territoryId)] = str(bg)

static func bg_for(id: int) -> String:
    return str(served_bg.get(id, ""))

# True when the territory's baked pack (scene + collision) exists, so a TerritoryTown can show it.
static func can_show(root: String, id: int) -> bool:
    var bg := bg_for(id)
    if bg.is_empty(): return false
    var base := root.path_join("state/conversion-cache/territories").path_join(bg)
    return FileAccess.file_exists(base.path_join("scene/manifest.json")) and FileAccess.file_exists(base.path_join("collision/collision.rcol"))
# Arrival: the LVD_aetheryte_01 PopRange south of the plaza aetheryte (planmap 82495/3693863), one of the
# four original teleport arrival ranges around it; all four reach every exit under the movement rule
# (state/conversion-cache/territories/w1t1/collision/gate-report.json).
const SPAWN_POP_RANGE := 3693863
const SPEED := 4.0
const INTERACTION_RANGE := 2.5
# The plaza aetheryte stands on a 1.2 m pedestal (not climbable at the 0.5 m step); the nearest floor is
# about 4 m from its centre.
const AETHERYTE_RANGE := 6.0
# Station residents of this client (quest board, gear, departures). They were placed arbitrarily inside the
# old strip; here they stand on the sunken ring of the aetheryte plaza, 9-9.5 m from the crystal, on floor
# checked with TerritoryCollision.can_stand_at. These are NOT original NPC placements.
const STATION_NATIVE := {
    "quest": Vector3(-138.7239, -3.2868, -162.7647),
    "gear": Vector3(-149.0090, -3.2864, -161.8649),
    "route": Vector3(-135.3327, -3.2865, -167.2003),
}
const LOAD_RADIUS_READY := 96.0   # cells within this distance of the player must be attached before play

# ---------------------------------------------------------------- duck-typed SafeTown members
var people: Dictionary = {}
var residents: Dictionary = {}
var markers: Dictionary = {}
var props_loaded: Array[String] = []
var surfaces_loaded: Array[String] = []
var origin_town_id := ""
var scene_issues: Array[String] = []
var native_instances := 0
var travel: Dictionary = {}
var travel_root := ""
var gate_scene: Node3D = null
var inside_gate := false
var height_grid: Dictionary = {}

# ---------------------------------------------------------------- territory state
var origin := Vector3(-47, 4.0, -141)
var project_root := ""
var territories: Dictionary = {}      # id -> {"id","bg","stream","collision","markers","pops","exits","root"}
var current_id := HOME
var home_id := HOME                   # the territory this town was built for (Ul'dah 130 keeps its stations)
var loading := true
var motion: LocalMotion
var aetheryte_native := Vector3.INF
var last_field_exit: Dictionary = {}  # exit used to leave for a field; arrival on return uses its return PopRange
var _arrival_local := Vector3.ZERO
var _needs_snap := true
var _exit_armed := false
var _focus_native := Vector3.ZERO
var _home_root: Node3D
var _overlay: CanvasLayer
var _load_started_usec := 0
var load_log: Array = []             # [{territory, seconds}] for checks
var authority: Dictionary = {}       # latest state.territory; empty = local fallback
var server_stations: Dictionary = {} # id -> {"local", "inRange", "range", "npcId", "instanceId", "name", "title", "yaw", "functions"} from the authority
var aethernet: Array = []            # [{id, name, range, inRange, distance, local}] of state.territory.aethernet (crystal + shards)
var adopted: Dictionary = {}         # station id -> the original NPC's visual node (TerritoryNpcs) that stands in for the resident model
var npc_lookup: Callable = Callable() # instanceId -> NPC holder node (set by Main from TerritoryNpcs.node_for)

# Position source + move request. Local implementation: collide with the territory's PCB data.
class LocalMotion:
    var town
    func _init(owner) -> void:
        town = owner
    # Requested horizontal movement (world direction, |dir| <= 1) for this frame; returns the new feet
    # position (town-local). While the territory is loading the character does not move.
    func move(at: Vector3, direction: Vector2, delta: float) -> Vector3:
        var col = town.collision()
        if town.loading or col == null or not col.is_ready(): return at
        var step: Vector3 = Vector3(direction.x, 0, direction.y) * town.SPEED * delta
        return col.move(at + town.origin, step) - town.origin

# ---------------------------------------------------------------- build

static func available(root: String) -> bool:
    for bg in ["w1t1", "w1t2"]:
        var base := root.path_join("state/conversion-cache/territories").path_join(bg)
        if not FileAccess.file_exists(base.path_join("scene/manifest.json")) or not FileAccess.file_exists(base.path_join("collision/collision.rcol")):
            return false
    return true

func build(root: String, city_id: String = "uldah", first_territory: int = HOME) -> void:
    project_root = root
    load_served(root)
    home_id = first_territory
    current_id = first_territory
    origin_town_id = city_id
    motion = LocalMotion.new(self)
    var town_root := root.path_join("state/conversion-cache/towns").path_join(city_id)
    var district = JSON.parse_string(FileAccess.get_file_as_string(town_root.path_join("district.json")))
    if district is Dictionary and district.get("center") is Array and int(district.get("facing", 1)) == 1:
        origin = Vector3(district.center[0], district.center[1], district.center[2])
    var roster := town_root.path_join("npcs/roster.json")
    if FileAccess.file_exists(roster):
        var entries = JSON.parse_string(FileAccess.get_file_as_string(roster))
        if entries is Dictionary: residents = entries
    travel_root = town_root.path_join("travel")
    if FileAccess.file_exists(travel_root.path_join("travel.json")):
        var parsed = JSON.parse_string(FileAccess.get_file_as_string(travel_root.path_join("travel.json")))
        if parsed is Dictionary: travel = parsed
    _home_root = Node3D.new()
    _home_root.name = "StepsOfNaldStations"
    add_child(_home_root)
    _territory(home_id)
    if home_id == HOME:
        for marker in territories[HOME].markers.get("aetherytes", []):
            if str(marker.get("layer", "")) == "LVD_aetheryte_01":
                aetheryte_native = _vec(marker.position)
        if aetheryte_native == Vector3.INF:
            scene_issues.append("Missing plaza aetheryte marker in w1t1 markers.json")
        for id in LEGACY_RESIDENTS:
            _station(id, town_root.path_join("npcs"))
        # Stations without a legacy resident (the guild counter): prompt marker only, the original NPC is drawn by TerritoryNpcs.
        _marker_station("guild")
        if aetheryte_native != Vector3.INF:
            markers["aetheryte"] = _label(_home_root, crystal_name(), aetheryte_native - origin + Vector3.UP * 6.5, Color("9ddde7"))
    _build_overlay()
    hide()

func _territory(id: int) -> Dictionary:
    if territories.has(id): return territories[id]
    var bg: String = bg_for(id)
    var base := project_root.path_join("state/conversion-cache/territories").path_join(bg)
    var stream := Stream.new()
    stream.name = "Territory_" + bg
    stream.hide_lod_dummy = true
    if not stream.open(base.path_join("scene/manifest.json"), origin):
        scene_issues.append_array(stream.issues)
    add_child(stream)
    preload("TerritoryLights.gd").attach(stream, project_root, bg)   # local lights from the game's LayLight data (docs "Lighting")
    var collision := Collision.new()
    collision.load_async(base.path_join("collision/collision.rcol"))
    var marker_data = JSON.parse_string(FileAccess.get_file_as_string(base.path_join("scene/markers.json")))
    var all: Dictionary = marker_data.get("markers", {}) if marker_data is Dictionary else {}
    if all.is_empty(): scene_issues.append("Missing markers for " + bg)
    var pops := {}
    for pop in all.get("popRanges", []):
        pops[int(pop.InstanceId)] = pop
    var root := Node3D.new()
    root.name = "Labels_" + bg
    add_child(root)
    var exits := []
    for exit in all.get("exits", []):
        var destination: Dictionary = exit.get("destination", {})
        if not bool(destination.get("paired", false)): continue
        var transform := _native_transform(exit.matrix)
        exits.append({"id": str(exit.id), "marker": exit, "inverse": transform.affine_inverse(), "centre": transform.origin,
            "territoryType": int(destination.territoryType), "destination": destination, "placeName": str(destination.get("placeName", ""))})
        _label(root, "→ " + str(destination.get("placeName", destination.territoryType)), transform.origin - origin + Vector3.UP * 2.6, Color("b0d9a2"))
    var entry := {"id": id, "bg": bg, "stream": stream, "collision": collision, "markers": all, "pops": pops, "exits": exits, "root": root}
    territories[id] = entry
    _show_only(current_id if territories.has(current_id) else id)
    return entry

func _show_only(id: int) -> void:
    for key in territories:
        var entry: Dictionary = territories[key]
        entry.stream.visible = key == id
        entry.root.visible = key == id
    if _home_root != null: _home_root.visible = id == HOME and home_id == HOME

func _native_transform(m: Array) -> Transform3D:
    # Native row-vector matrix -> Godot basis columns (same mapping as NativeScene.gd and the cell packs).
    return Transform3D(Basis(Vector3(m[0], m[1], m[2]), Vector3(m[4], m[5], m[6]), Vector3(m[8], m[9], m[10])), Vector3(m[12], m[13], m[14]))

func _vec(v: Array) -> Vector3:
    return Vector3(v[0], v[1], v[2])

func _label(parent: Node3D, title: String, at: Vector3, color: Color) -> Label3D:
    var label := Label3D.new()
    label.text = title
    label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
    label.font_size = 32
    label.pixel_size = 0.006
    label.outline_size = 9
    label.modulate = color
    label.position = at
    parent.add_child(label)
    return label

func _build_overlay() -> void:
    # The shared loading cover (LoadingCover.gd); the town drives its own readiness (collision + near cells).
    _overlay = preload("LoadingCover.gd").new()
    add_child(_overlay)

# ---------------------------------------------------------------- territory switching and loading

func current() -> Dictionary:
    return territories.get(current_id, {})

func collision():
    var entry := current()
    return entry.get("collision") if not entry.is_empty() else null

func territory_name(id: int = -1) -> String:
    var key := current_id if id < 0 else id
    if authority_active() and int(authority.get("territoryId", 0)) == key and not str(authority.get("placeName", "")).is_empty(): return str(authority.placeName)
    return str(served_names.get(key, {130: "烏爾達哈現世回廊", 131: "烏爾達哈來生回廊"}.get(key, "")))

func _switch(id: int, arrival_native: Vector3) -> Vector3:
    if id != current_id or not territories.has(id):
        _territory(id)
        current_id = id
        _show_only(id)
    loading = true
    _needs_snap = true
    _exit_armed = false
    _load_started_usec = Time.get_ticks_usec()
    _focus_native = arrival_native
    current().stream.set_focus(arrival_native)
    _arrival_local = arrival_native - origin
    # The cover goes up in the same frame as the switch: the territory just made visible (and, on a first visit, built) must
    # not be drawn uncovered for one frame before _process shows it.
    if _overlay != null and is_visible_in_tree(): _overlay.show_text("%s　載入中⋯⋯" % territory_name())
    return _arrival_local

func _pop_native(id: int, instance_id: int) -> Vector3:
    var pop = _territory(id).pops.get(instance_id)
    return _vec(pop.position) if pop is Dictionary else Vector3.INF

# ---------------------------------------------------------------- authority (state.territory)

func authority_active() -> bool:
    return not authority.is_empty()

static func _self_world(t: Dictionary) -> Vector3:
    var s: Dictionary = t.get("self", {})
    return Vector3(float(s.get("x", 0)), float(s.get("y", 0)), float(s.get("z", 0)))

# Takes the latest state.territory (or null). Returns true when the shown territory changed (a server
# transfer), so Main re-places camera and music. The scene switches only on the authority's territoryId.
func apply_territory(t) -> bool:
    if not t is Dictionary or not served_bg.has(int(t.get("territoryId", 0))):
        authority = {}
        server_stations = {}
        return false
    authority = t
    for station in t.get("stations", []):
        var id := str(station.get("id", ""))
        if not STATIONS.has(id): continue
        var p: Dictionary = station.get("position", {})
        var local := Vector3(float(p.get("x", 0)), float(p.get("y", 0)), float(p.get("z", 0))) - origin
        var previous: Dictionary = server_stations.get(id, {})
        server_stations[id] = {"local": local, "inRange": bool(station.get("inRange", false)), "range": float(station.get("range", INTERACTION_RANGE)),
            "npcId": int(station.get("npcId", 0)), "instanceId": int(station.get("instanceId", 0)), "name": str(station.get("name", "")),
            "title": "" if station.get("title") == null else str(station.get("title")), "yaw": float(station.get("yaw", 0.0)), "functions": station.get("functions", [])}
        if previous.is_empty() or previous.local.distance_to(local) > 0.01:
            var node := _home_root.get_node_or_null("Station_" + id) as Node3D if _home_root != null else null
            if node != null: node.position = local
            if id == "aetheryte" and markers.has("aetheryte"):
                markers["aetheryte"].position = local + Vector3.UP * 6.5
    aethernet = []
    for point in t.get("aethernet", []):
        var q: Dictionary = point.get("position", {})
        aethernet.append({"id": int(point.get("aetheryteId", 0)), "name": str(point.get("name", "")), "range": float(point.get("range", 4.0)),
            "inRange": bool(point.get("inRange", false)), "distance": float(point.get("distance", 0.0)),
            "local": Vector3(float(q.get("x", 0)), float(q.get("y", 0)), float(q.get("z", 0))) - origin})
    var id := int(t.territoryId)
    if id == current_id and territories.has(id): return false
    _switch(id, _self_world(t))
    return true

# LocalPredictor mover: the authority's movement rule on this territory's collision (world frame).
func predict_move(from: Vector3, motion3: Vector3) -> Vector3:
    var col = collision()
    if loading or col == null or not col.is_ready(): return from
    return col.move(from, Vector3(motion3.x, 0, motion3.z))

# Walkable waypoints (town-local) from `from` to within `reach` metres (planar) of `goal`, found by a
# breadth-first flood of 0.5 m mover steps on this territory's collision within `radius` of the start.
# For automated checks walking to stations (the server's points are not all reachable in a straight line);
# empty when no connected floor gets that close. Engineering helper, not a navmesh.
func path_to(from: Vector3, goal: Vector3, reach: float = 2.0, radius: float = 30.0) -> Array:
    var col = collision()
    if loading or col == null or not col.is_ready(): return []
    var start: Vector3 = from + origin
    var target: Vector3 = goal + origin
    var key0 := Vector2i(0, 0)
    var parent := {key0: key0}
    var at := {key0: start}
    var queue := [key0]
    var head := 0
    while head < queue.size():
        var k: Vector2i = queue[head]
        head += 1
        var p: Vector3 = at[k]
        if Vector2(p.x - target.x, p.z - target.z).length() <= reach:
            var points := []
            while true:
                points.push_front(at[k] - origin)
                if k == key0: break
                k = parent[k]
            return points
        for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 1), Vector2i(1, -1), Vector2i(-1, 1), Vector2i(-1, -1)]:
            var n: Vector2i = k + d
            if parent.has(n): continue
            var want := start + Vector3(n.x * 0.5, 0, n.y * 0.5)
            if Vector2(want.x - start.x, want.z - start.z).length() > radius: continue
            var q: Vector3 = col.move(p, Vector3(want.x - p.x, 0, want.z - p.z))
            if Vector2(q.x - want.x, q.z - want.z).length() > 0.05: continue
            parent[n] = k
            at[n] = q
            queue.append(n)
    return []

# A* over the same 0.5 m mover steps for far goals (stations 70-110 m from the spawn): weighted heuristic, so the path is
# not the shortest. `max_nodes` bounds the search; returns waypoints (town-local) or [] when none within the bound.
# Engineering helper for automated checks, not a navmesh.
func path_astar(from: Vector3, goal: Vector3, reach: float = 2.0, max_nodes: int = 150000) -> Array:
    var col = collision()
    if loading or col == null or not col.is_ready(): return []
    var start: Vector3 = from + origin
    var target: Vector3 = goal + origin
    var key0 := Vector2i(0, 0)
    var parent := {key0: key0}
    var at := {key0: start}
    var cost := {key0: 0.0}
    var closed := {}
    var heap: Array = [[Vector2(start.x - target.x, start.z - target.z).length() * 1.4, key0]]
    var expanded := 0
    while not heap.is_empty() and expanded < max_nodes:
        var entry = _heap_pop(heap)
        var k: Vector2i = entry[1]
        if closed.has(k): continue
        closed[k] = true
        expanded += 1
        var p: Vector3 = at[k]
        if Vector2(p.x - target.x, p.z - target.z).length() <= reach:
            var points := []
            while true:
                points.push_front(at[k] - origin)
                if k == key0: break
                k = parent[k]
            return points
        for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 1), Vector2i(1, -1), Vector2i(-1, 1), Vector2i(-1, -1)]:
            var n: Vector2i = k + d
            if closed.has(n): continue
            var want := start + Vector3(n.x * 0.5, 0, n.y * 0.5)
            var q: Vector3 = col.move(p, Vector3(want.x - p.x, 0, want.z - p.z))
            if Vector2(q.x - want.x, q.z - want.z).length() > 0.05: continue
            var c: float = float(cost[k]) + (0.5 if d.x == 0 or d.y == 0 else 0.7071)
            if cost.has(n) and cost[n] <= c: continue
            cost[n] = c
            parent[n] = k
            at[n] = q
            _heap_push(heap, [c + Vector2(q.x - target.x, q.z - target.z).length() * 1.4, n])
    return []

func reset_arrival() -> void:
    # Called by Main on every town entry. With the authority the arrival is its territory.self (spawn, saved
    # position or a field exit's return PopRange). Local fallback: returning from a field through a town exit
    # arrives at that exit's return PopRange; any other entry arrives at the plaza aetheryte.
    if authority_active():
        last_field_exit = {}
        _switch(int(authority.territoryId), _self_world(authority))
        return
    var target_id := HOME
    var target := _pop_native(HOME, SPAWN_POP_RANGE) if home_id == HOME else Vector3.INF
    if not last_field_exit.is_empty():
        var back := _pop_native(int(last_field_exit.territory), int(last_field_exit.returnInstanceId))
        if back != Vector3.INF:
            target_id = int(last_field_exit.territory)
            target = back
    last_field_exit = {}
    if target == Vector3.INF:
        scene_issues.append("Missing arrival PopRange")
        target = aetheryte_native + Vector3(0, -1.8, 6.6)
    _switch(target_id, target)

func spawn_position() -> Vector3:
    return _arrival_local

func _near_cells_attached(entry: Dictionary, at: Vector3) -> bool:
    return preload("LoadingCover.gd").cells_ready(entry.stream, at, LOAD_RADIUS_READY)

func _process(_delta: float) -> void:
    var entry := current()
    if entry.is_empty(): return
    entry.stream.set_focus(_focus_native)
    if loading:
        var col = entry.collision
        if not col.error.is_empty() and not scene_issues.has(col.error):
            scene_issues.append(col.error)
        if col.is_ready() and _near_cells_attached(entry, _focus_native):
            loading = false
            load_log.append({"territory": current_id, "seconds": snappedf((Time.get_ticks_usec() - _load_started_usec) / 1000000.0, 0.01),
                "cellsAttached": entry.stream.loaded_cells().size()})
            _overlay.hold()     # the cover outlasts `loading` by LoadingCover.WARM_FRAMES rendered frames
    var show_overlay := loading and is_visible_in_tree()
    if show_overlay: _overlay.show_text("%s　載入中⋯⋯" % territory_name())
    elif _overlay.visible and (not _overlay.holding() or not is_visible_in_tree()):
        _overlay.cancel_hold()
        _overlay.visible = false

# Per-frame update from Main with the character's town-local feet. Returns an event:
#   {"teleport": local}  arrival after a 130 <-> 131 transfer or the post-load floor snap
#   {"field": territoryType, "exit": id}  standing in an ExitRange to a territory this client does not stream
func update(at: Vector3, _delta: float = 0.0) -> Dictionary:
    var feet := at + origin
    _focus_native = feet
    if loading or authority_active(): return {}    # with the authority, exits and floor height are its own
    var col = collision()
    if _needs_snap:
        _needs_snap = false
        var y: float = col.floor_below(feet.x, feet.y, feet.z, 1.0, 10.0)
        if is_finite(y) and absf(y - feet.y) > 0.001:
            _arrival_local = Vector3(feet.x, y, feet.z) - origin
            return {"teleport": _arrival_local}
    var inside := _exit_at(feet)
    if inside.is_empty():
        _exit_armed = true
        return {}
    if not _exit_armed: return {}
    var destination: int = inside.territoryType
    if served_bg.has(destination):
        var arrival := _pop_native(destination, int(inside.destination.destInstanceId))
        if arrival == Vector3.INF:
            scene_issues.append("Missing paired PopRange %s in %s" % [inside.destination.destInstanceId, bg_for(destination)])
            _exit_armed = false
            return {}
        return {"teleport": _switch(destination, arrival), "territory": destination, "exit": inside.id}
    last_field_exit = {"territory": current_id, "returnInstanceId": int(inside.destination.returnInstanceId), "exit": inside.id}
    return {"field": destination, "exit": inside.id}

# Feet or feet + 0.9 m inside an ExitRange box ([-1,1]^3 times its matrix), as GateReport.InsideExit.
func _exit_at(feet: Vector3) -> Dictionary:
    for exit in current().get("exits", []):
        for lift in [0.0, 0.9]:
            var l: Vector3 = exit.inverse * (feet + Vector3.UP * lift)
            if absf(l.x) <= 1.0 and absf(l.y) <= 1.0 and absf(l.z) <= 1.0: return exit
    return {}

func exits() -> Array:
    return current().get("exits", [])

func exit_hint(at: Vector3) -> String:
    if authority_active():
        var near = authority.get("nearestExit")
        if not near is Dictionary or float(near.get("distance", 99.0)) >= 9.0: return ""
        var title := "前往" + str(near.get("destinationName", ""))
        return title + "（尚未開放）" if str(near.get("action", "")) == "unavailable" else title
    var feet := at + origin
    for exit in exits():
        if Vector2(feet.x, feet.z).distance_to(Vector2(exit.centre.x, exit.centre.z)) < 9.0:
            return "前往" + str(exit.placeName)
    return ""

# ---------------------------------------------------------------- SafeTown-compatible queries

func move_player(at: Vector3, input: Vector2, delta: float) -> Vector3:
    return motion.move(at, input, delta)

func at_field_exit(_at: Vector3) -> bool:
    return false     # handled by update(): the original ExitRanges replace the hand-placed gate corridor

func field_name() -> String:
    return "西薩納蘭"

func crystal_name() -> String:
    return "以太之光"

func surface_height(at: Vector3) -> float:
    # Floor at or below the point (town-local), NAN while loading or where there is none.
    var col = collision()
    if col == null or not col.is_ready(): return NAN
    var y: float = col.floor_below(at.x + origin.x, at.y + origin.y, at.z + origin.z, 0.5, 40.0)
    return y - origin.y if is_finite(y) else NAN

# Orbit camera occlusion hook: pull the eye in front of the first solid face between the look point and
# the eye (any solid PCB face; the material bit for camera collision is unverified).
# The ray starts at the character's head (camera_anchor, set by Main each frame) when known: the orbit's look
# point sits 1.65 m ahead of the feet and can be inside a pedestal or wall (seen at the plaza aetheryte).
var camera_anchor := Vector3.INF
func camera_occlusion(look: Vector3, eye: Vector3) -> Vector3:
    if not is_visible_in_tree() or loading: return eye
    var col = collision()
    if col == null or not col.is_ready(): return eye
    var from := look
    if camera_anchor.is_finite():
        from = camera_anchor + Vector3.UP * 1.5
        if col.raycast(from + origin, look + origin): from = camera_anchor + Vector3.UP * 0.9
    if not col.raycast(from + origin, eye + origin): return eye
    var span := eye - from
    var length := span.length()
    if length < 0.001: return eye
    return from + span / length * maxf(col.ray_fraction * length - 0.3, 0.35)

func camera_offset(at_station: bool) -> Vector3:
    return Vector3(1.5, 3.8, 6.4) if not at_station else Vector3(1.1, 3.2, 5.2)

func station_position(id: String) -> Vector3:
    if server_stations.has(id): return server_stations[id].local
    if id == "aetheryte":
        return aetheryte_native - origin if aetheryte_native != Vector3.INF else Vector3.INF
    if id == "aethernet":
        var shard := aethernet_in_range()
        return shard.local if not shard.is_empty() else Vector3.INF
    if STATION_NATIVE.has(id): return STATION_NATIVE[id] - origin
    return Vector3.INF

func station_role(id: String) -> String:
    if id == "aethernet": return "乙太之光網路"
    return str(STATIONS.get(id, {}).get("role", id))

# The server's name for the station's NPC (original TC name), then the legacy roster, then the role.
func resident_name(id: String) -> String:
    if id == "aetheryte": return crystal_name()
    if id == "aethernet":
        var shard := aethernet_in_range()
        return str(shard.get("name", station_role(id)))
    var named := str(server_stations.get(id, {}).get("name", ""))
    if not named.is_empty(): return named
    return str(residents.get(id, {}).get("name", station_role(id)))

func station_title(id: String) -> String:
    if server_stations.has(id): return str(server_stations[id].title)
    return str(residents.get(id, {}).get("title", ""))

# The shard (not the crystal) whose own range the character is inside, or {}.
func aethernet_in_range() -> Dictionary:
    for point in aethernet:
        if int(point.id) != CRYSTAL_ID and bool(point.inRange): return point
    return {}

# The other aethernet points to list from `from_id` (every point of the served town except the one stood at).
func aethernet_targets(from_id: int) -> Array:
    return aethernet.filter(func(p): return int(p.id) != from_id)

# The point the character is at: the shard in range, else the crystal when in its range.
func aethernet_here() -> int:
    var shard := aethernet_in_range()
    if not shard.is_empty(): return int(shard.id)
    for point in aethernet:
        if int(point.id) == CRYSTAL_ID and bool(point.inRange): return CRYSTAL_ID
    return 0

# Stand-in for a resident model: while the original NPC placement of a server station is drawn (TerritoryNpcs), that NPC is
# the station's character (turn, greet, close-up) and the legacy resident model is dropped; the marker keeps only the prompt.
func adopt_original_npcs() -> void:
    if not npc_lookup.is_valid(): return
    for id in server_stations:
        var instance_id: int = int(server_stations[id].instanceId)
        if instance_id == 0 or id == "aetheryte": continue
        var holder = npc_lookup.call(instance_id)
        var visual: Node3D = holder.get_node_or_null("Visual") as Node3D if holder != null and is_instance_valid(holder) else null
        if visual == null:
            if adopted.has(id) and not is_instance_valid(adopted[id]):
                adopted.erase(id)
                people.erase(id)
            continue
        if adopted.get(id) == visual: continue
        adopted[id] = visual
        var legacy = people.get(id) as Node3D
        if legacy != null and is_instance_valid(legacy) and not adopted.has("legacy-" + id):
            legacy.visible = false
            adopted["legacy-" + id] = true
        people[id] = visual
        if markers.has(id):
            markers[id].text = station_role(id)
            markers[id].position.y = face_position(id).y - station_position(id).y + 0.9

# Node that is turned toward the player: the NPC's holder (it carries the placement yaw) or the resident model.
func _turn_node(id: String) -> Node3D:
    var actor = people.get(id) as Node3D
    if actor == null or not is_instance_valid(actor): return null
    return actor.get_parent() as Node3D if adopted.get(id) == actor else actor

func _marker_station(id: String) -> void:
    var data: Dictionary = STATIONS[id]
    var node := Node3D.new()
    node.name = "Station_" + id
    node.position = Vector3(0, -1000, 0)       # until the authority sends the station point
    _home_root.add_child(node)
    var marker := Label3D.new()
    marker.position.y = 2.6
    marker.text = str(data.role)
    marker.billboard = BaseMaterial3D.BILLBOARD_ENABLED
    marker.font_size = 42
    marker.pixel_size = 0.006
    marker.modulate = data.accent
    marker.outline_size = 12
    node.add_child(marker)
    markers[id] = marker

func _station(id: String, resident_root: String) -> void:
    var data: Dictionary = STATIONS[id]
    var node := Node3D.new()
    node.name = "Station_" + id
    node.position = station_position(id)
    _home_root.add_child(node)
    var scene_path := resident_root.path_join(id + ".scn")
    var resident_scene = load(scene_path) as PackedScene if FileAccess.file_exists(scene_path) else null
    if resident_scene != null and residents.has(id):
        var model := resident_scene.instantiate() as Node3D
        model.scale *= float(residents[id].get("heightScale", 1.0))
        node.add_child(model)
        people[id] = model
        # Face the plaza aetheryte by default.
        if aetheryte_native != Vector3.INF:
            var toward: Vector3 = aetheryte_native - STATION_NATIVE[id]
            model.rotation.y = atan2(toward.x, toward.z)
        if model.has_meta("animation_player_path"):
            var player := model.get_node(model.get_meta("animation_player_path")) as AnimationPlayer
            if player.has_animation("idle"):
                player.play("idle")
                player.advance(0.0)
    else:
        scene_issues.append("缺少居民外觀：" + origin_town_id + "/" + id)
    var marker := Label3D.new()
    marker.position.y = face_position(id).y - node.position.y + 0.4
    marker.text = "%s\n%s" % [resident_name(id), data.role]
    marker.billboard = BaseMaterial3D.BILLBOARD_ENABLED
    marker.font_size = 42
    marker.pixel_size = 0.006
    marker.modulate = data.accent
    marker.outline_size = 12
    node.add_child(marker)
    markers[id] = marker

func face_position(id: String) -> Vector3:
    var actor = people.get(id) as Node3D
    if actor != null and actor.has_meta("skeleton_path") and actor.is_inside_tree():
        var skeleton := actor.get_node_or_null(actor.get_meta("skeleton_path")) as Skeleton3D
        if skeleton != null:
            var head := skeleton.find_bone("j_kao")
            if head >= 0:
                return to_local(skeleton.to_global(skeleton.get_bone_global_pose(head).origin)) + Vector3.UP * 0.08
    return station_position(id) + Vector3.UP * 1.6

func show_station_labels(except_id: String) -> void:
    for id in markers:
        markers[id].visible = id != except_id

func nearest_station(at: Vector3) -> String:
    if current_id != HOME or home_id != HOME or loading: return ""
    var result := ""
    var nearest := INTERACTION_RANGE
    if authority_active():
        # The authority's inRange (planar 2.5 m from its own position) decides; nearest of those wins.
        nearest = INF
        for id in server_stations:
            if not server_stations[id].inRange: continue
            var target: Vector3 = server_stations[id].local
            var distance := Vector2(at.x, at.z).distance_to(Vector2(target.x, target.z))
            if distance < nearest:
                nearest = distance
                result = id
        if not result.is_empty(): return result
    for id in ([] if authority_active() else LEGACY_RESIDENTS):
        var target := station_position(id)
        var distance := Vector2(at.x, at.z).distance_to(Vector2(target.x, target.z))
        if distance < nearest and absf(at.y - target.y) < 2.0:
            nearest = distance
            result = id
    if result.is_empty() and authority_active() and not aethernet_in_range().is_empty():
        result = "aethernet"
    if result.is_empty() and not authority_active() and not travel.is_empty() and aetheryte_native != Vector3.INF:
        var crystal := station_position("aetheryte")
        if Vector2(at.x, at.z).distance_to(Vector2(crystal.x, crystal.z)) < AETHERYTE_RANGE and absf(at.y - crystal.y) < 3.0:
            result = "aetheryte"
    return result

func turn_to_player(id: String, at: Vector3, delta: float) -> void:
    var actor := _turn_node(id)
    if actor == null: return
    var direction: Vector3 = at - station_position(id)
    if direction.length_squared() < 0.001: return
    actor.rotation.y = lerp_angle(actor.rotation.y, atan2(direction.x, direction.z), 1.0 - exp(-delta * 9.0))

func greet(id: String) -> void:
    if not people.has(id) or not is_instance_valid(people[id]): return
    var model: Node3D = people[id]
    if model.has_meta("animation_player_path"):
        var player := model.get_node(model.get_meta("animation_player_path")) as AnimationPlayer
        if player.has_animation("greet"):
            player.play("greet", 0.15)
            player.queue("idle")

func stream_stats() -> Dictionary:
    var entry := current()
    return entry.stream.stats if not entry.is_empty() else {}

static func _heap_push(heap: Array, item: Array) -> void:
    heap.append(item)
    var i := heap.size() - 1
    while i > 0:
        var parent_index := (i - 1) / 2
        if heap[parent_index][0] <= heap[i][0]: break
        var swap = heap[parent_index]
        heap[parent_index] = heap[i]
        heap[i] = swap
        i = parent_index

static func _heap_pop(heap: Array) -> Array:
    var top: Array = heap[0]
    var last: Array = heap.pop_back()
    if not heap.is_empty():
        heap[0] = last
        var i := 0
        while true:
            var l := 2 * i + 1
            var r := l + 1
            var m := i
            if l < heap.size() and heap[l][0] < heap[m][0]: m = l
            if r < heap.size() and heap[r][0] < heap[m][0]: m = r
            if m == i: break
            var swap = heap[m]
            heap[m] = heap[i]
            heap[i] = swap
            i = m
    return top
