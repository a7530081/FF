extends SceneTree

func _initialize() -> void:
    call_deferred("build")

func build() -> void:
    var args=OS.get_cmdline_user_args()
    var project=args[0]
    var directory=args[1] if args.size()>1 else project.path_join("state/conversion-cache/creation/appearance")
    var inputs=args[3] if args.size()>3 else directory.path_join("source-parts.json")
    var entries=JSON.parse_string(FileAccess.get_file_as_string(inputs))
    var original=load(args[2] if args.size()>2 else project.path_join("state/conversion-cache/c0101/player-starter.scn"))
    var built={}
    for entry in entries:
        var actor=original.instantiate()
        root.add_child(actor)
        var rig:Skeleton3D=actor.get_node(actor.get_meta("skeleton_path"))
        var part=Node3D.new()
        root.add_child(part)
        var error=preload("build_quest_gear.gd").prepare(entry,part,rig,rig.get_bone_count())
        if not error.is_empty():
            push_error(error)
            quit(1)
            return
        for node in part.find_children("*","Node",true,false):node.owner=part
        var mesh:MeshInstance3D=part.find_children("*","MeshInstance3D",true,false)[0]
        var packed=PackedScene.new()
        var target=directory.path_join(entry.id+".scn")
        if packed.pack(part)!=OK or ResourceSaver.save(packed,target,ResourceSaver.FLAG_COMPRESS)!=OK:
            quit(1)
            return
        built[entry.id]={"source":entry.native,"surfaces":mesh.mesh.get_surface_count(),
            "triangles":mesh.mesh.get_faces().size()/3,"extraBones":part.get_meta("extra_bones",[]).size(),
            "terminalBones":part.get_meta("terminal_bones",{})}
        part.free()
        actor.free()
    var output=args[4] if args.size()>4 else directory.path_join("manifest.json")
    FileAccess.open(output,FileAccess.WRITE).store_string(JSON.stringify(built,"  "))
    quit(0)
