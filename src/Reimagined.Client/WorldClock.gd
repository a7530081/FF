extends Node3D

# Eorzea time and the time-of-day look of a streamed original territory (w1t1, w1t2, w1f1), fair weather (ENVB owner 1).
# See docs/territory-pipeline.md, "Lighting" > "Time of day". Data: config/towns/daynight.json (tools/territory/export_daynight.py),
# the global ENVB of the territory's LVB: kind 0 GlobalLighting (sun/moon colour+intensity, ambient scale), kind 13 fog colour,
# kind 2 Cloud (colour), and the outdoor AMB probe L0 (EnvLocation with the highest sky visibility, weather slot 1).
#
# Time. One Eorzean day = 70 real minutes: 1 real second = 3600/175 = 20.571428 Eorzean seconds (docs/research-sources.md,
# "Eorzea time"; the community-documented ratio of the live game, not read from the installed data). The clock is anchored to the real
# (Unix) time like the game's, with a user offset (set_hour) and a pause; the state is static so a town and a field share one time.
#
# Driven from the keyframes by linear interpolation (a candidate: the game's own blend between keys is not documented; the
# keyframes of w1t1/w1t2/w1f1 are 1 minute apart at the 06:00 and 18:00 changes, so there it is a quick switch):
#   * directional light: radiance = sun colour x intensity + moon colour x intensity, energy = its largest channel, colour = the rest.
#     The sun/moon DIRECTION is not in the data: the hand-set direction of the host stays (list in the docs).
#   * ambient: the host's hand-set ambient colour x (AMB L0(t) / AMB L0(12:00)) per channel x ambient_light_scale. Noon is unchanged by
#     construction. The AMB normalisation is unverified; only the ratio to the probe's own noon value is used (candidate, switch ambient_follows_probe).
#   * fog colour from kind 13 (distance and density stay as the host set them).
#   * sky: the hand-set procedural sky colours x luminance(Cloud diffuse colour(t)) / luminance(at noon) (candidate, switch sky_follows_clock;
#     the env set names no sky texture per time: kind 2 gives cloud ids 0 and 2 and colours only).
#   * sun / moon DIRECTION (2026-12-05): not in the data (searched: no directional LayLight in 45 territories, AMB L1 is a fixed sky-above
#     gradient, the LVB/SGB "43200" block is a per-territory time default, see docs "Time of day"). Project choice, labelled: one
#     DirectionalLight3D follows an east-west arc, sun by day (06:00-18:00, the kind 0 hand-over keys) and moon by night, with the
#     host's hand-set pitch as the noon elevation and SUN_MIN_ELEVATION at the horizon; the light flips to the other body at the
#     hand-over key, where the data has sun and moon at the same colour and the lowest energy.
#   * hand-over: the kind 0 keys give sun and moon both at 0.1 at 05:57-06:01 and 17:57-18:03 (data, kept exactly by default).
#     `handover_blend_seconds` > 0 replaces that notch by a linear blend between the values at swap -/+ blend (project choice, off).
#   * sky horizon colours: hand-set horizon x (Cloud diffuse colour(t) / its noon value) per channel (candidate), top x its luminance.
#   * kind 9 ToneMapping `adapted_luminance_w` (0.18 night / 0.30 twilight / 0.40 day in every cycling ENVB) as exposure w(t)/w(day):
#     candidate, off by default (`exposure_follows_kind9`); the evidence is in the docs.
# Lights: lamps are not driven by hours (the data has no lamp switch: see the docs); the clock only hands the time to TerritoryLights.
#
# Debug / convenience (private single-player build): F6 pause or resume, F7 hour - 1, F8 hour + 1 (a label shows the time for 3 s).
# Command line `--hour=H` (or env REIMAGINED_HOUR) sets the hour and pauses.

const SECONDS_PER_DAY := 86400.0
const EORZEA_RATE := 3600.0 / 175.0      # Eorzean seconds per real second (70 real minutes per Eorzean day)
const DATA_PATH := "config/towns/daynight.json"
const UPDATE_STEP := 5.0                  # Eorzean seconds between look updates (0.25 real s)

static var offset_seconds := 0.0
static var paused := false
static var frozen_seconds := 43200.0
static var _initialised := false
static var _active: Node = null           # the clock that currently owns the shared light / environment
static var _data_cache := {}
static var handover_blend_seconds := 0.0     # project choice, 0 = the data's own notch
static var sun_path := true                  # project-choice arc (see header); false keeps the host's fixed direction
static var exposure_follows_kind9 := false   # candidate
const SUN_MIN_ELEVATION := 6.0               # degrees at the horizon keys (project choice)
const SUN_ARC_YAW := 90.0                    # degrees either side of the host's azimuth at 06:00 / 18:00 (project choice)
const DAY_START := 21600.0
const DAY_END := 64800.0

var bg := ""
var environment: Environment
var sun: DirectionalLight3D
var lights = null                         # TerritoryLights node of the stream (optional)
var town_source: Node = null              # a TerritoryTown: the clock then follows its current territory (bg, data, lights node)
var project_root := ""
var ambient_follows_probe := true
var sky_follows_clock := true
var fog_follows_clock := true
var data: Dictionary = {}
var _base := {}
var _last_applied := -1.0e9
var _label: Label
var _label_time := 0.0
var applied := {}                         # last applied values (checks read this)

# ---- time ---------------------------------------------------------------------------------------------------------------
static func _init_time() -> void:
	if _initialised: return
	_initialised = true
	var real := Time.get_unix_time_from_system() * EORZEA_RATE
	offset_seconds = 0.0
	frozen_seconds = fmod(real, SECONDS_PER_DAY)
	var hour_arg := OS.get_environment("REIMAGINED_HOUR")
	for arg in OS.get_cmdline_user_args():
		if str(arg).begins_with("--hour="): hour_arg = str(arg).get_slice("=", 1)
	if hour_arg != "": set_hour(float(hour_arg), true)

static func now_seconds() -> float:
	_init_time()
	if paused: return frozen_seconds
	return fposmod(Time.get_unix_time_from_system() * EORZEA_RATE + offset_seconds, SECONDS_PER_DAY)

static func set_seconds(seconds: float, pause: bool = false) -> void:
	_init_time()
	seconds = fposmod(seconds, SECONDS_PER_DAY)
	offset_seconds = seconds - fmod(Time.get_unix_time_from_system() * EORZEA_RATE, SECONDS_PER_DAY)
	frozen_seconds = seconds
	if pause: paused = true

static func set_hour(hour: float, pause: bool = false) -> void:
	set_seconds(hour * 3600.0, pause)

static func set_paused(value: bool) -> void:
	_init_time()
	if value and not paused: frozen_seconds = now_seconds()
	elif not value and paused: set_seconds(frozen_seconds)
	paused = value

static func format_time(seconds: float) -> String:
	var minutes := int(seconds / 60.0)
	return "%02d:%02d" % [(minutes / 60) % 24, minutes % 60]

# ---- data ---------------------------------------------------------------------------------------------------------------
static func load_data(project_root: String, bg_name: String) -> Dictionary:
	if not _data_cache.has(project_root):
		var path := project_root.path_join(DATA_PATH)
		var parsed = JSON.parse_string(FileAccess.get_file_as_string(path)) if FileAccess.file_exists(path) else null
		_data_cache[project_root] = parsed if parsed is Dictionary else {}
	return _data_cache[project_root].get(bg_name, {})

# Linear interpolation of a keyframe list ({"t": seconds, ...}) around the 24 h cycle; `getter` returns a PackedFloat32Array/Array of floats.
static func sample(frames: Array, t: float, getter: Callable) -> Array:
	var count := frames.size()
	if count == 0: return []
	var previous: Dictionary = frames[count - 1]
	var previous_t := float(previous.t) - SECONDS_PER_DAY
	var following: Dictionary = frames[0]
	var following_t := float(following.t) + SECONDS_PER_DAY
	for i in count:
		var ft := float(frames[i].t)
		if ft <= t:
			previous = frames[i]
			previous_t = ft
			following = frames[(i + 1) % count]
			following_t = float(following.t) + (SECONDS_PER_DAY if i + 1 >= count else 0.0)
	var a: Array = getter.call(previous)
	var b: Array = getter.call(following)
	var span := following_t - previous_t
	var w := 0.0 if span <= 0.0 else clampf((t - previous_t) / span, 0.0, 1.0)
	var result := []
	for k in a.size():
		result.append(lerpf(float(a[k]), float(b[k]), w))
	return result

static func _radiance(frame: Dictionary) -> Array:
	var sun_c: Array = frame.sun.rgba
	var moon_c: Array = frame.moon.rgba
	var si := float(frame.sun.intensity) / 255.0
	var mi := float(frame.moon.intensity) / 255.0
	return [float(sun_c[0]) * si + float(moon_c[0]) * mi, float(sun_c[1]) * si + float(moon_c[1]) * mi, float(sun_c[2]) * si + float(moon_c[2]) * mi, float(frame.ambientScale)]

static func _fog(frame: Dictionary) -> Array:
	return [float(frame.rgba[0]), float(frame.rgba[1]), float(frame.rgba[2]), float(frame.intensity)]

static func _cloud_luma(frame: Dictionary) -> Array:
	var c: Array = frame.diffuse
	return [0.2126 * float(c[0]) + 0.7152 * float(c[1]) + 0.0722 * float(c[2])]

static func _l0(frame: Dictionary) -> Array:
	return frame.l0

# State of the look at an Eorzean time (pure data function; checks call it).
static func look_for(d: Dictionary, t: float) -> Dictionary:
	var result := {}
	var rad := sample(d.lighting, t, func(f): return _radiance(f))
	var blend := handover_blend_seconds
	if blend > 0.0:
		for swap in [DAY_START, DAY_END]:
			if absf(t - swap) < blend:
				var ra := sample(d.lighting, swap - blend, func(f): return _radiance(f))
				var rb := sample(d.lighting, swap + blend, func(f): return _radiance(f))
				var w: float = (t - (swap - blend)) / (2.0 * blend)
				rad = [lerpf(ra[0], rb[0], w), lerpf(ra[1], rb[1], w), lerpf(ra[2], rb[2], w), lerpf(ra[3], rb[3], w)]
	var is_day := t >= DAY_START and t < DAY_END
	result["isDay"] = is_day
	result["arcPhase"] = (t - DAY_START) / 43200.0 if is_day else fposmod(t - DAY_END, SECONDS_PER_DAY) / 43200.0
	var peak := maxf(rad[0], maxf(rad[1], rad[2]))
	result["sunEnergy"] = peak
	result["sunColor"] = Color(rad[0] / peak, rad[1] / peak, rad[2] / peak) if peak > 0.0 else Color.WHITE
	result["ambientScale"] = rad[3]
	if d.has("fog"):
		var fog := sample(d.fog, t, func(f): return _fog(f))
		result["fogColor"] = Color8(int(round(fog[0])), int(round(fog[1])), int(round(fog[2])))
		result["fogEnergy"] = fog[3]
	if d.has("cloud") and not (d.cloud as Array).is_empty() and (d.cloud[0] as Dictionary).has("diffuse"):
		var now := float(sample(d.cloud, t, func(f): return _cloud_luma(f))[0])
		var noon := float(sample(d.cloud, 43200.0, func(f): return _cloud_luma(f))[0])
		result["skyFactor"] = clampf(now / maxf(noon, 1.0), 0.0, 1.0)
		var cn := sample(d.cloud, t, func(f): return [float(f.diffuse[0]), float(f.diffuse[1]), float(f.diffuse[2])])
		var cd := sample(d.cloud, 43200.0, func(f): return [float(f.diffuse[0]), float(f.diffuse[1]), float(f.diffuse[2])])
		result["skyHorizonTint"] = Color(clampf(cn[0] / maxf(cd[0], 1.0), 0.0, 1.2), clampf(cn[1] / maxf(cd[1], 1.0), 0.0, 1.2), clampf(cn[2] / maxf(cd[2], 1.0), 0.0, 1.2))
	if d.has("tonemap") and not (d.tonemap as Array).is_empty():
		var wmax := 0.0
		for f in d.tonemap: wmax = maxf(wmax, float(f.w))
		result["exposure"] = float(sample(d.tonemap, t, func(f): return [float(f.w)])[0]) / maxf(wmax, 1e-6)
	if d.has("ambient"):
		var frames: Array = d.ambient.frames
		var now_l: Array = sample(frames, t, func(f): return _l0(f))
		var noon_l: Array = sample(frames, 43200.0, func(f): return _l0(f))
		result["ambientRatio"] = Vector3(now_l[0] / maxf(noon_l[0], 1e-6), now_l[1] / maxf(noon_l[1], 1e-6), now_l[2] / maxf(noon_l[2], 1e-6))
	return result

# ---- binding ------------------------------------------------------------------------------------------------------------
# Create the clock under `host` and take over the sun / environment of the current page. Returns null without data for `bg_name`.
# `lights` is the stream's TerritoryLights node when there is one (it gets time_seconds each update).
static func attach(host: Node, env: Environment, sun_light: DirectionalLight3D, project_root: String, bg_name: String, light_node = null) -> Node3D:
	var d := load_data(project_root, bg_name)
	if d.is_empty() or env == null or sun_light == null: return null
	var existing := host.get_node_or_null("WorldClock")
	if existing != null:
		existing.free()
	var node: Node3D = load("res://WorldClock.gd").new()
	node.name = "WorldClock"
	node.bg = bg_name
	node.data = d
	node.environment = env
	node.sun = sun_light
	node.lights = light_node
	host.add_child(node)
	node._take_over()
	return node

# Town path: the clock follows the TerritoryTown's current territory (w1t1 / w1t2, both in one TerritoryTown).
static func attach_town(town: Node, env: Environment, sun_light: DirectionalLight3D, root_dir: String) -> Node3D:
	var node: Node3D = null
	var existing := town.get_node_or_null("WorldClock")
	if existing != null:
		existing.free()
	node = load("res://WorldClock.gd").new()
	node.name = "WorldClock"
	node.town_source = town
	node.project_root = root_dir
	node.environment = env
	node.sun = sun_light
	town.add_child(node)
	node._follow_town()
	if node.data.is_empty():
		node.free()
		return null
	node._take_over()
	return node

# Re-resolve bg / data / lights node of the town's current territory.
func _follow_town() -> void:
	if town_source == null: return
	var entry: Dictionary = town_source.current()
	var bg_name := str(entry.get("bg", ""))
	if bg_name == "" or bg_name == bg: return
	var d := load_data(project_root, bg_name)
	if d.is_empty(): return
	bg = bg_name
	data = d
	var stream = entry.get("stream")
	lights = stream.get_node_or_null("TerritoryLights") if stream != null else null
	_last_applied = -1.0e9

func _take_over() -> void:
	_init_time()
	if _active != null and _active != self and is_instance_valid(_active):
		_active._release()
	_active = self
	# Hand-set base values, kept in metadata so a re-bind never captures an already modified value.
	if not environment.has_meta("worldclock_base"):
		environment.set_meta("worldclock_base", {"ambient": environment.ambient_light_color, "ambientEnergy": environment.ambient_light_energy, "exposure": environment.tonemap_exposure})
	_base = environment.get_meta("worldclock_base")
	if not sun.has_meta("worldclock_base_color"):
		sun.set_meta("worldclock_base_color", sun.light_color)
		sun.set_meta("worldclock_base_rotation", sun.rotation_degrees)
		sun.set_meta("worldclock_base_energy", sun.light_energy)
	if environment.sky != null and environment.sky.sky_material is ProceduralSkyMaterial:
		var material: ProceduralSkyMaterial = environment.sky.sky_material
		if not material.has_meta("worldclock_base"):
			material.set_meta("worldclock_base", [material.sky_top_color, material.sky_horizon_color, material.ground_horizon_color, material.ground_bottom_color])
	apply(now_seconds())

func _release() -> void:
	if _active != self: return
	_active = null
	if environment != null:
		if environment.has_meta("worldclock_base"):
			var b: Dictionary = environment.get_meta("worldclock_base")
			environment.ambient_light_color = b.ambient
			environment.ambient_light_energy = b.ambientEnergy
			environment.tonemap_exposure = b.get("exposure", 1.0)
		_set_sky(1.0)
	if sun != null and sun.has_meta("worldclock_base_color"):
		sun.light_color = sun.get_meta("worldclock_base_color")
		sun.rotation_degrees = sun.get_meta("worldclock_base_rotation")
		sun.light_energy = sun.get_meta("worldclock_base_energy")

func _exit_tree() -> void:
	_release()

func _set_sky(factor: float, horizon: Color = Color(1, 1, 1, 1)) -> void:
	if environment == null or environment.sky == null or not environment.sky.sky_material is ProceduralSkyMaterial: return
	var material: ProceduralSkyMaterial = environment.sky.sky_material
	if not material.has_meta("worldclock_base"): return
	var b: Array = material.get_meta("worldclock_base")
	material.sky_top_color = (b[0] as Color) * Color(factor, factor, factor, 1.0)
	material.sky_horizon_color = (b[1] as Color) * Color(horizon.r, horizon.g, horizon.b, 1.0)
	material.ground_horizon_color = (b[2] as Color) * Color(horizon.r, horizon.g, horizon.b, 1.0)
	material.ground_bottom_color = (b[3] as Color) * Color(factor, factor, factor, 1.0)

# Apply the look of Eorzean time `t` to the bound sun / environment.
func apply(t: float) -> void:
	_last_applied = t
	var look := look_for(data, t)
	sun.light_color = look.sunColor
	sun.light_energy = look.sunEnergy
	applied = {"t": t, "sunEnergy": look.sunEnergy, "sunColor": look.sunColor, "isDay": look.isDay}
	if sun_path and sun.has_meta("worldclock_base_rotation"):
		var base_rot: Vector3 = sun.get_meta("worldclock_base_rotation")
		var peak_elevation := maxf(-base_rot.x, SUN_MIN_ELEVATION + 5.0)
		var phase: float = look.arcPhase
		var elevation := SUN_MIN_ELEVATION + (peak_elevation - SUN_MIN_ELEVATION) * sin(PI * phase)
		var yaw := base_rot.y + SUN_ARC_YAW * (2.0 * phase - 1.0)
		sun.rotation_degrees = Vector3(-elevation, yaw, 0.0)
		applied["elevation"] = elevation
		applied["yaw"] = yaw
	if exposure_follows_kind9 and look.has("exposure"):
		environment.tonemap_exposure = float(_base.get("exposure", 1.0)) * look.exposure
		applied["exposure"] = look.exposure
	if ambient_follows_probe and look.has("ambientRatio"):
		var r: Vector3 = look.ambientRatio
		var base: Color = _base.ambient
		environment.ambient_light_color = Color(clampf(base.r * r.x, 0.0, 1.0), clampf(base.g * r.y, 0.0, 1.0), clampf(base.b * r.z, 0.0, 1.0))
		environment.ambient_light_energy = float(_base.ambientEnergy) * float(look.ambientScale)
		applied["ambient"] = environment.ambient_light_color
	if fog_follows_clock and look.has("fogColor") and environment.fog_enabled:
		environment.fog_light_color = look.fogColor
		environment.fog_light_energy = look.fogEnergy
		applied["fog"] = look.fogColor
	if sky_follows_clock and look.has("skyFactor"):
		_set_sky(look.skyFactor, look.get("skyHorizonTint", Color(look.skyFactor, look.skyFactor, look.skyFactor)))
		applied["skyFactor"] = look.skyFactor
	if lights != null and is_instance_valid(lights):
		lights.time_seconds = t

func _process(delta: float) -> void:
	if _active == null and is_visible_in_tree() and not data.is_empty():
		_take_over()   # shown again after a release (the host page was left and re-entered)
	if _active != self: return
	if town_source != null: _follow_town()
	if not is_visible_in_tree():
		_release()
		return
	var t := now_seconds()
	if absf(t - _last_applied) >= UPDATE_STEP or t < _last_applied:
		apply(t)
	if _label != null and _label.visible:
		_label_time -= delta
		if _label_time <= 0.0: _label.visible = false

func _unhandled_key_input(event: InputEvent) -> void:
	if _active != self or not event is InputEventKey or not event.pressed or event.echo: return
	var key: int = event.physical_keycode
	if key == KEY_F6: set_paused(not paused)
	elif key == KEY_F7: set_hour(floor(now_seconds() / 3600.0) - 1.0, paused)
	elif key == KEY_F8: set_hour(floor(now_seconds() / 3600.0) + 1.0, paused)
	else: return
	apply(now_seconds())
	_show_label()

func _show_label() -> void:
	if _label == null:
		var layer := CanvasLayer.new()
		layer.layer = 90
		add_child(layer)
		_label = Label.new()
		_label.position = Vector2(16, 12)
		_label.add_theme_color_override("font_outline_color", Color.BLACK)
		_label.add_theme_constant_override("outline_size", 4)
		layer.add_child(_label)
	_label.text = "Eorzea %s%s   (F6 pause, F7/F8 hour -/+)" % [format_time(now_seconds()), "  [paused]" if paused else ""]
	_label.visible = true
	_label_time = 3.0
