extends SceneTree

# Colour-convention and client-path check for the BG material variants (docs/territory-pipeline.md,
# "BG material variants", "Colour convention"). Needs a rendered window; no game server.
#   Godot --path src/Reimagined.Client --script <abs>/tests/client/BgColourConventionCheck.gd -- <mode> <scene>
#   mode  probe   flat quads with real source textures under the scene's lights (w1t1 / w1f1): plain vs
#                 squared albedo vs the StandardMaterial3D fallback, against the value the engine should show.
#         today   the unmodified TerritoryStream.gd (only valid before the NativeBgMaterial routing; refuses after).
#         plain   TerritoryStream.gd as it is now (NativeBgMaterial routing, albedo not squared).
#         square  same, with the variant shaders' albedo squared by a code replace here (comparison only).
#   scene w1t1 (Steps of Nald arrival, town lights as Main.gd), w1f1 (Ul'dah gate, field-daylight 140 as
#         FieldExploration.gd), f1r1 (Toto-Rak first room, NativeEnvironment.configure as Main.gd's dungeon view).
# Writes evidence/territories/bg-variants/colour/<scene>/<mode>-<view>.png and <mode>.json (frame statistics,
# material outcomes, memory, largest per-frame attach and frame time while streaming). One scene per process,
# so texture memory is not shared between runs. Engineering/rendered check only; no parity claim.

const NBM = preload("res://NativeBgMaterial.gd")

var project_root := ""
var camera: Camera3D
var sun: DirectionalLight3D
var focus := Vector3.ZERO
var views := {
	# w1t1 focus: the arrival PopRange 3693863 (TerritoryTown SPAWN_POP_RANGE); "spawn" is Main.gd's town camera
	# (camera_offset 1.5, 3.8, 6.4 looking at TOWN_LOOK), as in evidence/territories/w1t1/cl-town-1/spawn.png.
	"w1t1": {"spawn": [Vector3(1.5, 3.8, 6.4), Vector3(0, 0.82, -1.65)], "plaza": [Vector3(0, 22, 26), Vector3(0, 0, -6)],
		"street": [Vector3(-4, 2.2, 4), Vector3(10, 1.5, -10)]},
	"w1f1": {"near": [Vector3(-10, 4, -10), Vector3(0, 1, 0)], "ground": [Vector3(6, 2.5, 6), Vector3(-6, 0, -12)],
		"wide": [Vector3(0, 45, 45), Vector3(0, 0, 0)]},
	"f1r1": {"near": [Vector3(9, 4, 9), Vector3(0, 0.5, 0)], "floor": [Vector3(-6, 2.2, 3), Vector3(4, -0.5, -4)],
		"wide": [Vector3(-16, 9, 16), Vector3(6, -1, -6)]},
}
const PROBE_TEXTURES := {
	"w1t1": ["bg/ffxiv/wil_w1/twn/common/texture/w1t0_b0_stbl2_d.png", "bg/ffxiv/wil_w1/twn/common/texture/w1t0_b0_mtst1_d.png"],
	"w1f1": ["bg/ffxiv/wil_w1/fld/w1f1/texture/w1f1_t0_wall1_d.png", "bg/ffxiv/wil_w1/fld/common/texture/w1f0_a0_stvr7_d.png"],
}

func _initialize() -> void:
	call_deferred("_run")

# ------------------------------------------------------------------ scene lights (read-only mirrors)

func _base_environment() -> Environment:
	# Main.gd _setup_view.
	var settings := Environment.new()
	settings.background_mode = Environment.BG_COLOR
	settings.background_color = Color("111b2b")
	settings.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	settings.ambient_light_color = Color("bacce2")
	settings.ambient_light_energy = 0.8
	return settings

func _lights(scene_name: String) -> Dictionary:
	var settings := _base_environment()
	sun = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-35, -35, 0)
	root.add_child(sun)
	var note := ""
	if scene_name == "w1t1":
		# Main.gd town view (lines ~925-940 / 1745-1758).
		var sky := Sky.new()
		var sky_material := ProceduralSkyMaterial.new()
		sky_material.sky_top_color = Color("557d9a")
		sky_material.sky_horizon_color = Color("c0c6b3")
		sky_material.ground_horizon_color = Color("b1b6a2")
		sky_material.ground_bottom_color = Color("62705f")
		sky.sky_material = sky_material
		settings.sky = sky
		settings.background_mode = Environment.BG_SKY
		settings.ambient_light_color = Color("bcc5cf")
		settings.ambient_light_energy = 0.42
		load("res://NativeEnvironment.gd").configure_town_fog(settings, "uldah", project_root + "/config/towns/daylight.json")
		sun.light_energy = 0.94
		sun.shadow_enabled = true
		note = "Main.gd town view: ambient bcc5cf x0.42, sun 0.94 at (-35,-35,0), Ul'dah daylight fog"
	elif scene_name == "w1f1":
		# FieldExploration.gd, zone 140 (Western Thanalan).
		var path := project_root + "/config/travel/field-daylight.json"
		var source: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))["140"]
		var sunlight: Array = source.sun.sunlight.rgba
		sun.light_color = Color8(sunlight[0], sunlight[1], sunlight[2])
		sun.light_energy = float(source.sun.sunlight.intensity)
		sun.shadow_enabled = true
		var fog: Array = source.fog.fog_color.rgba
		var horizon := Color8(fog[0], fog[1], fog[2])
		var sky_material := ProceduralSkyMaterial.new()
		sky_material.sky_top_color = horizon.darkened(0.22)
		sky_material.sky_horizon_color = horizon
		sky_material.ground_horizon_color = horizon
		sky_material.ground_bottom_color = horizon.darkened(0.35)
		var sky := Sky.new()
		sky.sky_material = sky_material
		settings.sky = sky
		settings.background_mode = Environment.BG_SKY
		settings.ambient_light_color = horizon.lightened(0.65)
		settings.ambient_light_energy = 0.43 * float(source.sun.ambient_light_scale)
		load("res://NativeEnvironment.gd").configure_town_fog(settings, "140", path)
		note = "FieldExploration.gd zone 140: sun %s x%s, ambient horizon.lightened(0.65) x%s" % [str(sun.light_color), sun.light_energy, settings.ambient_light_energy]
	else:
		# Main.gd _set_dungeon_environment(true): source ambient + local lights, directional light off.
		var holder := Node3D.new()
		root.add_child(holder)
		var report: Dictionary = load("res://NativeEnvironment.gd").configure(settings, holder, Vector3(224, -39.29175, -144),
			project_root + "/state/conversion-cache/totorak/arena-source-environment.json")
		if report.has("error"):
			sun.light_energy = 1.8
			note = "dungeon source environment unavailable: " + str(report.error)
		else:
			sun.light_energy = 0.0
			note = "Main.gd dungeon view: NativeEnvironment.configure (ambient %s, %d local lights), directional 0" % [settings.ambient_light_energy, report.local_lights.size()]
		sun.shadow_enabled = false
	var world := WorldEnvironment.new()
	world.environment = settings
	root.add_child(world)
	camera = Camera3D.new()
	camera.far = 4000.0
	root.add_child(camera)
	camera.make_current()
	return {"lights": note}

# ------------------------------------------------------------------ measurements

static func _decode(v: float) -> float:
	return v / 12.92 if v <= 0.04045 else pow((v + 0.055) / 1.055, 2.4)

static func _encode(v: float) -> float:
	v = clampf(v, 0.0, 1.0)
	return v * 12.92 if v <= 0.0031308 else 1.055 * pow(v, 1.0 / 2.4) - 0.055

func _frame_stats(image: Image) -> Dictionary:
	var sum := Vector3.ZERO
	var sat := 0.0
	var dark := 0
	var bright := 0
	var n := 0
	for y in range(0, image.get_height(), 3):
		for x in range(0, image.get_width(), 3):
			n += 1
			var c := image.get_pixel(x, y)
			sum += Vector3(c.r, c.g, c.b)
			sat += c.s
			var luma := 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b
			if luma < 0.06: dark += 1
			if luma > 0.94: bright += 1
	sum /= n
	return {"meanRGB": [snappedf(sum.x, 0.001), snappedf(sum.y, 0.001), snappedf(sum.z, 0.001)],
		"meanLuma": snappedf(0.2126 * sum.x + 0.7152 * sum.y + 0.0722 * sum.z, 0.001),
		"meanSaturation": snappedf(sat / n, 0.001), "fractionNearBlack": snappedf(float(dark) / n, 0.001),
		"fractionNearWhite": snappedf(float(bright) / n, 0.001)}

func _shot(file: String) -> Image:
	for i in 8: await process_frame
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	image.save_png(file)
	return image

# ------------------------------------------------------------------ probe mode

func _probe(scene_name: String, out_dir: String) -> Dictionary:
	var quad := QuadMesh.new()
	quad.size = Vector2(6, 6)
	var holder := MeshInstance3D.new()
	holder.mesh = quad
	holder.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(holder)
	# Quad +Z faces the light (a DirectionalLight3D shines along its -Z).
	holder.global_transform = Transform3D(sun.global_transform.basis, Vector3(0, 500, 0))
	camera.global_position = holder.global_position + sun.global_transform.basis.z * 7.0
	camera.look_at(holder.global_position, sun.global_transform.basis.y)
	# Depth fog adds an offset that is not texture x light: off for the probe only (scene frames keep it).
	for world in root.find_children("*", "WorldEnvironment", true, false):
		world.environment.fog_enabled = false
	# Screen rectangle of the whole quad (it faces the camera), so the mean covers the whole texture once.
	var corners := []
	for corner in [Vector3(-3, -3, 0), Vector3(3, 3, 0)]:
		corners.append(camera.unproject_position(holder.global_transform * corner))
	var lo := Vector2(minf(corners[0].x, corners[1].x), minf(corners[0].y, corners[1].y)) + Vector2(2, 2)
	var hi := Vector2(maxf(corners[0].x, corners[1].x), maxf(corners[0].y, corners[1].y)) - Vector2(2, 2)
	var region := Rect2i(Vector2i(lo), Vector2i(hi - lo))
	var results := {}
	var grey := ShaderMaterial.new()
	grey.shader = Shader.new()
	grey.shader.code = "shader_type spatial; render_mode cull_disabled; void fragment(){ ALBEDO = vec3(0.5); ROUGHNESS = 1.0; METALLIC = 0.0; SPECULAR = 0.0; }"
	holder.material_override = grey
	var shot := await _shot(out_dir.path_join("probe-grey.png"))
	var grey_out := _mean(shot, region)
	# Effective linear irradiance factor per channel (sun x N.L + ambient): decode(out) / decode(0.5).
	var e := Vector3(_decode(grey_out.r), _decode(grey_out.g), _decode(grey_out.b)) / _decode(0.5)
	results["greyQuad"] = {"region": str(region), "fog": "disabled for probe", "out": [snappedf(grey_out.r, 0.001), snappedf(grey_out.g, 0.001), snappedf(grey_out.b, 0.001)],
		"effectiveLight": [snappedf(e.x, 0.001), snappedf(e.y, 0.001), snappedf(e.z, 0.001)]}
	var shared := project_root.path_join("state/conversion-cache/shared/textures")
	for rel in PROBE_TEXTURES.get(scene_name, []):
		var path := shared.path_join(rel)
		var image := Image.load_from_file(path)
		image.generate_mipmaps()
		var texture := ImageTexture.create_from_image(image)
		# Expected on screen if the texture bytes are the encoded colour (decode once, light, encode once).
		var sample := Image.load_from_file(path)
		var count := 0
		var tex_sum := Vector3.ZERO
		var expect := Vector3.ZERO
		var expect_sq := Vector3.ZERO
		var stride := maxi(1, sample.get_width() / 256)
		for y in range(0, sample.get_height(), stride):
			for x in range(0, sample.get_width(), stride):
				count += 1
				var c := sample.get_pixel(x, y)
				tex_sum += Vector3(c.r, c.g, c.b)
				expect += Vector3(_encode(_decode(c.r) * e.x), _encode(_decode(c.g) * e.y), _encode(_decode(c.b) * e.z))
				expect_sq += Vector3(_encode(_decode(c.r * c.r) * e.x), _encode(_decode(c.g * c.g) * e.y), _encode(_decode(c.b * c.b) * e.z))
		tex_sum /= float(count)
		expect /= float(count)
		expect_sq /= float(count)
		var entry := {"textureMean": _v(tex_sum), "expectedSingleDecode": _v(expect), "expectedIfSquaredThenEngine": _v(expect_sq)}
		var cases := {
			"plain": "ALBEDO = c.rgb;",
			"squared": "ALBEDO = c.rgb * c.rgb;",
		}
		for name in cases:
			var material := ShaderMaterial.new()
			material.shader = Shader.new()
			material.shader.code = "shader_type spatial; render_mode cull_disabled; uniform sampler2D t: filter_linear_mipmap, repeat_enable; void fragment(){ vec4 c = texture(t, UV); %s ROUGHNESS = 1.0; METALLIC = 0.0; SPECULAR = 0.0; }" % cases[name]
			material.set_shader_parameter("t", texture)
			holder.material_override = material
			entry[name] = _region_mean(await _shot(out_dir.path_join("probe-%s-%s.png" % [rel.get_file().get_basename(), name])), region)
		var standard := StandardMaterial3D.new()
		standard.albedo_texture = texture
		standard.roughness = 1.0
		standard.metallic_specular = 0.0
		standard.cull_mode = BaseMaterial3D.CULL_DISABLED
		holder.material_override = standard
		entry["standardMaterialFallback"] = _region_mean(await _shot(out_dir.path_join("probe-%s-standard.png" % rel.get_file().get_basename())), region)
		results[rel] = entry
	holder.queue_free()
	return results

func _v(v: Vector3) -> Array:
	return [snappedf(v.x, 0.001), snappedf(v.y, 0.001), snappedf(v.z, 0.001)]

# True per-pixel mean (Image.resize to 1x1 only samples a few pixels).
func _mean(image: Image, region: Rect2i) -> Color:
	var sum := Vector3.ZERO
	var n := 0
	for y in range(region.position.y, region.end.y):
		for x in range(region.position.x, region.end.x):
			var c := image.get_pixel(x, y)
			sum += Vector3(c.r, c.g, c.b)
			n += 1
	sum /= maxf(1.0, float(n))
	return Color(sum.x, sum.y, sum.z)

func _region_mean(image: Image, region: Rect2i) -> Array:
	var c := _mean(image, region)
	return [snappedf(c.r, 0.001), snappedf(c.g, 0.001), snappedf(c.b, 0.001)]

# ------------------------------------------------------------------ stream modes

func _outcomes(stream) -> Dictionary:
	var result := {}
	var seen := {}
	for mmi in stream.find_children("*", "MultiMeshInstance3D", true, false):
		var mm: MultiMesh = mmi.multimesh
		if mm == null or mm.mesh == null: continue
		for surface in mm.mesh.get_surface_count():
			var material: Material = mm.mesh.surface_get_material(surface)
			var label := "none"
			if material != null:
				if material.has_meta("bg_variant"):
					label = str(material.get_meta("bg_variant"))
				else:
					label = "old adapter" if material is ShaderMaterial else "old fallback"
			if not result.has(label): result[label] = [0, 0]
			result[label][0] += mm.instance_count
			var sk := str(mm.mesh.get_instance_id()) + ":" + str(surface)
			if not seen.has(sk):
				seen[sk] = true
				result[label][1] += 1
	return result

# Colour maps drawn by both a ShaderMaterial (adapter) and a StandardMaterial3D (fallback) in the loaded scene.
func _shared_colour_maps(stream) -> Array:
	var path_of := {}
	for path in stream._textures:
		path_of[stream._textures[path]] = path
	var usage := {}
	for mmi in stream.find_children("*", "MultiMeshInstance3D", true, false):
		var mm: MultiMesh = mmi.multimesh
		if mm == null or mm.mesh == null: continue
		for surface in mm.mesh.get_surface_count():
			var material: Material = mm.mesh.surface_get_material(surface)
			var texture = null
			var kind := ""
			if material is ShaderMaterial:
				texture = material.get_shader_parameter("color0")
				kind = "adapter"
			elif material is StandardMaterial3D:
				texture = material.albedo_texture
				kind = "fallback"
			if texture == null or not path_of.has(texture): continue
			var path: String = path_of[texture]
			if not usage.has(path): usage[path] = {"adapter": 0, "fallback": 0}
			usage[path][kind] += mm.instance_count
	var both := []
	for path in usage:
		if usage[path].adapter > 0 and usage[path].fallback > 0:
			both.append([usage[path].adapter + usage[path].fallback, str(path).get_file(), usage[path]])
	both.sort()
	both.reverse()
	return both.slice(0, 10)

func _run() -> void:
	project_root = ProjectSettings.globalize_path("res://").path_join("../..").simplify_path()
	var args := OS.get_cmdline_user_args()
	var mode: String = args[0] if args.size() > 0 else "plain"
	var scene_name: String = args[1] if args.size() > 1 else "w1t1"
	var out_dir := project_root.path_join("evidence/territories/bg-variants/colour").path_join(scene_name)
	DirAccess.make_dir_recursive_absolute(out_dir)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var report := {"tool": "tests/client/BgColourConventionCheck.gd", "mode": mode, "scene": scene_name,
		"scope": "Standalone rendered window, scene lights mirrored read-only from the client; not the game client, no parity claim."}
	report.merge(_lights(scene_name))
	if mode == "probe":
		report["probe"] = await _probe(scene_name, out_dir)
		_write(out_dir.path_join("probe.json"), report)
		print(JSON.stringify(report))
		quit(0)
		return
	# today: optional third argument = absolute path of a saved pre-routing TerritoryStream.gd (with a NativeBgMaterial.gd
	# holding the legacy CODE beside it), to re-measure the baseline after the routing landed.
	var stream_script: String = args[2] if mode == "today" and args.size() > 2 else "res://TerritoryStream.gd"
	var stream = load(stream_script).new()
	var routed: bool = stream.has_method("_sources")
	if mode == "today" and routed:
		printerr("today mode needs the TerritoryStream.gd from before the NativeBgMaterial routing")
		quit(2)
		return
	if mode != "today" and not routed:
		printerr(mode + " mode needs the routed TerritoryStream.gd")
		quit(2)
		return
	if routed:
		NBM.warm_shaders()
		if mode == "square":
			for key in NBM._variant_shaders:
				var shader: Shader = NBM._variant_shaders[key]
				shader.code = shader.code.replace("ALBEDO = c.rgb;", "ALBEDO = c.rgb * c.rgb;")
	if scene_name == "w1t1":
		stream.hide_lod_dummy = true   # TerritoryTown._territory
		var markers: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(project_root.path_join("state/conversion-cache/territories/w1t1/scene/markers.json")))
		for pop in markers.markers.get("popRanges", []):
			if int(pop.InstanceId) == 3693863:
				focus = Vector3(pop.position[0], pop.position[1], pop.position[2])
	elif scene_name == "w1f1":
		focus = Vector3(461.6, 95.9, 158.4)
	else:
		focus = Vector3(224, -39.29175, -144)
	report["focusNative"] = str(focus)
	var memory_before := {"textureMem": Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED),
		"videoMem": Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED), "staticMem": Performance.get_monitor(Performance.MEMORY_STATIC)}
	root.add_child(stream)
	stream.open(project_root.path_join("state/conversion-cache/territories").path_join(scene_name).path_join("scene/manifest.json"), focus)
	stream.set_focus(focus)
	var first: Array = views[scene_name].values()[0]
	camera.global_position = first[0]
	camera.look_at(first[1])
	var started := Time.get_ticks_msec()
	var end := started + 180000
	var quiet := 0
	var max_attach := 0.0
	var max_frame := 0.0
	var frames := 0
	var spikes := []   # [frame, frame msec, attach msec, cells finished this frame] above 2.5 ms attach or 50 ms frame
	var last := Time.get_ticks_usec()
	while Time.get_ticks_msec() < end and quiet < 60:
		await process_frame
		var now := Time.get_ticks_usec()
		var frame_msec := (now - last) / 1000.0
		max_frame = maxf(max_frame, frame_msec)
		last = now
		frames += 1
		max_attach = maxf(max_attach, float(stream.stats.attachMsecThisFrame))
		if (float(stream.stats.attachMsecThisFrame) > 2.5 or frame_msec > 50.0) and spikes.size() < 40:
			spikes.append([frames, snappedf(frame_msec, 0.1), snappedf(float(stream.stats.attachMsecThisFrame), 0.01), stream.stats.attachedThisFrame.duplicate()])
		stream.set_focus(focus)
		quiet = quiet + 1 if stream.is_idle() else 0
	var stats: Dictionary = stream.stats.duplicate()
	stats.erase("attachedThisFrame")
	report["load"] = {"msec": Time.get_ticks_msec() - started, "idle": stream.is_idle(), "frames": frames,
		"largestAttachMsec": snappedf(max_attach, 0.01), "largestFrameMsec": snappedf(max_frame, 0.01), "spikes": spikes,
		"godotProcessesSeen": _godot_processes()}
	report["stats"] = stats
	report["issues"] = stream.issues.slice(0, 20)
	report["outcomes"] = _outcomes(stream)
	if mode == "today":
		report["colourMapsDrawnByBothPaths"] = _shared_colour_maps(stream)
	report["views"] = {}
	for view in views[scene_name]:
		var pair: Array = views[scene_name][view]
		camera.global_position = pair[0]
		camera.look_at(pair[1])
		var image := await _shot(out_dir.path_join("%s-%s.png" % [mode, view]))
		report.views[view] = {"camera": [str(pair[0] + focus), str(pair[1] + focus)], "frame": _frame_stats(image)}
	# Memory after the scene settled (shader compile included), first view again.
	camera.global_position = first[0]
	camera.look_at(first[1])
	for i in 30: await process_frame
	report["memory"] = {"before": memory_before, "after": {"textureMem": Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED),
		"videoMem": Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED), "staticMem": Performance.get_monitor(Performance.MEMORY_STATIC)}}
	_write(out_dir.path_join(mode + ".json"), report)
	print(JSON.stringify({"mode": mode, "scene": scene_name, "load": report.load, "outcomes": report.outcomes,
		"memory": report.memory, "views": report.views}))
	stream.queue_free()
	for i in 3: await process_frame
	quit(0)

func _write(path: String, data: Dictionary) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(JSON.stringify(data, "  "))
	file.close()

func _godot_processes() -> int:
	var out := []
	OS.execute("tasklist", ["/FI", "IMAGENAME eq Godot*", "/NH"], out)
	return str(out[0]).count("Godot_") if out.size() > 0 else -1
