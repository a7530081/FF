extends SceneTree

const Test=preload("res://ClientTestInput.gd")
const Motion=preload("res://MountCallMotion.gd")
var client
var person_id: String
var fixture
var folder: String
var camera=Camera3D.new()
var checks={}
var scenarios={}
var peer
var guest: String

func _initialize(): verify.call_deferred()

func circle_camera(wide: bool=false) -> void:
    var me=client.state.field.people.filter(func(p):return p.id==person_id)[0]
    var center=client.field_world._feet(me)+Vector3(0,1.35,0)
    var offset=Vector3(3.0,.85,-3.8)
    if wide and client.field_world.vehicles.has(person_id):
        var mount=client.field_world.vehicles[person_id]
        var actor=client.actors[person_id]
        if actor.has_meta("riding_parent"):
            center=actor.global_position+Vector3.UP*.65
        offset=offset.normalized()*clampf(float(mount.get_meta("camera_distance"))*.42,5.2,7.2)
    camera.position=center+offset
    camera.look_at(center)

func record(name: String, mount: int, walking: bool, film: bool=true) -> void:
    client.field_world.shortcut(KEY_M)
    var button=client.panel.get_node("MountNotebook").buttons[mount]
    await Test.click(client,button)
    if client.field_world.travel_open: client.field_world.shortcut(KEY_ESCAPE)
    if walking: await client._command("field-move",{"x":.20,"z":0})
    var actor: Node3D=client.actors[person_id]
    var player=actor.get_node(actor.get_meta("animation_player_path"))
    var skeleton=actor.get_node(actor.get_meta("skeleton_path"))
    var ankle=skeleton.find_bone("j_asi_a_r")
    var photos: Array[Image]=[]
    var samples=[]
    var phases={}
    var start=Time.get_ticks_msec()
    var stopped=false
    var took_boarding_photo=false
    while Time.get_ticks_msec()-start<3100:
        circle_camera(not film)
        await RenderingServer.frame_post_draw
        var elapsed=Time.get_ticks_msec()-start
        if walking and not stopped and elapsed>750:
            stopped=true
            client._command("field-move",{"x":0,"z":0})
        if not samples.is_empty() and elapsed-samples.back().ms<76: continue
        var person=client.state.field.people.filter(func(p):return p.id==person_id)[0]
        var body=str(player.current_animation)
        var motion=Motion.get_motion(actor,false)
        var overlay=motion.current_take if motion!=null else ""
        var stage=overlay if not overlay.is_empty() else body
        phases[stage]=true
        if film:
            var image=root.get_texture().get_image()
            var mid=image.get_size()/2
            var pic=image.get_region(Rect2i(mid-Vector2i(460,355),Vector2i(920,710)))
            pic.resize(700,540,Image.INTERPOLATE_LANCZOS)
            photos.append(pic)
        elif not took_boarding_photo and body.begins_with("mount_entry/") and player.current_animation_position>.15:
            took_boarding_photo=root.get_texture().get_image().save_png(folder.path_join(name+".png"))==OK
        samples.append({"ms":elapsed,"overlay":overlay,"body":body,"mount":int(person.mountId),
            "moving":person.moving,"x":person.x,"z":person.z,"onSeat":actor.has_meta("riding_parent"),
            "legAngle":snappedf(skeleton.get_bone_pose_rotation(ankle).get_angle(),.0001)})
    for i in photos.size(): photos[i].save_png(str(fixture.frames).path_join("%s-%03d.png"%[name,i]))
    scenarios[name]=samples
    for key in ["cbnp_x_mt_1","cbnp_x_mt_2lp","cbnp_x_mt_3","mount_entry/board_%d_0"%mount,"rider/cbnm_mt_id0"]:
        checks[name+"/"+key]=phases.has(key)
    checks[name+"/upper-only"]=samples.any(func(s):return s.overlay=="cbnp_x_mt_1" and s.body==("move_forward" if walking else "idle"))
    checks[name+"/on-foot-release"]=samples.any(func(s):return s.overlay=="cbnp_x_mt_3" and not s.onSeat)
    checks[name+"/native-driver-seat"]=actor.has_meta("riding_seat") and actor.get_meta("riding_seat")==0 and actor.get_parent().bone_name=="n_mount"
    if not film: checks[name+"/boarding-screenshot"]=took_boarding_photo
    if walking:
        var legs=samples.filter(func(s):return s.overlay!="" and s.body=="move_forward").map(func(s):return s.legAngle)
        checks[name+"/walking-legs"]=legs.size()>1 and legs.max()-legs.min()>.01

func guest_command(kind: String,args: Dictionary={}) -> Dictionary:
    return await peer.request("/api/command",{"requestId":peer.operation_id(),"characterId":guest,"kind":kind,"args":args})

func verify():
    fixture=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    person_id=fixture.character
    client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    await process_frame
    folder=client.project_root.path_join("evidence/client/travel/mount-transitions")
    DirAccess.make_dir_recursive_absolute(folder)
    client.automated_check=true
    client.api.base_url=fixture.url
    client.api.token=fixture.token
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for ability in client.catalog.abilities: client.abilities[ability.id]=ability
    await client._choose_character(person_id)
    await client._command("field-enter",{"zoneId":140})
    root.add_child(camera)
    camera.fov=49
    camera.current=true
    await record("moving-unicorn",15,true)
    await client._command("field-dismount")
    await record("chocobo-carriage",222,false,false)
    await client._command("field-dismount")
    await record("cruise-chaser",247,false,false)
    await client._command("field-dismount")
    await record("garlond-driver",318,false)
    peer=preload("res://Authority.gd").new()
    root.add_child(peer)
    peer.base_url=fixture.url
    var auth=await peer.request("/api/session",{})
    peer.token=auth.token
    var c=await peer.request("/api/characters",{"requestId":peer.operation_id(),"name":"共乘測試員","jobId":"THM"})
    guest=c.career.characterId
    await guest_command("field-enter",{"zoneId":140})
    await client._command("field-boarding",{"open":true})
    var boarded=await guest_command("field-board",{"driverId":person_id})
    await client._poll()
    for i in 25:
        if client.field_world.riders.has(guest): break
        await create_timer(.1).timeout
    checks["guest/seat"]=boarded.get("accepted",false) and client.field_world.riders.has(guest)
    if checks["guest/seat"]:
        var actor=client.actors[guest]
        var player=actor.get_node(actor.get_meta("animation_player_path"))
        checks["guest/original-passenger"]=actor.get_meta("riding_seat")==1 and player.current_animation=="rider/cbnm_mt_id0"
        checks["guest/no-driver-call"]=Motion.get_motion(actor,false)==null and not actor.has_meta("boarding_until")
        circle_camera()
        await RenderingServer.frame_post_draw
        root.get_texture().get_image().save_png(folder.path_join("passenger.png"))
    await client._command("field-dismount")
    await client._command("field-mount",{"mountId":15})
    await create_timer(.17).timeout
    var cancelled=Motion.get_motion(client.actors[person_id],false)
    checks["cancel/started"]=cancelled!=null and cancelled.call_id==15
    await client._command("field-dismount")
    await create_timer(1.1).timeout
    checks["cancel/no-lingering-pose"]=cancelled.call_id==0 and not cancelled.active and not client.actors[person_id].has_meta("riding_parent")
    await client._command("field-mount",{"mountId":15})
    for i in 40:
        await create_timer(.05).timeout
        if client.state.field.people.any(func(p):return p.id==person_id and int(p.mountId)==15): break
    checks["early-jump/still-releasing"]=cancelled.releasing and cancelled.call_id==15
    await client._command("jump",{"automaticTakeoff":false})
    checks["early-jump/vehicle-visible"]=client.field_world.vehicles.has(person_id) and client.field_world.vehicles[person_id].visible
    checks["early-jump/rider-attached"]=client.actors[person_id].has_meta("riding_parent") and not cancelled.active
    var f=FileAccess.open(folder.path_join("check.json"),FileAccess.WRITE)
    f.store_string(JSON.stringify({"checks":checks,"scenarios":scenarios,"films":["moving-unicorn","garlond-driver"],
        "camera":"Inspection camera on the live field scene."},"  "))
    f.close()
    print(checks)
    quit(1 if false in checks.values() else 0)
