extends SceneTree

const Jump=preload("res://NativeJump.gd")
const Rider=preload("res://FieldRider.gd")
const PHASES=["jump_start","jump_loop","jump_land"]
const PEOPLE=["c0101/player-starter.scn","c0101/player-conjurer.scn","c0101/player-marauder.scn"]
var results={}
var problems=[]
var stage=Node3D.new()
var camera=Camera3D.new()
var cache: String
var out: String

func _initialize() -> void: call_deferred("run")

func check(condition: bool, label: String) -> void:
    if not condition: problems.append(label)

func capture(label: String) -> void:
    if DisplayServer.get_name()=="headless": return
    await RenderingServer.frame_post_draw
    await RenderingServer.frame_post_draw
    check(root.get_texture().get_image().save_png(out.path_join(label+".png"))==OK,"screenshot "+label)

func examine(actor: Node3D, key: String, phase: String) -> void:
    var player: AnimationPlayer=actor.get_node(actor.get_meta("animation_player_path"))
    check(Jump.set_phase(actor,phase) and Jump.is_active(actor),key+" starts "+phase)
    var clip=player.current_animation
    var anim=player.get_animation(clip)
    var rig: Skeleton3D=actor.find_children("*","Skeleton3D",true,false)[0]
    var poses=[]
    player.advance(.06)
    player.seek(0.0,true)
    for bone in rig.get_bone_count(): poses.append(rig.get_bone_pose(bone))
    var root_bones={}
    for bone in rig.get_bone_count():
        if rig.get_bone_parent(bone)<0 or str(rig.get_bone_name(bone)) in ["n_root","n_hara","j_kosi","n_mount","n_mount_a","j_asi_d_l","j_asi_d_r"]:
            root_bones[str(rig.get_bone_name(bone))]={"startY":rig.get_bone_global_pose(bone).origin.y}
    player.seek(anim.length*.65,true)
    var changed=0
    for bone in rig.get_bone_count():
        if not rig.get_bone_pose(bone).is_equal_approx(poses[bone]): changed+=1
    var current=player.current_animation_position
    check(changed>0 and anim.get_track_count()>0,key+" has animated bones in "+phase)
    check(Jump.set_phase(actor,phase,true) and is_equal_approx(player.current_animation_position,current),key+" retains "+phase)
    var entry={"papClip":clip,"durationSeconds":anim.length,"tracks":anim.get_track_count(),"movingBonesAt65Percent":changed}
    for name in root_bones: root_bones[name].sampleY=rig.get_bone_global_pose(rig.find_bone(name)).origin.y
    entry.boneHeightMeters=root_bones
    results[key][phase]=entry
    player.pause()

func camera_for(eye: Vector3,target: Vector3) -> void:
    camera.position=eye
    camera.look_at(target)

func run() -> void:
    var project=ProjectSettings.globalize_path("res://../..").simplify_path()
    cache=project+"/state/conversion-cache/"
    out=project+"/evidence/client/travel/jump"
    DirAccess.make_dir_recursive_absolute(out)
    root.add_child(stage)
    stage.add_child(camera)
    camera.fov=40
    var ambient=WorldEnvironment.new()
    ambient.environment=Environment.new()
    ambient.environment.background_mode=Environment.BG_COLOR
    ambient.environment.background_color=Color("2c3542")
    ambient.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    ambient.environment.ambient_light_color=Color.WHITE
    ambient.environment.ambient_light_energy=.85
    stage.add_child(ambient)
    var light=DirectionalLight3D.new()
    light.rotation_degrees=Vector3(-30,-35,0)
    stage.add_child(light)
    var actors=[]
    var jobs=["THM","CNJ","MRD"]
    camera_for(Vector3(1.55,1.35,5.0),Vector3(0,1,0))
    for i in PEOPLE.size():
        var actor=load(cache+PEOPLE[i]).instantiate()
        actor.position.x=(i-1)*1.65
        stage.add_child(actor)
        actors.append(actor)
        results[jobs[i]]={}
    for phase in PHASES:
        for i in actors.size(): examine(actors[i],jobs[i],phase)
        await capture("starter-"+phase)
    for actor in actors:
        check(not Jump.set_phase(actor,"") and not Jump.is_active(actor),"actor releases jump control")
        Jump.set_phase(actor,"jump_loop",false,.42)
        var animation_player=actor.get_node(actor.get_meta("animation_player_path"))
        check(is_equal_approx(animation_player.current_animation_position,.42),"late airborne snapshot resumes at its phase time")
        actor.free()
    var rides=JSON.parse_string(FileAccess.get_file_as_string(project+"/config/travel/mounts.json"))
    for row in rides.mounts:
        var key=str(int(row.id))
        var model=load(cache+"mounts/"+key+"/mount.scn").instantiate()
        model.set_meta("mount_id",int(row.id))
        stage.add_child(model)
        var seats=[]
        for index in int(row.seatCount):
            var person=load(cache+PEOPLE[index%PEOPLE.size()]).instantiate()
            stage.add_child(person)
            check(Rider.attach(model,person,int(row.id),index),key+" attaches seat "+str(index))
            seats.append(person)
        if key=="15": camera_for(Vector3(3.8,2.5,4),Vector3(0,1.45,0))
        elif key=="222": camera_for(Vector3(8.4,4.4,5.4),Vector3(0,2.0,-.3))
        elif key=="247": camera_for(Vector3(15,11,19),Vector3(0,6.8,0))
        else: camera_for(Vector3(3.5,2.7,3),Vector3(0,.88,0))
        results[key]={"name":row.name}
        for phase in PHASES:
            examine(model,key,phase)
            var riding=[]
            for index in seats.size():
                var person=seats[index]
                Rider.update_motion(person,false,false,phase)
                var player: AnimationPlayer=person.get_node(person.get_meta("animation_player_path"))
                var expected="rider/cbnm_mt_jump_lp0" if key=="318" and index==0 else "rider/cbnm_mt_id0"
                check(player.current_animation==expected and person.get_parent() is BoneAttachment3D,key+" seat "+str(index)+" "+phase)
                riding.append({"seat":index,"clip":player.current_animation,"seatBone":str(person.get_parent().bone_name)})
            results[key][phase]["seats"]=riding
            if phase=="jump_loop": await capture("mount-"+key+"-air")
        Jump.set_phase(model,"")
        for person in seats:
            Rider.detach(person)
            person.free()
        model.free()
    var capture_kind="headless" if DisplayServer.get_name()=="headless" else "gpu"
    var report={"passed":problems.is_empty(),"problems":problems,"subjects":results,"gpu":RenderingServer.get_video_adapter_name(),
        "scope":"Normal playable native PackedScenes and rider libraries. Poses and seat sockets are sampled independently of the movement simulation."}
    FileAccess.open(out.path_join("motion-"+capture_kind+".json"),FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    print("NATIVE JUMP ",problems)
    quit(0 if problems.is_empty() else 1)
