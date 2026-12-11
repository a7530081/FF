extends SceneTree

# Engine-limit probe for local lights (docs/territory-pipeline.md, "Lighting"). Rendered window needed.
#   Godot --path src/Reimagined.Client --script <abs>/tests/client/LightLimitProbe.gd
# 1. Prints the project settings that bound lights in gl_compatibility.
# 2. Puts N narrow omni (then spot) lights over one big quad, as one MeshInstance3D and as one MultiMesh, and counts
#    from the rendered floor how many of them contribute (a light is "lit" when the floor under it is brighter than the
#    unlit floor). Also reports which indices were dropped.
# 3. Colour probe: grey 0.5 quad, zero ambient, one omni (255,210,76) energy 1 -> channel ratios, against the encoded
#    and the decoded reading of the colour bytes.
# Writes evidence/territories/lighting/limit-probe.json.

var results := {}
var camera: Camera3D

func _initialize() -> void:
	call_deferred("_run")

func _decode(v: float) -> float:
	return v / 12.92 if v <= 0.04045 else pow((v + 0.055) / 1.055, 2.4)

func _encode(v: float) -> float:
	v = clampf(v, 0.0, 1.0)
	return v * 12.92 if v <= 0.0031308 else 1.055 * pow(v, 1.0 / 2.4) - 0.055

func _shot() -> Image:
	for i in 6: await process_frame
	await RenderingServer.frame_post_draw
	return root.get_texture().get_image()

func _floor(multimesh: bool) -> Node3D:
	var quad := QuadMesh.new()
	quad.size = Vector2(60, 12)
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.5, 0.5, 0.5)
	material.roughness = 1.0
	material.metallic_specular = 0.0
	quad.material = material
	var node: Node3D
	if multimesh:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = quad
		mm.instance_count = 1
		mm.set_instance_transform(0, Transform3D.IDENTITY)
		var mmi := MultiMeshInstance3D.new()
		mmi.multimesh = mm
		node = mmi
	else:
		var mi := MeshInstance3D.new()
		mi.mesh = quad
		node = mi
	node.rotation_degrees = Vector3(-90, 0, 0)   # quad faces +Y
	root.add_child(node)
	return node

# Lit/unlit along the floor: sample the screen column under each light.
func _count(kind: String, multimesh: bool, count: int) -> Dictionary:
	var floor_node := _floor(multimesh)
	var lights := []
	for i in count:
		var light: Light3D
		if kind == "omni" or (kind == "mixed" and i % 2 == 0):
			light = OmniLight3D.new()
			light.omni_range = 1.8
		else:
			light = SpotLight3D.new()
			light.spot_range = 3.0
			light.spot_angle = 40.0
			light.rotation_degrees = Vector3(-90, 0, 0)
		light.light_energy = 8.0
		light.position = Vector3(-29.0 + i * (58.0 / maxf(1.0, count - 1.0)), 1.0, 0)
		root.add_child(light)
		lights.append(light)
	camera.global_position = Vector3(0, 40, 0.01)
	camera.fov = 50.0
	camera.look_at(Vector3(0, 0, 0), Vector3.FORWARD)
	var unlit_pixels := 0
	var image := await _shot()
	var lit := []
	var width := image.get_width()
	var y := image.get_height() / 2
	for i in count:
		var screen := camera.unproject_position(lights[i].global_position - Vector3(0, 1.0, 0))
		var best := 0.0
		for dx in range(-6, 7):
			var x := clampi(int(screen.x) + dx, 0, width - 1)
			var c := image.get_pixel(x, clampi(int(screen.y), 0, image.get_height() - 1))
			best = maxf(best, c.r + c.g + c.b)
		lit.append(best > 0.9)
	var dark_floor := image.get_pixel(5, 5)
	var n_lit := 0
	var dropped := []
	for i in count:
		if lit[i]: n_lit += 1
		else: dropped.append(i)
	for light in lights: light.queue_free()
	floor_node.queue_free()
	await process_frame
	return {"lights": count, "contributing": n_lit, "droppedIndices": dropped}

func _run() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var project_root := ProjectSettings.globalize_path("res://").path_join("../..").simplify_path()
	results["engine"] = Engine.get_version_info().string
	results["renderer"] = RenderingServer.get_current_rendering_method()
	for key in ["rendering/limits/opengl/max_renderable_elements", "rendering/limits/opengl/max_renderable_lights",
			"rendering/limits/opengl/max_lights_per_object"]:
		results[key] = ProjectSettings.get_setting(key, "(not set)")
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color.BLACK
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color.BLACK
	environment.ambient_light_energy = 0.0
	var world := WorldEnvironment.new()
	world.environment = environment
	root.add_child(world)
	camera = Camera3D.new()
	camera.far = 500.0
	root.add_child(camera)
	camera.make_current()
	results["omni"] = {}
	results["spot"] = {}
	for multimesh in [false, true]:
		var tag := "multimesh" if multimesh else "meshinstance"
		for n in [6, 8, 9, 12, 16, 24, 40]:
			results["omni"]["%s-%d" % [tag, n]] = await _count("omni", multimesh, n)
		for n in [8, 9, 16]:
			results["spot"]["%s-%d" % [tag, n]] = await _count("spot", multimesh, n)
		results["mixed"] = results.get("mixed", {})
		for n in [16, 24]:
			results["mixed"]["%s-%d" % [tag, n]] = await _count("mixed", multimesh, n)
	# Colour probe.
	var quad := MeshInstance3D.new()
	var plane := QuadMesh.new()
	plane.size = Vector2(6, 6)
	quad.mesh = plane
	quad.rotation_degrees = Vector3(-90, 0, 0)
	var grey := ShaderMaterial.new()
	grey.shader = Shader.new()
	grey.shader.code = "shader_type spatial; void fragment(){ ALBEDO = vec3(0.5); ROUGHNESS = 1.0; METALLIC = 0.0; SPECULAR = 0.0; }"
	quad.material_override = grey
	root.add_child(quad)
	var probe := {}
	camera.global_position = Vector3(0, 6, 0.01)
	camera.look_at(Vector3(0, 0, 0), Vector3.FORWARD)
	for case in [{"name": "bytes-as-Color8", "rgb": [255, 210, 76], "energy": 1.0}, {"name": "grey-white", "rgb": [255, 255, 255], "energy": 1.0}]:
		var light := OmniLight3D.new()
		light.omni_range = 30.0
		light.omni_attenuation = 0.0   # flat: the light contributes the same energy over the whole quad
		light.light_color = Color8(case.rgb[0], case.rgb[1], case.rgb[2])
		light.light_energy = case.energy
		light.position = Vector3(0, 3, 0)
		root.add_child(light)
		var image := await _shot()
		# Centre pixel: the surface point under the light (N.L = 1 and a distance of 3 m).
		var c := image.get_pixel(image.get_width() / 2, image.get_height() / 2)
		probe[case.name] = {"outRGB": [snappedf(c.r, 0.001), snappedf(c.g, 0.001), snappedf(c.b, 0.001)]}
		light.queue_free()
		await process_frame
	var w: Array = probe["grey-white"].outRGB
	var o: Array = probe["bytes-as-Color8"].outRGB
	var bytes := [255.0, 210.0, 76.0]
	var ratios := []
	for i in 3:
		ratios.append(snappedf(_decode(o[i]) / maxf(_decode(w[i]), 0.0001), 0.001))
	probe["linearOutputRatioToWhite"] = ratios
	probe["expectedIfEngineDecodesBytes"] = [snappedf(_decode(bytes[0] / 255.0), 0.001), snappedf(_decode(bytes[1] / 255.0), 0.001), snappedf(_decode(bytes[2] / 255.0), 0.001)]
	probe["expectedIfEngineUsesBytesAsLinear"] = [snappedf(bytes[0] / 255.0, 0.001), snappedf(bytes[1] / 255.0, 0.001), snappedf(bytes[2] / 255.0, 0.001)]
	results["colourProbe"] = probe
	var dir := project_root.path_join("evidence/territories/lighting")
	DirAccess.make_dir_recursive_absolute(dir)
	var file := FileAccess.open(dir.path_join("limit-probe.json"), FileAccess.WRITE)
	file.store_string(JSON.stringify(results, "  "))
	file.close()
	print(JSON.stringify(results))
	quit(0)
