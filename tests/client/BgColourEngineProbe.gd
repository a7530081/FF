extends SceneTree
# Engine colour-space probe for docs/territory-pipeline.md "Colour convention" (rendered window, no server):
#   Godot --path src/Reimagined.Client --script <abs>/tests/client/BgColourEngineProbe.gd
# Black background, zero ambient, one DirectionalLight3D facing a quad. Prints and writes
# evidence/territories/bg-variants/colour/engine-probe.json: centre-pixel output for constant/texture ALBEDO, lit at
# energies 0.25/0.5/1/2, unshaded, with and without source_color, and a StandardMaterial3D albedo texture.
func _initialize() -> void:
	call_deferred("_run")
func _px() -> float:
	for i in 4: await process_frame
	await RenderingServer.frame_post_draw
	var shot := root.get_texture().get_image()
	var region := shot.get_region(Rect2i(shot.get_width()/2 - 40, shot.get_height()/2 - 40, 80, 80)); region.resize(1, 1)
	return snappedf(region.get_pixel(0, 0).r, 0.001)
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
	var light := DirectionalLight3D.new(); root.add_child(light)
	var img := Image.create(16, 16, false, Image.FORMAT_RGBA8); img.fill(Color(0.5, 0.5, 0.5, 1.0))
	var tex := ImageTexture.create_from_image(img)
	var res := {}
	var cases := {
		"lit_const": "shader_type spatial; void fragment(){ ALBEDO = vec3(0.5); ROUGHNESS = 1.0; SPECULAR = 0.0; }",
		"lit_white": "shader_type spatial; void fragment(){ ALBEDO = vec3(1.0); ROUGHNESS = 1.0; SPECULAR = 0.0; }",
		"lit_const_0.25": "shader_type spatial; void fragment(){ ALBEDO = vec3(0.25); ROUGHNESS = 1.0; SPECULAR = 0.0; }",
		"unshaded_const": "shader_type spatial; render_mode unshaded; void fragment(){ ALBEDO = vec3(0.5); }",
		"unshaded_tex": "shader_type spatial; render_mode unshaded; uniform sampler2D t; void fragment(){ ALBEDO = texture(t, UV).rgb; }",
		"unshaded_tex_srgbhint": "shader_type spatial; render_mode unshaded; uniform sampler2D t: source_color; void fragment(){ ALBEDO = texture(t, UV).rgb; }",
		"lit_tex_srgbhint": "shader_type spatial; uniform sampler2D t: source_color; void fragment(){ ALBEDO = texture(t, UV).rgb; ROUGHNESS = 1.0; SPECULAR = 0.0; }",
	}
	for energy in [0.25, 0.5, 1.0, 2.0]:
		light.light_energy = energy
		for name in cases:
			if name.begins_with("unshaded") and energy != 1.0: continue
			var s := Shader.new(); s.code = cases[name]
			var m := ShaderMaterial.new(); m.shader = s; m.set_shader_parameter("t", tex)
			var mi := MeshInstance3D.new(); mi.mesh = quad; mi.material_override = m; root.add_child(mi)
			res["%s@%s" % [name, energy]] = await _px()
			mi.queue_free(); await process_frame
		var std := StandardMaterial3D.new(); std.albedo_texture = tex; std.roughness = 1.0; std.metallic_specular = 0.0
		var mi2 := MeshInstance3D.new(); mi2.mesh = quad; mi2.material_override = std; root.add_child(mi2)
		res["std_tex@%s" % energy] = await _px()
		mi2.queue_free(); await process_frame
	res["note"] = "decode-light-encode predicts lit_const@0.25/1/2 = 0.26/0.50/0.69; no conversion predicts 0.125/0.5/1.0"
	var out := ProjectSettings.globalize_path("res://").path_join("../../evidence/territories/bg-variants/colour/engine-probe.json").simplify_path()
	var file := FileAccess.open(out, FileAccess.WRITE)
	file.store_string(JSON.stringify(res, "  "))
	file.close()
	print(JSON.stringify(res)); quit(0)
