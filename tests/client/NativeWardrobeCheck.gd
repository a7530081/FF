extends SceneTree

func _initialize() -> void:
    call_deferred("verify")

func verify() -> void:
    var project:=OS.get_cmdline_user_args()[0]
    var dresser=load(project+"/src/Reimagined.Client/NativeWardrobe.gd").new()
    dresser.configure(project)
    var view:=SubViewport.new()
    view.size=Vector2i(560,560)
    view.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    view.own_world_3d=true
    root.add_child(view)
    var camera:=Camera3D.new()
    view.add_child(camera)
    camera.position=Vector3(-2.2,1.45,2.85)
    camera.look_at(Vector3(0,1.0,0))
    camera.fov=42
    var env:=WorldEnvironment.new()
    var settings:=Environment.new()
    settings.background_mode=Environment.BG_COLOR
    settings.background_color=Color("#232a38")
    settings.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    settings.ambient_light_color=Color.WHITE
    settings.ambient_light_energy=0.9
    env.environment=settings
    view.add_child(env)
    var light:=DirectionalLight3D.new()
    light.rotation_degrees=Vector3(-30,-30,0)
    view.add_child(light)
    var actor: Node3D=load(project+"/state/conversion-cache/c0101/player-starter.scn").instantiate()
    view.add_child(actor)
    for animation in actor.find_children("*","AnimationPlayer",true,false):
        if animation.has_animation("idle"):
            animation.play("idle")
            animation.advance(.65)
        animation.pause()
    var verified:=0
    var failures: Array=[]
    for id in dresser.manifest:
        var slot: String=dresser.manifest[id].slot
        dresser.dress(actor,{slot:id},{})
        if actor.get_meta("native_worn_items",{}).get(slot,"")!=id:
            failures.append(id)
            continue
        var equipped: Node3D=actor.get_meta("wardrobe_nodes")[0]
        var meshes=equipped.find_children("*","MeshInstance3D",true,false)
        if meshes.is_empty(): failures.append(id)
        elif not equipped is BoneAttachment3D and not meshes[0].get_node_or_null(meshes[0].skeleton) is Skeleton3D:
            failures.append(id)
        else: verified+=1
    dresser.dress(actor,{},{})
    await process_frame
    await process_frame
    await RenderingServer.frame_post_draw
    var before:=view.get_texture().get_image()
    var gear={"weapon":"item.2106","body":"item.3007"}
    var look={"head":"item.2655.d5","boots":"item.3770.d9"}
    dresser.dress(actor,gear,look)
    await process_frame
    await process_frame
    await RenderingServer.frame_post_draw
    var after:=view.get_texture().get_image()
    var changed:=0
    for y in before.get_height():
        for x in before.get_width():
            var a:=before.get_pixel(x,y)
            var b:=after.get_pixel(x,y)
            if absf(a.r-b.r)+absf(a.g-b.g)+absf(a.b-b.b)>.10: changed+=1
    var pair:=Image.create_empty(1120,560,false,before.get_format())
    pair.blit_rect(before,Rect2i(0,0,560,560),Vector2i.ZERO)
    pair.blit_rect(after,Rect2i(0,0,560,560),Vector2i(560,0))
    pair.save_png(project+"/evidence/client/quest-gear-before-after.png")
    var display: Dictionary=actor.get_meta("native_worn_items")
    var menu_checks:=check_menu(project)
    var report:={"verifiedPackedItems":verified,"failed":failures,"manifestCount":dresser.manifest.size(),
        "pixelsChanged":changed,"sampleWorn":display,"equipment":gear,"appearanceOverrides":look,"gearMenu":menu_checks}
    var file:=FileAccess.open(project+"/evidence/client/quest-gear-render.json",FileAccess.WRITE)
    file.store_string(JSON.stringify(report,"  "))
    file.close()
    print(JSON.stringify(report))
    quit(0 if failures.is_empty() and verified>0 and changed>600 and display.size()==4 and menu_checks.passed else 1)

func check_menu(project: String) -> Dictionary:
    var items: Dictionary=JSON.parse_string(FileAccess.get_file_as_string(project+"/data/jobs/quest-rewards.json"))
    var source: Dictionary=JSON.parse_string(FileAccess.get_file_as_string(project+"/data/jobs/job-quests.json"))
    items.jobQuests=source.jobQuests
    var person={"selectedJobId":"THM","gil":103,"wardrobe":["item.2106"],"ownedEquipment":["item.2106"],
        "equipment":{},"wornAppearances":{},"inventory":{"item.2106":1},"pendingRewardChoices":[65883]}
    var menu=load(project+"/src/Reimagined.Client/GearRoom.gd").new()
    root.add_child(menu)
    menu.hide()
    var sent: Array=[]
    menu.command_requested.connect(func(kind,args): sent.append({"kind":kind,"args":args}))
    menu.build({"equipment":[]},items,person,5)
    var choices: Array=menu.details.find_children("*","Button",true,false)
    var icons:=0
    for choice in choices:
        if choice.icon: icons+=1
    if not choices.is_empty(): choices[0].pressed.emit()
    for index in [0,1]:
        menu.category.select(index)
        menu._list(index)
        var actions: Array=menu.details.find_children("*","Button",true,false)
        if actions.size()==1: actions[0].pressed.emit()
    var ok: bool=choices.size()==5 and icons==5 and sent.size()==3 and sent[0].kind=="quest-reward-choose" and sent[0].args.questId==65883 and sent[1].kind=="equip" and sent[2].kind=="wardrobe"
    menu.free()
    return {"passed":ok,"nativeIcons":icons,"commands":sent}
