extends RefCounted

static var seat_data: Dictionary={}
static var body_scales: Dictionary={}

static func size_mount(mount_actor: Node3D,mount_id: int,driver_body: String) -> void:
    if body_scales.is_empty():
        var file=ProjectSettings.globalize_path("res://../../config/travel/mount-body-scales.json").simplify_path()
        if FileAccess.file_exists(file): body_scales=JSON.parse_string(FileAccess.get_file_as_string(file)).mounts
    var factor=float(body_scales.get(str(mount_id),{}).get("scaleByModel",{}).get(driver_body,1.0))
    if not mount_actor.has_meta("native_base_scale"): mount_actor.set_meta("native_base_scale",mount_actor.scale)
    mount_actor.scale=mount_actor.get_meta("native_base_scale")*factor
    mount_actor.set_meta("driver_body_scale",factor)

static func set_weapon_pose(rider: Node3D,mounted: bool) -> void:
    for socket in rider.find_children("*","BoneAttachment3D",true,false):
        if not (socket.has_meta("equipped_weapon") or socket.bone_name in ["n_buki_l","n_buki_r","j_buki_sebo_r"] or str(socket.name).begins_with("WeaponSocket")): continue
        if mounted:
            if not socket.has_meta("before_mount"): socket.set_meta("before_mount",socket.visible)
            socket.hide()
        elif socket.has_meta("before_mount"):
            socket.visible=socket.get_meta("before_mount")
            socket.remove_meta("before_mount")

static func attach(mount_actor: Node3D,rider: Node3D,mount_id: int,seat: int=0) -> bool:
    if not is_instance_valid(mount_actor) or not is_instance_valid(rider) or not rider.has_meta("animation_player_path"): return false
    var cache=ProjectSettings.globalize_path("res://../../state/conversion-cache/mounts/").simplify_path()
    var index=cache.path_join("riders.json")
    if seat_data.is_empty() and FileAccess.file_exists(index): seat_data=JSON.parse_string(FileAccess.get_file_as_string(index))
    var seats: Array=seat_data.get(str(mount_id),[])
    if seat<0 or seat>=seats.size(): return false
    var row: Dictionary=seats[seat]
    var rigs=mount_actor.find_children("*","Skeleton3D",true,false)
    if rigs.is_empty(): return false
    var rig: Skeleton3D=rigs[0]
    var bone: String=row.bind.bone
    if rig.find_bone(bone)<0: return false
    var socket_name="RiderSeat%d" % seat
    var existing=rig.get_node_or_null(socket_name)
    if existing!=null: return rider.get_parent()==existing
    var path: String=cache.path_join(row.library)
    var body: String=rider.get_meta("native_asset_manifest",{}).get("race_model","c0101")
    if body!="c0101":
        var body_library=path.get_base_dir().path_join(body).path_join("motions.res")
        if FileAccess.file_exists(body_library): path=body_library
    var library=load(path) as AnimationLibrary
    if library==null or not library.has_animation("cbnm_mt_id0"): return false
    if rider.has_meta("riding_parent"): detach(rider)
    var previous=rider.get_parent()
    if previous==null: return false
    var socket=BoneAttachment3D.new()
    socket.name=socket_name
    socket.bone_name=bone
    rig.add_child(socket)
    rider.set_meta("riding_parent",weakref(previous))
    rider.set_meta("riding_mount",weakref(mount_actor))
    rider.set_meta("riding_previous_scale",rider.scale)
    rider.reparent(socket,false)
    var at: Array=row.bind.position
    var angles: Array=row.bind.rotation
    rider.transform=Transform3D(Basis.from_euler(Vector3(angles[0],angles[1],angles[2])),Vector3(at[0],at[1],at[2]))
    var factor=float(mount_actor.get_meta("driver_body_scale",1.0))
    rider.set_meta("seat_scale_factor",factor)
    rider.scale=rider.get_meta("riding_previous_scale")/factor
    rider.set_meta("riding_seat",seat)
    rider.set_meta("riding_motion_library",path)
    set_weapon_pose(rider,true)
    var player: AnimationPlayer=rider.get_node(rider.get_meta("animation_player_path"))
    player.stop()
    for clip in library.get_animation_list(): library.get_animation(clip).loop_mode=Animation.LOOP_LINEAR
    player.add_animation_library("rider",library)
    update_motion(rider,false,false)
    player.advance(0.0)
    return true

static func start_boarding(rider: Node3D,motions: AnimationLibrary,mount_id: int,seat: int) -> void:
    var key="board_%d_%d"%[mount_id,seat]
    if not motions.has_animation(key): return
    var player: AnimationPlayer=rider.get_node(rider.get_meta("animation_player_path"))
    if not player.has_animation_library("mount_entry"): player.add_animation_library("mount_entry",motions)
    player.play("mount_entry/"+key,0.0)
    player.advance(0.0)
    rider.set_meta("boarding_until",Time.get_ticks_msec()+roundi(1000*motions.get_animation(key).length))

static func update_motion(rider: Node3D,moving: bool,flying: bool,jump_phase: String="") -> void:
    if not rider.has_meta("riding_parent"): return
    var player: AnimationPlayer=rider.get_node(rider.get_meta("animation_player_path"))
    if rider.has_meta("boarding_until"):
        if Time.get_ticks_msec()<int(rider.get_meta("boarding_until")) and not flying and jump_phase.is_empty(): return
        rider.remove_meta("boarding_until")
    var options: Array[String]=[]
    if not jump_phase.is_empty(): options.append("cbnm_mt_jump_lp0")
    if flying: options.append("cbnm_fmt_02f_lp0" if moving else "cbnm_fmt_id0")
    if moving: options.append("cbnm_mt_02f_lp0")
    options.append("cbnm_mt_id0")
    for clip in options:
        var name="rider/"+clip
        if player.has_animation(name):
            if player.current_animation!=name: player.play(name,0.08)
            return

static func detach(rider: Node3D) -> void:
    if not is_instance_valid(rider) or not rider.has_meta("riding_parent"): return
    var previous=rider.get_meta("riding_parent").get_ref()
    var mount_actor=rider.get_meta("riding_mount").get_ref()
    var socket=rider.get_parent()
    var player: AnimationPlayer=rider.get_node(rider.get_meta("animation_player_path"))
    player.stop()
    if player.has_animation_library("rider"): player.remove_animation_library("rider")
    if player.has_animation_library("mount_entry"): player.remove_animation_library("mount_entry")
    if rider.has_meta("boarding_until"): rider.remove_meta("boarding_until")
    if player.has_animation("idle"): player.play("idle",0.0)
    if not is_instance_valid(previous): previous=rider.get_tree().current_scene
    rider.reparent(previous,true)
    if is_instance_valid(mount_actor): rider.global_transform=mount_actor.global_transform.orthonormalized()
    rider.scale=rider.get_meta("riding_previous_scale")
    set_weapon_pose(rider,false)
    for key in ["riding_parent","riding_mount","riding_previous_scale","riding_seat","riding_motion_library","seat_scale_factor"]: rider.remove_meta(key)
    socket.get_parent().remove_child(socket)
    socket.queue_free()
