extends SceneTree

# Copies an existing player scene (same rig, clips and body parts) and attaches the weapon models listed in a
# source-config's "attachments" the way NativeActorBuilder does (BoneAttachment3D "WeaponSocket"). Used where the
# original FBX inputs of build_actor.gd are no longer on disk. usage: -- base.scn source-config.json out.scn report.json
func _initialize() -> void: call_deferred("build")

func build() -> void:
    var args := OS.get_cmdline_user_args()
    var config: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[1]))
    var actor: Node3D = load(args[0]).instantiate()
    root.add_child(actor)
    var skeleton := actor.get_node(actor.get_meta("skeleton_path")) as Skeleton3D
    var manifest: Dictionary = actor.get_meta("native_asset_manifest",{}).duplicate(true)
    manifest["attachments"] = []
    for old in skeleton.find_children("WeaponSocket","BoneAttachment3D",false,false): old.free()
    for attachment in config.get("attachments",[]):
        if skeleton.find_bone(attachment["bone"]) < 0:
            push_error("Unknown attachment bone "+attachment["bone"])
            quit(2)
            return
        var document := GLTFDocument.new()
        var state := GLTFState.new()
        if document.append_from_file(attachment["model"],state) != OK:
            push_error("weapon model failed")
            quit(2)
            return
        var socket := BoneAttachment3D.new()
        socket.name = "WeaponSocket"
        socket.bone_name = attachment["bone"]
        skeleton.add_child(socket)
        socket.add_child(document.generate_scene(state))
        manifest["attachments"].append(attachment)
    actor.set_meta("native_asset_manifest",manifest)
    for child in actor.find_children("*","Node",true,false): child.owner = actor
    var packed := PackedScene.new()
    var status := packed.pack(actor)
    if status == OK: status = ResourceSaver.save(packed,args[2],ResourceSaver.FLAG_COMPRESS)
    FileAccess.open(args[3],FileAccess.WRITE).store_string(JSON.stringify({"status":status,"base":args[0],"config":args[1],"output":args[2],"attachments":manifest["attachments"]},"  "))
    quit(0 if status == OK else 3)
