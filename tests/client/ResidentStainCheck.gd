extends SceneTree

func _initialize() -> void:
    call_deferred("verify")

func image_hash(pixels: Image) -> String:
    if pixels == null or pixels.is_empty(): return ""
    if pixels.is_compressed() and pixels.decompress() != OK: return ""
    pixels.clear_mipmaps()
    pixels.convert(Image.FORMAT_RGBA8)
    var hash := HashingContext.new()
    hash.start(HashingContext.HASH_SHA256)
    hash.update(pixels.get_data())
    return hash.finish().hex_encode()

func verify() -> void:
    var project := str(OS.get_cmdline_user_args()[0])
    var proof = JSON.parse_string(FileAccess.get_file_as_string(project+"/evidence/towns/resident-stains.json"))
    var scenes := {}
    for garment in proof.garments:
        if not scenes.has(garment.scene): scenes[garment.scene] = []
        scenes[garment.scene].append(garment)
    var results := []
    var passed := true
    for relative_scene in scenes:
        var packed = ResourceLoader.load(project+"/"+relative_scene,"PackedScene",ResourceLoader.CACHE_MODE_IGNORE)
        if packed == null:
            push_error("Missing resident scene "+str(relative_scene))
            quit(1)
            return
        var actor = packed.instantiate()
        var fingerprints := {}
        for mesh in actor.find_children("*","MeshInstance3D",true,false):
            for surface in range(mesh.mesh.get_surface_count()):
                var material = mesh.get_active_material(surface)
                if material is BaseMaterial3D and material.albedo_texture:
                    var id = material.albedo_texture.get_instance_id()
                    if not fingerprints.has(id):
                        fingerprints[id] = image_hash(material.albedo_texture.get_image())
        for garment in scenes[relative_scene]:
            for material in garment.materials:
                var expected = image_hash(Image.load_from_file(project+"/"+material.albedo))
                var matched = expected != "" and expected in fingerprints.values()
                passed = passed and matched
                results.append({"name":garment.name,"slot":garment.slot,"material":material.material,
                    "decodedAlbedoSha256":expected,"sceneHasIdenticalPixels":matched})
        actor.free()
        await process_frame
    var out = FileAccess.open(project+"/evidence/towns/resident-stains-scenes.json",FileAccess.WRITE)
    out.store_string(JSON.stringify({"passed":passed,"scenes":scenes.size(),"checks":results},"  "))
    print("RESIDENT_STAINS ",passed," materials ",results.size()," scenes ",scenes.size())
    quit(0 if passed else 1)
