extends Node3D

const EFFECT_SHADER = preload("CreationEnvironment.gdshader")

func configure(root: String) -> void:
    if get_child_count() > 0: return
    var folder := root + "/state/conversion-cache/creation/environment/"
    if not FileAccess.file_exists(folder + "environment.json"):
        push_warning("Creation environment cache is missing: run prepare_creation_environment.py")
        return
    var layers = JSON.parse_string(FileAccess.get_file_as_string(folder + "environment.json"))
    for layer in layers:
        var vertices := PackedVector3Array()
        var uvs := PackedVector2Array()
        var colors := PackedColorArray()
        var indices := PackedInt32Array()
        for p in layer.positions: vertices.append(Vector3(p[0], p[1], p[2]))
        for uv in layer.uvs: uvs.append(Vector2(uv[0] + .5, uv[1] + .5))
        for opacity in layer.opacity: colors.append(Color(1, 1, 1, opacity / 255.0))
        for tri in layer.indices: indices.append_array(PackedInt32Array(tri))
        var arrays := []
        arrays.resize(Mesh.ARRAY_MAX)
        arrays[Mesh.ARRAY_VERTEX] = vertices
        arrays[Mesh.ARRAY_TEX_UV] = uvs
        arrays[Mesh.ARRAY_INDEX] = indices
        arrays[Mesh.ARRAY_COLOR] = colors
        var geometry := ArrayMesh.new()
        geometry.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
        var material := ShaderMaterial.new()
        material.shader = EFFECT_SHADER
        var image := Image.load_from_file(folder + str(layer.texture))
        if image == null: continue
        material.set_shader_parameter("native_map", ImageTexture.create_from_image(image))
        material.set_shader_parameter("particle_tint", Vector3(layer.tint[0], layer.tint[1], layer.tint[2]))
        var id := int(layer.particle)
        material.set_shader_parameter("mask_only", id in [4, 5])
        material.set_shader_parameter("intensity", 2.3 if id == 1 else (0.30 if id == 21 else 0.85))
        material.set_shader_parameter("drift", 0.006 if id == 4 else (-0.003 if id == 5 else 0.0))
        var display := MeshInstance3D.new()
        display.name = "AetherialLayer%d" % id
        display.mesh = geometry
        display.material_override = material
        display.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        add_child(display)
