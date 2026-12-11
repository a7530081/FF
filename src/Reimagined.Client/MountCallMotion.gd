extends SkeletonModifier3D

const CACHE = "res://../../state/conversion-cache/mounts/transitions/"
static var timings: Dictionary
var actor: Node3D
var library: AnimationLibrary
var call_id := 0
var started_tick := -1
var start_clock := 0.0
var complete_clock := 0.0
var releasing := false
var pending_board := false
var current_take := ""
var played: Array[String] = []

static func get_motion(rider: Node3D, create: bool):
    if not rider.has_meta("skeleton_path"): return null
    var skeleton: Skeleton3D=rider.get_node(rider.get_meta("skeleton_path"))
    var motion=skeleton.get_node_or_null("MountCallMotion")
    if motion!=null or not create: return motion
    motion=new()
    motion.name="MountCallMotion"
    motion.actor=rider
    var body: String=rider.get_meta("native_asset_manifest",{}).get("race_model","c0101")
    var path=ProjectSettings.globalize_path(CACHE).simplify_path()
    var file=path.path_join(body+"/motions.res")
    if not FileAccess.file_exists(file):
        motion.free()
        return null
    motion.library=load(file)
    if timings.is_empty():
        timings=JSON.parse_string(FileAccess.get_file_as_string(path.path_join("timings.json")))
    skeleton.add_child(motion)
    return motion

func update_state(person: Dictionary, tick: int) -> bool:
    var call=person.get("mountCall")
    var now=Time.get_ticks_msec()
    if call is Dictionary:
        if started_tick!=int(call.startedAt):
            call_id=int(call.mountId)
            started_tick=int(call.startedAt)
            start_clock=now-(tick-started_tick)*1000.0/60.0
            complete_clock=now+(int(call.completesAt)-tick)*1000.0/60.0
            releasing=false
            pending_board=false
            played.clear()
            active=true
            preload("FieldRider.gd").set_weapon_pose(actor,true)
        return false
    if call_id==0: return false
    if int(person.mountId)!=call_id or person.driver!=null:
        reset()
        return false
    releasing=true
    var airborne=float(person.altitude)>.01 or person.get("jump") is Dictionary
    if not airborne and now<complete_clock+1000.0*float(timings["13302"]): return true
    pending_board=not airborne
    active=false
    current_take=""
    call_id=0
    started_tick=-1
    return false

func reset() -> void:
    call_id=0
    started_tick=-1
    pending_board=false
    releasing=false
    current_take=""
    active=false
    if not actor.has_meta("riding_parent"): preload("FieldRider.gd").set_weapon_pose(actor,false)

func _process_modification() -> void:
    if call_id==0: return
    var now=Time.get_ticks_msec()
    var duration=float(timings["13300"])
    var elapsed=maxf(0,(now-start_clock)/1000.0)
    var clip_name="cbnp_x_mt_1"
    if releasing:
        clip_name="cbnp_x_mt_3"
        elapsed=maxf(0,(now-complete_clock)/1000.0)
    elif elapsed>=duration:
        clip_name="cbnp_x_mt_2lp"
        elapsed=fmod(elapsed-duration,float(timings["13301"]))
    var clip=library.get_animation(clip_name)
    if clip==null: return
    if current_take!=clip_name:
        played.append(clip_name)
        current_take=clip_name
    # Only the bones present in the partial PAP override the current locomotion.
    var skeleton=get_skeleton()
    var seconds=minf(elapsed,clip.length)
    for i in clip.get_track_count():
        var path=clip.track_get_path(i)
        if path.get_subname_count()!=1: continue
        var bone=skeleton.find_bone(path.get_subname(0))
        if bone<0: continue
        match clip.track_get_type(i):
            Animation.TYPE_ROTATION_3D: skeleton.set_bone_pose_rotation(bone,clip.rotation_track_interpolate(i,seconds))
            Animation.TYPE_POSITION_3D: skeleton.set_bone_pose_position(bone,clip.position_track_interpolate(i,seconds))
            Animation.TYPE_SCALE_3D: skeleton.set_bone_pose_scale(bone,clip.scale_track_interpolate(i,seconds))
