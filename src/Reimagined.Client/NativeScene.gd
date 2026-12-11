extends Node3D

# Source row-vector matrices become Godot basis columns without an Euler round trip.
# Native layer predicates, collision PCB, lighting and shader fidelity are separate gates.
var issues: Array[String] = []
var loaded_instances = 0

func load_manifest(manifest_path: String, lookup_path: String, center: Vector3, radius: float = 90.0, exterior_filter: bool=false) -> void:
    var manifest = JSON.parse_string(FileAccess.get_file_as_string(manifest_path))
    var lookup = JSON.parse_string(FileAccess.get_file_as_string(lookup_path))
    if not manifest is Dictionary or not lookup is Dictionary:
        issues.append("缺少場景轉換清單")
        return
    var models = lookup.get("models", lookup)
    var scenes = {}
    var textures={}
    for instance in manifest.get("instances", []):
        var m = instance.get("matrix", [])
        if m.size() != 16:
            continue
        var position_native = Vector3(m[12], m[13], m[14])
        if position_native.distance_to(center) > radius:
            continue
        var path = instance.get("modelPath", "")
        if not models.has(path):
            continue
        if not scenes.has(path):
            var entry = models[path]
            var gltf_path = entry.get("gltf", entry.get("model", "")) if entry is Dictionary else str(entry)
            var document = GLTFDocument.new()
            var state = GLTFState.new()
            if document.append_from_file(gltf_path, state) != OK:
                issues.append(path)
                continue
            scenes[path] = document.generate_scene(state)
            var material_report = preload("NativeBgMaterial.gd").apply(scenes[path],gltf_path)
            if entry is Dictionary and entry.has("rivers"):
                preload("NativeRiver.gd").apply(scenes[path],state,gltf_path.get_base_dir(),entry.rivers)
            if exterior_filter: _filter_exterior(scenes[path],textures)
            for issue in material_report.get("issues",[]):
                issues.append(issue)
        var model = scenes[path].duplicate()
        var basis = Basis(Vector3(m[0],m[1],m[2]),Vector3(m[4],m[5],m[6]),Vector3(m[8],m[9],m[10]))
        model.transform = Transform3D(basis, position_native - center)
        add_child(model)
        loaded_instances += 1
    for source in scenes.values():
        source.free()

func _filter_exterior(model: Node,textures: Dictionary) -> void:
    for mesh in model.find_children("*","MeshInstance3D",true,false):
        for i in mesh.get_surface_override_material_count():
            var mat=mesh.get_active_material(i) as StandardMaterial3D
            if mat==null: continue
            mat.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
            for slot in ["albedo_texture","normal_texture","metallic_texture","roughness_texture","ao_texture"]:
                var tex=mat.get(slot) as Texture2D
                if tex==null: continue
                var rid=tex.get_rid()
                if not textures.has(rid):
                    var bitmap=tex.get_image()
                    if bitmap!=null and not bitmap.has_mipmaps():
                        if bitmap.is_compressed(): bitmap.decompress()
                        if bitmap.generate_mipmaps(slot=="normal_texture")==OK:
                            textures[rid]=ImageTexture.create_from_image(bitmap)
                    if not textures.has(rid): textures[rid]=tex
                    textures[textures[rid].get_rid()]=textures[rid]
                mat.set(slot,textures[rid])
