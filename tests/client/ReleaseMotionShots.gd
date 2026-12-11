extends SceneTree

# Standalone, rendered: the release take an Action row resolves to, played on the player scene of its job, framed so the
# character fills about half the frame height. Eight evenly spaced poses per row are written as a contact sheet.
# usage: -- ROW:scene[,ROW:scene...]   scene = marauder|gladiator|archer|conjurer|starter
const ActionLibrary = preload("res://NativeActionLibrary.gd")
const SCENES = {"marauder":"player-marauder.scn","gladiator":"player-gladiator.scn","archer":"player-archer.scn","conjurer":"player-conjurer.scn","starter":"player-starter.scn"}
const SHOTS = 8

func _initialize() -> void: call_deferred("exercise")

func exercise() -> void:
    var project := ProjectSettings.globalize_path("res://../..").simplify_path()
    ActionLibrary.configure(project)
    while not ActionLibrary.ready():
        ActionLibrary.poll()
        await process_frame
    var dest := project+"/evidence/client/spell-chain/release-shots"
    DirAccess.make_dir_recursive_absolute(dest)
    var stage := Node3D.new()
    root.add_child(stage)
    var floor_mesh := MeshInstance3D.new()
    var plane := PlaneMesh.new()
    plane.size = Vector2(20,20)
    floor_mesh.mesh = plane
    stage.add_child(floor_mesh)
    var camera := Camera3D.new()
    camera.fov = 40
    stage.add_child(camera)
    var sun := DirectionalLight3D.new()
    sun.rotation_degrees = Vector3(-45,25,0)
    stage.add_child(sun)
    var sky := WorldEnvironment.new()
    sky.environment = Environment.new()
    sky.environment.background_mode = Environment.BG_COLOR
    sky.environment.background_color = Color("2c3544")
    sky.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    sky.environment.ambient_light_color = Color.WHITE
    stage.add_child(sky)
    var report := {"rows":[],"failures":[]}
    for spec in OS.get_cmdline_user_args()[0].split(","):
        var row := int(spec.get_slice(":",0))
        var scene_name := spec.get_slice(":",1)
        var entry := {"row":row,"scene":scene_name}
        report.rows.append(entry)
        var visual: Node3D = load(project+"/state/conversion-cache/c0101/"+SCENES[scene_name]).instantiate()
        stage.add_child(visual)
        var player := visual.get_node(visual.get_meta("animation_player_path")) as AnimationPlayer
        var action: Dictionary = ActionLibrary.action(row)
        var clip := ""
        for cue in action.get("motion",{}).get("release",[]):
            if int(cue.actorIndex) != 0: continue
            clip = ActionLibrary.clip_for(str(cue.clip),player)
            if clip.is_empty(): clip = ActionLibrary.release_clip(row,str(cue.clip),player,visual)
            if not clip.is_empty():
                entry.take = str(cue.clip)
                break
        if clip.is_empty():
            # Rows still on the older typed presenters keep their take packed in the job scene as action_<row>_<take>.
            for name in player.get_animation_list():
                if str(name).begins_with("action_%d_"%row):
                    clip = str(name)
                    entry.take = clip
                    break
        entry.clip = clip
        if clip.is_empty():
            report.failures.append("row %d: no release take on %s"%[row,scene_name])
            visual.queue_free()
            continue
        var length := player.get_animation(clip).length
        entry.seconds = snappedf(length,0.001)
        camera.look_at_from_position(Vector3(2.2,1.45,4.2),Vector3(0,0.95,0))
        player.play(clip)
        player.pause()
        var tiles: Array = []
        for i in SHOTS:
            player.seek(length*float(i)/float(SHOTS-1),true)
            for f in 3: await process_frame
            await RenderingServer.frame_post_draw
            var image: Image = root.get_texture().get_image()
            var side := mini(image.get_width(),image.get_height())
            var crop := image.get_region(Rect2i((image.get_width()-side)/2,0,side,side))
            crop.convert(Image.FORMAT_RGB8)
            crop.resize(360,360,Image.INTERPOLATE_BILINEAR)
            tiles.append(crop)
        var sheet := Image.create(360*4,360*2,false,Image.FORMAT_RGB8)
        for i in SHOTS: sheet.blit_rect(tiles[i],Rect2i(0,0,360,360),Vector2i((i%4)*360,(i/4)*360))
        sheet.save_jpg(dest+"/row%d-%s.sheet.jpg"%[row,scene_name],0.88)
        visual.queue_free()
        await process_frame
    FileAccess.open(dest+"/report.json",FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    print("Release shots ",JSON.stringify(report))
    quit(0 if report.failures.is_empty() else 1)
