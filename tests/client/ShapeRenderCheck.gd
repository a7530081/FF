extends SceneTree

# Standalone view of shared-library effects: no authority, no fight. Each listed Action's release timeline is
# built through the same NativeTimelineVisual calls the spell chain makes, between a caster point and a
# target point 12 m apart, with a 1.8 m reference post at each. It records which shape layers produced
# geometry and how far each visible layer reaches, and saves frames when a display is present.
const Library = preload("res://NativeActionLibrary.gd")
const Timeline = preload("res://NativeTimelineVisual.gd")

func _initialize() -> void: call_deferred("exercise")

func post(at: Vector3,stage: Node3D) -> Node3D:
    var node := Node3D.new()
    node.position = at
    var body := MeshInstance3D.new()
    var mesh := CylinderMesh.new()
    mesh.top_radius = 0.25
    mesh.bottom_radius = 0.25
    mesh.height = 1.8
    body.mesh = mesh
    body.position.y = 0.9
    node.add_child(body)
    stage.add_child(node)
    return node

func exercise() -> void:
    var project := ProjectSettings.globalize_path("res://../..").simplify_path()
    var dest := project+"/evidence/client/spell-chain/shapes-standalone"
    DirAccess.make_dir_recursive_absolute(dest)
    var headless := DisplayServer.get_name() == "headless"
    var rows: Array = []
    for word in OS.get_cmdline_user_args(): if word.is_valid_int(): rows.append(int(word))
    if rows.is_empty(): rows = [141,142,144,153,154,147]
    Library.configure(project)
    var limit := Time.get_ticks_msec()+60000
    while not Library.ready() and Time.get_ticks_msec() < limit:
        Library.poll()
        await process_frame
    var report := {"headless":headless,"actions":[],"failures":[]}
    if not Library.ready():
        report.failures.append("library not ready")
        rows = []
    var stage := Node3D.new()
    root.add_child(stage)
    var sky := WorldEnvironment.new()
    sky.environment = Environment.new()
    sky.environment.background_mode = Environment.BG_COLOR
    sky.environment.background_color = Color("1b2230")
    sky.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    sky.environment.ambient_light_color = Color.WHITE
    stage.add_child(sky)
    var floor := MeshInstance3D.new()
    var plane := PlaneMesh.new()
    plane.size = Vector2(40,40)
    floor.mesh = plane
    var ground := StandardMaterial3D.new()
    ground.albedo_color = Color("3a3f47")
    floor.material_override = ground
    stage.add_child(floor)
    var caster := post(Vector3(-6,0,0),stage)
    var target := post(Vector3(6,0,0),stage)
    var camera := Camera3D.new()
    stage.add_child(camera)
    camera.look_at_from_position(Vector3(0,7.5,15),Vector3(0,1,0))   # about the default follow distance
    var quad := QuadMesh.new()
    quad.size = Vector2.ONE
    for id in rows:
        var action: Dictionary = Library.action(id)
        var calls: Array = action.get("visualCalls",{}).get("release",[])
        var row := {"action":id,"impactFrame":int(action.get("impactFrame",0)),"sides":{},"frames":[]}
        report.actions.append(row)
        var cues: Array = []
        for side in [false,true]:
            var cue = Timeline.new()
            cue.phase = "impact" if side else "release"
            cue.element = str(id)
            var usable: bool = cue.prepare_calls(Library.data,calls,side,quad,true,{"generic":true})
            var entry := {"layers":cue.layers.size(),"shapes":cue.shape_counts.duplicate(),"skipped":{}}
            for skip in cue.skipped:
                var key := "%s|%s"%[skip.get("type",""),skip.reason]
                entry.skipped[key] = int(entry.skipped.get(key,0))+1
            row.sides["target" if side else "caster"] = entry
            if not usable:
                cue.free()
                continue
            var actor: Node3D = target if side else caster
            cue.tracked_actor = actor
            cue.position = actor.position
            cue.anchor = Vector3.UP*1.2
            cue.flight_goal = target
            cue.flight_goal_point = target.global_position
            cue.flight_goal_offset = Vector3.UP*1.0
            cue.set_meta("start",cue.first_frame/30.0)
            cue.set_meta("widest",{})
            stage.add_child(cue)
            cues.append(cue)
        var total := 0.0
        for cue in cues: total = maxf(total,float(cue.get_meta("start"))+cue.lifetime)
        total = minf(total,6.0)
        var steps := 12
        for step in steps+1:
            # Advance in 1/60 s ticks so trails and carried particles see ordinary frame spacing.
            var until := total*step/float(steps)
            for cue in cues:
                while float(cue.get_meta("clock",0.0)) < until:
                    var clock: float = float(cue.get_meta("clock",0.0))+1.0/60.0
                    cue.set_meta("clock",clock)
                    cue.age = clock-float(cue.get_meta("start"))
                    cue.visible = cue.age >= 0.0 and cue.age < cue.lifetime
                    if cue.visible: cue.draw_frame()
                    await process_frame
                if not cue.visible: continue
                var widest: Dictionary = cue.get_meta("widest")
                for layer in cue.layers:
                    if not layer.node.visible or layer.node.mesh == null: continue
                    var box: AABB = layer.node.global_transform*layer.node.mesh.get_aabb()
                    var key := "%s#%d type %d"%[str(layer.path).get_file(),int(layer.particle_index),int(layer.particle.type)]
                    widest[key] = maxf(float(widest.get(key,0.0)),snappedf(box.size.length(),0.01))
            if not headless:
                await RenderingServer.frame_post_draw
                var file := "a%d-%02d.jpg"%[id,step]
                var image: Image = root.get_texture().get_image()
                image.resize(960,600,Image.INTERPOLATE_BILINEAR)
                image.save_jpg(dest.path_join(file),0.86)
                row.frames.append({"file":file,"seconds":snappedf(until,0.001)})
        for cue in cues:
            var side_name := "target" if cue.phase == "impact" else "caster"
            row.sides[side_name].widestMeters = cue.get_meta("widest")
            row.sides[side_name].neverDrawn = cue.idle_shapes().map(func(item): return "%s %s"%[str(item.path).get_file(),item.type])
            cue.queue_free()
        await process_frame
    report.passed = report.failures.is_empty()
    FileAccess.open(dest.path_join("report.json"),FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    print("Shape render ",JSON.stringify({"failures":report.failures,"actions":report.actions.size()}))
    quit(0 if report.passed else 1)
