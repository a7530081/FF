extends SceneTree

const Builder = preload("NativeActorBuilder.gd")

func _initialize() -> void:
    call_deferred("save_actor")

func save_actor() -> void:
    var args := OS.get_cmdline_user_args()
    var config: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
    var actor := Builder.build(config, root)
    if actor == null:
        quit(2)
        return
    for child in actor.find_children("*", "Node", true, false):
        child.owner = actor
    var external := 0
    if config.has("shared_textures"):
        external = externalize_textures(actor, String(config["shared_textures"]))
    var packed := PackedScene.new()
    var status := packed.pack(actor)
    if status == OK:
        status = ResourceSaver.save(packed, args[1], ResourceSaver.FLAG_COMPRESS)
    var report := {
        "status": status,
        "output": args[1],
        "source_config": args[0],
        "external_textures": external,
        "manifest": actor.get_meta("native_asset_manifest"),
        "scope": "Reusable actual source character with original evaluated locomotion clips. Native shader and final visual QA remain pending."
    }
    var evidence := FileAccess.open(args[2], FileAccess.WRITE)
    evidence.store_string(JSON.stringify(report, "  "))
    print(JSON.stringify({"status": status, "scene": args[1], "bones": report["manifest"]["bone_count"], "clips": report["manifest"]["clips"].keys()}))
    quit(0 if status == OK else 3)

# Textures are written once per distinct image content to a shared content-addressed folder and referenced by absolute path,
# instead of being embedded in every actor scene. Load steps stay the same (instantiate the scene).
func externalize_textures(actor: Node, folder: String) -> int:
    DirAccess.make_dir_recursive_absolute(folder)
    var done := {}
    var count := 0
    var materials := []
    for node in actor.find_children("*", "MeshInstance3D", true, false):
        var mesh: Mesh = node.mesh
        if mesh == null:
            continue
        for surface in range(mesh.get_surface_count()):
            var material := mesh.surface_get_material(surface)
            if material != null and not materials.has(material):
                materials.append(material)
    for material in materials:
        for property in material.get_property_list():
            if property.type != TYPE_OBJECT or property.hint_string != "Texture2D":
                continue
            var texture = material.get(property.name)
            if not (texture is ImageTexture):
                continue
            if done.has(texture):
                continue
            var image: Image = texture.get_image()
            if image == null:
                continue
            var hasher := HashingContext.new()
            hasher.start(HashingContext.HASH_SHA256)
            hasher.update(image.get_data())
            hasher.update(("%dx%d/%d/%d" % [image.get_width(), image.get_height(), image.get_format(), 1 if image.has_mipmaps() else 0]).to_utf8_buffer())
            var path := folder.path_join(hasher.finish().hex_encode().substr(0, 24) + ".res")
            if not FileAccess.file_exists(path):
                var staged := path.get_basename() + "-%d.res" % OS.get_process_id()
                if ResourceSaver.save(texture, staged, ResourceSaver.FLAG_COMPRESS) == OK:
                    DirAccess.rename_absolute(staged, path)
                    if not FileAccess.file_exists(path):
                        DirAccess.remove_absolute(staged)
                        continue
            texture.take_over_path(path)
            done[texture] = path
            count += 1
    return count
