extends SceneTree

func _initialize() -> void:
    call_deferred("run")

func run() -> void:
    var project=ProjectSettings.globalize_path("res://../..").simplify_path()
    var output=project.path_join("evidence/client/starter-arc-motion")
    DirAccess.make_dir_recursive_absolute(output)
    var world=Node3D.new()
    root.add_child(world)
    var actor=load(project.path_join("state/conversion-cache/c0101/player-archer.scn")).instantiate()
    world.add_child(actor)
    var motion=preload("res://NativeActionMotion.gd").new()
    actor.add_child(motion)
    var camera=Camera3D.new()
    camera.environment=Environment.new()
    camera.environment.background_mode=Environment.BG_COLOR
    camera.environment.background_color=Color("182329")
    camera.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    camera.environment.ambient_light_color=Color("dee7ee")
    camera.environment.ambient_light_energy=0.85
    camera.fov=37
    world.add_child(camera)
    camera.position=Vector3(1.2,1.65,3.35)
    camera.look_at(Vector3(0,1.04,0))
    var key=DirectionalLight3D.new()
    key.rotation_degrees=Vector3(-32,-22,0)
    key.light_energy=1.35
    world.add_child(key)
    var meta:Dictionary=actor.get_meta("native_asset_manifest")
    var rig:Skeleton3D=actor.get_node(actor.get_meta("skeleton_path"))
    var player:AnimationPlayer=actor.get_node(actor.get_meta("animation_player_path"))
    var nocked=actor.find_child("NockedArrow",true,false) as Node3D
    var sockets={}
    for socket in rig.find_children("*","BoneAttachment3D",true,false):
        if socket.bone_name not in ["n_buki_l","j_buki_sebo_r"]:continue
        var faces=0
        for mesh in socket.find_children("*","MeshInstance3D",true,false):
            faces+=mesh.mesh.get_faces().size()/3
        sockets[str(socket.bone_name)]=faces
    var ok=meta.appearance_items.main_hand==1889 and sockets.get("n_buki_l")==426 and sockets.get("j_buki_sebo_r")==309 and nocked!=null
    var samples=[]
    for part in [["idle",0,0,"idle"],["heavy-draw",97,42,"action_97_cbbp_u_ws_s09"],
                 ["heavy-release",97,78,"action_97_cbbp_u_ws_s09"],["straight-draw",98,32,"action_98_cbbm_ws_h02"],
                 ["straight-release",98,66,"action_98_cbbm_ws_h03"],["venom-draw",100,18,"action_100_cbbm_ws_h01"],
                 ["venom-release",100,82,"action_100_cbbm_ws_h05"],["raging-strikes",101,55,"action_101_cbbm_abl_mosa"],
                 ["renock",97,110,"action_97_cbbp_u_ws_s09"]]:
        if not part[1]:
            player.play("idle")
            player.seek(.5,true)
        else:motion.start(part[1],part[2])
        await process_frame
        await RenderingServer.frame_post_draw
        var frame=root.get_texture().get_image()
        var file=part[0]+".png"
        ok=ok and frame.save_png(output.path_join(file))==OK
        var left=rig.get_bone_global_pose(rig.find_bone("j_te_l")).origin
        var right=rig.get_bone_global_pose(rig.find_bone("j_te_r")).origin
        var arrow_visible=nocked!=null and nocked.is_visible_in_tree()
        var expected_arrow=not part[0] in ["heavy-release","straight-draw","straight-release","venom-release"]
        ok=ok and player.current_animation==part[3] and player.current_animation_position>0 and arrow_visible==expected_arrow
        samples.append({"sourceAction":part[1],"elapsedTicks":part[2],"clip":player.current_animation,
            "nockedArrow":arrow_visible,"leftHand":Array([left.x,left.y,left.z]),"rightHand":Array([right.x,right.y,right.z]),"image":file})
    var draw=Vector3(samples[1].rightHand[0],samples[1].rightHand[1],samples[1].rightHand[2])
    var release=Vector3(samples[2].rightHand[0],samples[2].rightHand[1],samples[2].rightHand[2])
    var traveled=draw.distance_to(release)
    ok=ok and traveled>.035
    FileAccess.open(output.path_join("playback.json"),FileAccess.WRITE).store_string(JSON.stringify({
        "passed":ok,"gpu":RenderingServer.get_video_adapter_name(),"item":1889,"trianglesByAttachment":sockets,
        "rightHandDrawToRelease":traveled,"samples":samples},"  "))
    print("Native archer playback ",ok," ",sockets," right hand displacement ",traveled)
    quit(0 if ok else 1)
