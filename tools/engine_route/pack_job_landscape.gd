extends SceneTree

func _initialize() -> void:
    var cfg=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    var document:=GLTFDocument.new()
    var state:=GLTFState.new()
    if document.append_from_file(cfg.gltf,state)!=OK: quit(2); return
    var landscape=document.generate_scene(state)
    var holder:=Node3D.new()
    holder.add_child(landscape)
    landscape.position=-Vector3(cfg.center[0],cfg.center[1],cfg.center[2])
    preload("res://NativeRiver.gd").apply(landscape,state,str(cfg.gltf).get_base_dir(),cfg.rivers)
    if not cfg.get("water",[]).is_empty():
        var adapter=preload("res://SafeTown.gd").new()
        adapter._filter_materials(landscape,adapter._water_materials(cfg.water,str(cfg.gltf).get_base_dir().get_base_dir(),state))
        adapter.free()
    var filter=preload("res://NativeScene.gd").new()
    filter._filter_exterior(landscape,{})
    filter.free()
    holder.set_meta("native_instances",int(cfg.instanceCount))
    holder.set_meta("unique_textures",int(cfg.uniqueTextures))
    for child in holder.find_children("*","Node",true,false): child.owner=holder
    var packed:=PackedScene.new()
    var result=packed.pack(holder)
    if result==OK: result=ResourceSaver.save(packed,cfg.output,ResourceSaver.FLAG_COMPRESS)
    holder.free()
    quit(result)
