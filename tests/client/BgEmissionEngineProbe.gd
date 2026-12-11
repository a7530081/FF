extends SceneTree
# Engine EMISSION probe (rendered window, no server), companion of BgColourEngineProbe.gd:
#   Godot --path src/Reimagined.Client --script <abs>/tests/client/BgEmissionEngineProbe.gd
# Black background, zero ambient, no light, a black-albedo quad whose shader writes EMISSION = k. Prints and writes
# evidence/territories/lighting/emission-probe.json: centre-pixel red for k = 0.05 .. 4 (values above 1 included).
func _initialize() -> void:
	call_deferred("_run")
func _px() -> Array:
	for i in 4: await process_frame
	await RenderingServer.frame_post_draw
	var shot := root.get_texture().get_image()
	var region := shot.get_region(Rect2i(shot.get_width()/2 - 40, shot.get_height()/2 - 40, 80, 80)); region.resize(1, 1)
	var c := region.get_pixel(0, 0)
	return [snappedf(c.r, 0.001), snappedf(c.g, 0.001), snappedf(c.b, 0.001)]
func _run() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0, 0, 0)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0, 0, 0)
	env.ambient_light_energy = 0.0
	var we := WorldEnvironment.new(); we.environment = env; root.add_child(we)
	var quad := QuadMesh.new(); quad.size = Vector2(4, 4)
	var cam := Camera3D.new(); root.add_child(cam); cam.position = Vector3(0, 0, 3); cam.make_current()
	var res := {"renderer": ProjectSettings.get_setting("rendering/renderer/rendering_method"), "tonemap": env.tonemap_mode}
	for k in [0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 4.0]:
		var s := Shader.new(); s.code = "shader_type spatial; uniform float k; void fragment(){ ALBEDO = vec3(0.0); EMISSION = vec3(k, k*0.5, 0.0); }"
		var m := ShaderMaterial.new(); m.shader = s; m.set_shader_parameter("k", k)
		var mi := MeshInstance3D.new(); mi.mesh = quad; mi.material_override = m; root.add_child(mi)
		res["emission_%s" % k] = await _px()
		mi.queue_free(); await process_frame
	var out := ProjectSettings.globalize_path("res://").path_join("../../evidence/territories/lighting/emission-probe.json").simplify_path()
	var file := FileAccess.open(out, FileAccess.WRITE)
	file.store_string(JSON.stringify(res, "  "))
	file.close()
	print(JSON.stringify(res)); quit(0)
