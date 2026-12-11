extends SceneTree

const Builder = preload("NativeActorBuilder.gd")

func _initialize() -> void:
    call_deferred("build")

func build() -> void:
    var args:=OS.get_cmdline_user_args()
    var project:=args[0]
    var cache:=args[1] if args.size()>1 else project+"/state/conversion-cache/quest-gear"
    var sources: Array = JSON.parse_string(FileAccess.get_file_as_string(cache+"/source-parts.json"))
    var starter: Node3D = load(args[2] if args.size()>2 else project+"/state/conversion-cache/c0101/player-starter.scn").instantiate()
    root.add_child(starter)
    var rig: Skeleton3D = starter.find_children("*","Skeleton3D",true,false)[0]
    var base_bones := rig.get_bone_count()
    var accepted: Dictionary = {}
    var failed: Dictionary = {}
    DirAccess.make_dir_recursive_absolute(cache+"/scenes")
    for entry in sources:
        var id := str(entry.id)
        var path := cache+"/scenes/"+id+".scn"
        var part := Node3D.new()
        root.add_child(part)
        var error := prepare(entry,part,rig,base_bones)
        if error.is_empty():
            var packed := PackedScene.new()
            for child in part.find_children("*","Node",true,false): child.owner = part
            var status := packed.pack(part)
            if status == OK: status = ResourceSaver.save(packed,path,ResourceSaver.FLAG_COMPRESS)
            if status == OK:
                accepted[id] = {"slot":entry.slot,"source":entry.native,"occupied":entry.occupiedSlots,"hideHair":entry.get("hideHair",false)}
                for property in ["attachment","secondaryAttachment"]:
                    if entry.has(property): accepted[id][property] = entry[property]
            else: error = error_string(status)
        if not error.is_empty(): failed[id] = error
        part.free()
    var file := FileAccess.open(cache+"/manifest.json",FileAccess.WRITE)
    file.store_string(JSON.stringify(accepted))
    file.close()
    file = FileAccess.open(cache+"/scene-check.json" if args.size()>1 else project+"/evidence/jobs/quest-gear-scenes.json",FileAccess.WRITE)
    file.store_string(JSON.stringify({"packed":accepted.size(),"failed":failed,"items":accepted},"  "))
    print(JSON.stringify({"packed":accepted.size(),"failed":failed}))
    quit(0 if not accepted.is_empty() else 2)

static func prepare(entry: Dictionary,part: Node3D,rig: Skeleton3D,base_bones: int) -> String:
    part.name = "NativeGear"
    part.set_meta("source_item",entry.sourceItemId)
    part.set_meta("native_path",entry.native)
    if entry.has("bone"):
        var doc := GLTFDocument.new()
        var state := GLTFState.new()
        if rig.find_bone(entry.bone)<0 or doc.append_from_file(entry.model,state)!=OK:
            return "weapon attachment or glTF unavailable"
        part.add_child(doc.generate_scene(state))
        part.set_meta("bone",entry.bone)
        if entry.has("quiver"):
            var second := GLTFDocument.new()
            var quiver_state := GLTFState.new()
            if second.append_from_file(entry.quiver.model,quiver_state)!=OK: return "quiver glTF unavailable"
            var quiver:=second.generate_scene(quiver_state)
            quiver.name="NativeQuiver"
            quiver.set_meta("native_path",entry.quiver.native)
            part.add_child(quiver)
        return ""
    if entry.has("partialSkeleton"):
        var merged := Builder.merge_skeleton(entry.partialSkeleton,rig,part)
        if merged.has("error"): return str(merged)
    var result := Builder.attach_part(entry,rig,part)
    if result.has("error"): return str(result)
    part.set_meta("terminal_bones",result.get("terminalBones",{}))
    var instance: MeshInstance3D = part.find_children("*","MeshInstance3D",true,false)[0]
    if instance.mesh.get_surface_count()==0: return "empty visible mesh"
    var binding := Skin.new()
    var extra: Array = []
    for i in rig.get_bone_count():
        binding.add_named_bind(rig.get_bone_name(i),rig.get_bone_global_rest(i).affine_inverse())
        if i>=base_bones:
            var parent := rig.get_bone_parent(i)
            extra.append([rig.get_bone_name(i),rig.get_bone_name(parent) if parent>=0 else "",rig.get_bone_rest(i)])
    part.set_meta("extra_bones",extra)
    instance.skin=binding
    instance.skeleton=NodePath()
    return ""
