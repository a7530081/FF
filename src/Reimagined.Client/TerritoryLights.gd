extends Node3D

# Local lights of a streamed original territory, from the game's own LayLight instances
# (state/conversion-cache/territories/<bg>/lighting/lights.json, tools/territory/export_lights.py).
# See docs/territory-pipeline.md, "Lighting".
#
# Parent: the territory's TerritoryStream node, so light positions are in native coordinates (the stream sits at
# -origin) and follow the stream's visibility. Nothing in TerritoryStream.gd is edited: this node watches
# stream.loaded_cells() once per frame, registers the lights of cells that are attached and forgets those of cells
# that were unloaded (data only, no node per light).
#
# Budget (Godot 4.7.2 gl_compatibility, probed with tests/client/LightLimitProbe.gd):
#   * each mesh / MultiMesh is lit by at most rendering/limits/opengl/max_lights_per_object = 8 omni and 8 spot lights,
#     and WHICH 8 of the overlapping ones is arbitrary (not the nearest); at most max_renderable_lights = 32 lights are
#     processed per frame. A cell-wide MultiMesh therefore cannot be lit correctly by more than 8+8 lights.
#   * so a fixed pool of POOL_OMNI + POOL_SPOT real lights exists. Every refresh the best candidates replace pool
#     members: only lights that share an EnvSet volume with the focus point (interior rule of the exporter) and whose
#     range reaches the focus; ranked by the light's estimated contribution at the focus. All pool lights then fit
#     into every object's limit, and the total stays at 16 of 32. Shadows stay off for all of them (the source flag
#     is kept in meta "source_shadow_enabled"; 12 shadowed lights cost 13.2 ms in the Toto-Rak measurement).
#   * outdoors (focus inside no volume) the pool is empty, so exterior frames are unchanged.
#
# Conversion (same as NativeEnvironment.add_local_lights, which the dungeon view uses): light_color = Color8(rgb bytes),
# energy = Intensity, range = sqrt(Intensity / 0.01) * RangeRate as a labelled candidate cut-off (the data has no
# radius), omni/spot attenuation exponent = Attenuation, spot half-angle = ConeDegree / 2. Differences, on purpose:
# the beam direction is the native +Z axis (224 of 236 Ul'dah spot lights point their +Z down), which is Godot's -Z
# after a half turn about Y. Line (type 5) and plane (4) lights are not drawn.

const POOL_OMNI := 8
const POOL_SPOT := 8
const REFRESH_SECONDS := 0.2
const HYSTERESIS := 1.25        # an active light keeps its slot unless a challenger is 25 % stronger
const RAMP_SECONDS := 0.3
const FOCUS_AHEAD := 4.0        # focus = camera position + 4 m along its view direction (or focus_override)
const CUTOFF_IRRADIANCE := 0.01
# How the data's Attenuation (2 or 3) and Intensity become a Godot curve. The data fixes neither the curve nor a radius (the
# LayLight struct has only LightType, Attenuation, RangeRate, cone fields, colour+intensity); all three are readings:
#   "godot-decay"  Attenuation = Godot's inverse-power decay exponent (what NativeEnvironment does for the dungeon). Measured in
#                  the Quicksand: +0.001 mean luma, the lights are invisible.
#   "normalised"   Attenuation = exponent of pow(1 - d/R, a), fitted to Godot's window at the half-power distance (R' = 0.40 R
#                  for a = 2). Measured: 1-2 lights reach the focus, +0.000 mean luma.
#   "window"       decay 0 over the candidate radius R (constant energy, Godot's smooth edge). The default: the game's own interior
#                  ambient is ~0 (AMB L0 = 0.013, 0.008, 0.003 at the Quicksand) and the sun is blocked, so the local lights
#                  must carry the room; this is the reading under which they do. Still a candidate, not parity.
static var attenuation_mode := "window"   # "window" (default) | "normalised" | "godot-decay"; see the header and docs "Lighting"

# Territories whose lights the client draws. f1r1 (Toto-Rak) keeps NativeEnvironment's own 16 lights.
const CLIENT_TERRITORIES := ["w1t1", "w1t2", "w1f1"]

var stream: Node3D
var bg := ""
var enabled := true
var include_exterior := true    # lights outside every volume (street lamps): the data has no lamp switch, so they are on at all hours (docs "Time of day")
var focus_override := Vector3.INF   # native coordinates, set by a caller that knows the player position
var weather_id := 1             # ENVB owner id / weather; data path only, time of day and weather are not driven yet
var time_seconds := 43200.0

var _lights: Array = []
var _volumes: Array = []
var _by_cell := {}              # "ix,iz" -> Array of light indices
var _loaded := {}               # "ix,iz" -> true
var _candidates: Array = []     # light indices of loaded cells
var _omni_pool: Array = []
var _spot_pool: Array = []
var _timer := REFRESH_SECONDS
var _last_cells_signature := ""
var stats := {"lightsInSidecar": 0, "loadedCells": 0, "candidatesLoaded": 0, "focusVolumes": 0, "interiorCandidates": 0,
	"inRange": 0, "drawnOmni": 0, "drawnSpot": 0, "notDrawnInRange": 0, "maxInRange": 0, "maxCandidatesPerCell": 0,
	"skippedTypes": 0, "refreshes": 0, "refreshUsec": 0, "maxRefreshUsec": 0, "focusNative": Vector3.ZERO}

static func sidecar_path(project_root: String, bg_name: String) -> String:
	return project_root.path_join("state/conversion-cache/territories").path_join(bg_name).path_join("lighting/lights.json")

# Attach to a stream, or return null when the territory is not in CLIENT_TERRITORIES or has no sidecar.
static func attach(stream_node: Node3D, project_root: String, bg_name: String) -> Node3D:
	if bg_name not in CLIENT_TERRITORIES or not FileAccess.file_exists(sidecar_path(project_root, bg_name)):
		return null
	var node: Node3D = load("res://TerritoryLights.gd").new()
	node.name = "TerritoryLights"
	if not node.open(stream_node, project_root, bg_name):
		node.free()
		return null
	stream_node.add_child(node)
	return node

func open(stream_node: Node3D, project_root: String, bg_name: String) -> bool:
	var parsed = JSON.parse_string(FileAccess.get_file_as_string(sidecar_path(project_root, bg_name)))
	if not parsed is Dictionary:
		return false
	stream = stream_node
	bg = bg_name
	_volumes = parsed.get("volumes", [])
	for volume in _volumes:
		var inv = volume.get("inverse")
		volume["_inv"] = PackedFloat64Array(inv) if inv is Array and inv.size() == 16 else PackedFloat64Array()
	var source: Array = parsed.get("lights", [])
	var skipped := 0
	for record in source:
		if not (record.gatedOff as Array).is_empty():
			continue
		if int(record.type) not in [2, 3]:
			skipped += 1
			continue
		var index := _lights.size()
		record["_pos"] = Vector3(record.pos[0], record.pos[1], record.pos[2])
		record["_range"] = _drawn_range(record)
		_lights.append(record)
		var key := "%d,%d" % [int(record.cell[0]), int(record.cell[1])]
		if not _by_cell.has(key): _by_cell[key] = []
		_by_cell[key].append(index)
	stats.lightsInSidecar = _lights.size()
	stats.skippedTypes = skipped
	for i in POOL_OMNI: _omni_pool.append(_make_light(true))
	for i in POOL_SPOT: _spot_pool.append(_make_light(false))
	return true

func _make_light(omni: bool) -> Light3D:
	var light: Light3D = OmniLight3D.new() if omni else SpotLight3D.new()
	light.visible = false
	light.shadow_enabled = false
	light.light_energy = 0.0
	light.set_meta("slot_index", -1)
	add_child(light)
	return light

# Candidate cut-off radius (labelled, the data carries none): inverse-square energy reaching CUTOFF_IRRADIANCE.
static func _range_of(record: Dictionary) -> float:
	return maxf(sqrt(maxf(float(record.intensity), 0.0) / CUTOFF_IRRADIANCE) * float(record.rangeRate), 0.01)

# Radius handed to Godot. "normalised": Godot's curve (1 - (d/R')^4)^2 with decay 0 matched to pow(1 - d/R, a) at the half-power
# distance, R' = R * (1 - 0.5^(1/a)) / 0.736 (a = Attenuation). A fit, not data.
static func _drawn_range(record: Dictionary) -> float:
	var radius := _range_of(record)
	if attenuation_mode == "normalised":
		radius *= (1.0 - pow(0.5, 1.0 / maxf(float(record.attenuation), 0.5))) / 0.736
	return radius

# Godot light parameters of a record (static so a check can compare them with NativeEnvironment.add_local_lights).
static func configure(light: Light3D, record: Dictionary) -> void:
	light.light_color = Color8(int(record.rgb[0]), int(record.rgb[1]), int(record.rgb[2]))
	light.light_energy = float(record.intensity)
	light.light_specular = 1.0 if bool(record.specular) else 0.0
	var radius := _drawn_range(record)
	var decay := float(record.attenuation) if attenuation_mode == "godot-decay" else 0.0
	if light is OmniLight3D:
		light.omni_range = radius
		light.omni_attenuation = decay
	else:
		light.spot_range = radius
		light.spot_attenuation = decay
		light.spot_angle = clampf(float(record.coneDegree) * 0.5, 0.1, 89.0)
		light.spot_angle_attenuation = float(record.coneCoefficient)
	var b: Array = record.basis
	var basis := Basis(Vector3(b[0], b[1], b[2]), Vector3(b[3], b[4], b[5]), Vector3(b[6], b[7], b[8])).orthonormalized()
	if light is SpotLight3D:
		basis = basis * Basis(Vector3.UP, PI)   # native beam axis +Z -> Godot -Z
	light.transform = Transform3D(basis, Vector3(record.pos[0], record.pos[1], record.pos[2]))
	light.set_meta("source_shadow_enabled", bool(record.bgShadow))
	light.set_meta("source_id", record.id)

func _inside(volume: Dictionary, p: Vector3) -> bool:
	var inv: PackedFloat64Array = volume._inv
	if inv.size() != 16: return false
	var x := p.x * inv[0] + p.y * inv[4] + p.z * inv[8] + inv[12]
	var y := p.x * inv[1] + p.y * inv[5] + p.z * inv[9] + inv[13]
	var z := p.x * inv[2] + p.y * inv[6] + p.z * inv[10] + inv[14]
	match int(volume.shape):
		2: return absf(x) <= 1.0 and absf(y) <= 1.0 and absf(z) <= 1.0
		3: return x * x + z * z <= 1.0 and absf(y) <= 1.0
		_: return x * x + y * y + z * z <= 1.0

func focus_volumes(p: Vector3) -> Array:
	var result := []
	for i in _volumes.size():
		if not bool(_volumes[i].seasonal) and _inside(_volumes[i], p):
			result.append(i)
	return result

func _process(delta: float) -> void:
	if stream == null: return
	# Cell hook: registered lights follow the stream's attached cells.
	var cells: Array = stream.loaded_cells()
	cells.sort()
	var signature := ",".join(PackedStringArray(cells.map(func(k): return str(k))))
	if signature != _last_cells_signature:
		_last_cells_signature = signature
		_loaded.clear()
		_candidates.clear()
		var biggest := 0
		for key in cells:
			if _by_cell.has(key):
				_loaded[key] = true
				_candidates.append_array(_by_cell[key])
				biggest = maxi(biggest, (_by_cell[key] as Array).size())
		stats.loadedCells = cells.size()
		stats.candidatesLoaded = _candidates.size()
		stats.maxCandidatesPerCell = maxi(int(stats.maxCandidatesPerCell), biggest)
		_timer = REFRESH_SECONDS
	# Ramp of freshly assigned lights.
	for light in _omni_pool + _spot_pool:
		if light.visible and light.has_meta("ramp"):
			var ramp := minf(float(light.get_meta("ramp")) + delta / RAMP_SECONDS, 1.0)
			light.set_meta("ramp", ramp)
			light.light_energy = float(light.get_meta("target_energy")) * ramp
			if ramp >= 1.0: light.remove_meta("ramp")
	_timer += delta
	if _timer >= REFRESH_SECONDS:
		_timer = 0.0
		refresh()

func _focus() -> Vector3:
	if focus_override != Vector3.INF:
		return focus_override
	var camera := get_viewport().get_camera_3d() if is_inside_tree() else null
	if camera == null:
		return Vector3.INF
	var world := camera.global_position - camera.global_transform.basis.z * -FOCUS_AHEAD
	return stream.to_local(world) if stream != null else world

# Choose the pool members for the current focus. Callable directly (checks call it after placing the camera).
func refresh() -> void:
	var started := Time.get_ticks_usec()
	var focus := _focus()
	stats.focusNative = focus
	if not enabled or focus == Vector3.INF:
		_assign([], [])
		return
	var volumes := focus_volumes(focus)
	stats.focusVolumes = volumes.size()
	var omni_scored := []
	var spot_scored := []
	var in_range := 0
	var interior := 0
	for index in _candidates:
		var record: Dictionary = _lights[index]
		var is_interior := bool(record.interior)
		if is_interior:
			interior += 1
			var shared := false
			for v in record.volumes:
				if int(v) in volumes:
					shared = true
					break
			if not shared: continue
		elif not include_exterior or not volumes.is_empty():
			continue   # exterior lights only while the focus is outdoors (they must not take interior slots)
		var distance: float = (record._pos as Vector3).distance_to(focus)
		var radius: float = record._range
		if distance >= radius: continue
		in_range += 1
		var contribution := float(record.intensity) * (pow(1.0 - pow(distance / radius, 4.0), 2.0) if attenuation_mode != "godot-decay" else pow(1.0 - distance / radius, 2.0) / maxf(distance * distance, 0.25))
		var current := _is_active(index)
		var item := {"index": index, "score": contribution * (HYSTERESIS if current else 1.0)}
		if int(record.type) == 2: omni_scored.append(item)
		else: spot_scored.append(item)
	omni_scored.sort_custom(func(a, b): return a.score > b.score)
	spot_scored.sort_custom(func(a, b): return a.score > b.score)
	stats.interiorCandidates = interior
	stats.inRange = in_range
	stats.maxInRange = maxi(int(stats.maxInRange), in_range)
	_assign(omni_scored.slice(0, POOL_OMNI), spot_scored.slice(0, POOL_SPOT))
	stats.notDrawnInRange = in_range - int(stats.drawnOmni) - int(stats.drawnSpot)
	stats.refreshes += 1
	var elapsed := Time.get_ticks_usec() - started
	stats.refreshUsec = elapsed
	stats.maxRefreshUsec = maxi(int(stats.maxRefreshUsec), elapsed)

func _is_active(index: int) -> bool:
	for light in _omni_pool:
		if light.visible and int(light.get_meta("slot_index")) == index: return true
	for light in _spot_pool:
		if light.visible and int(light.get_meta("slot_index")) == index: return true
	return false

func _assign(omni_items: Array, spot_items: Array) -> void:
	stats.drawnOmni = _fill(_omni_pool, omni_items)
	stats.drawnSpot = _fill(_spot_pool, spot_items)

func _fill(pool: Array, items: Array) -> int:
	var wanted := {}
	for item in items: wanted[int(item.index)] = true
	# Keep lights that are still wanted; free the others.
	var free := []
	var kept := {}
	for light in pool:
		var index := int(light.get_meta("slot_index"))
		if light.visible and wanted.has(index):
			kept[index] = true
		else:
			if light.visible:
				light.visible = false
				light.set_meta("slot_index", -1)
			free.append(light)
	for item in items:
		var index := int(item.index)
		if kept.has(index) or free.is_empty(): continue
		var light: Light3D = free.pop_back()
		configure(light, _lights[index])
		light.set_meta("slot_index", index)
		light.set_meta("target_energy", float(_lights[index].intensity))
		light.set_meta("ramp", 0.0)
		light.light_energy = 0.0
		light.visible = true
	return items.size()

# Debug helper for the evidence check: a description of the pool.
func drawn() -> Array:
	var rows := []
	for light in _omni_pool + _spot_pool:
		if light.visible:
			rows.append({"id": str(light.get_meta("source_id")), "kind": "omni" if light is OmniLight3D else "spot",
				"energy": light.get_meta("target_energy"), "range": light.omni_range if light is OmniLight3D else light.spot_range,
				"at": light.position, "global": light.global_position, "now": light.light_energy, "inTree": light.is_visible_in_tree(), "color": light.light_color})
	return rows

# Fair-weather noon sun from the game's ENVB record (config/towns/daylight.json, recovered by tools/engine_route/town_daylight.py from
# the territory's genv_*.envb, owner/weather 1 = clear skies, keys bracketing 43200 s identical). Applies the sunlight colour (bytes,
# decoded once by the engine, see the colour probe) and intensity as the DirectionalLight3D energy, as FieldExploration.gd already does
# for the fields. Not applied, and why: the ambient. Only the AMB spherical-harmonic probes (EnvLocation) carry ambient, the town
# has two, both interior (L0 0.013..), and the outdoor ambient has no verified source; the hand-set ambient stays. The sun direction
# stays hand-set (the ENVB lighting record has no direction). Returns a description of what was applied.
static func apply_environment(_environment: Environment, sun: DirectionalLight3D, daylight_path: String, key: String, apply_colour: bool = true) -> String:
	if not FileAccess.file_exists(daylight_path):
		return "environment from data: file missing, hand-set values kept"
	var records = JSON.parse_string(FileAccess.get_file_as_string(daylight_path))
	if not records is Dictionary or not records.has(key):
		return "environment from data: no record for " + key + ", hand-set values kept"
	var light: Dictionary = records[key].sun.sunlight
	if apply_colour:
		sun.light_color = Color8(int(light.rgba[0]), int(light.rgba[1]), int(light.rgba[2]))
	sun.light_energy = float(light.intensity)
	return "sun from %s: %s x %s; ambient and sun direction hand-set (no verified source)" % [daylight_path.get_file(), ("Color8(" + str(light.rgba.slice(0, 3)) + ")") if apply_colour else "colour NOT applied (shared light, nothing resets it)", str(light.intensity)]
