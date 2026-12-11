extends SceneTree

func _initialize() -> void:
    var args := OS.get_cmdline_user_args()
    var sources: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
    var library := AnimationLibrary.new()
    var target: Node
    if args.size()>2: target=load(args[2]).instantiate()
    for id in sources:
        var recipe=sources[id]
        var scene = preload("NativeActorBuilder.gd").import_fbx(recipe.path if recipe is Dictionary else recipe)
        if scene == null: quit(1); return
        var player: AnimationPlayer = scene.find_children("*","AnimationPlayer")[0]
        var clip: Animation = player.get_animation(player.get_animation_list()[0]).duplicate(true)
        if recipe is Dictionary and recipe.retarget:
            preload("NativeActorBuilder.gd")._retarget_shared_clip(clip,scene.find_children("*","Skeleton3D")[0],target.get_node(target.get_meta("skeleton_path")))
        for track in range(clip.get_track_count()):
            var count := clip.track_get_key_count(track)
            if count: clip.length = maxf(clip.length,clip.track_get_key_time(track,count-1))
        clip.loop_mode = Animation.LOOP_NONE
        library.add_animation(id,clip)
        scene.free()
    if target!=null: target.free()
    quit(ResourceSaver.save(library,args[1],ResourceSaver.FLAG_COMPRESS))
