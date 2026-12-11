extends RefCounted

# Mounts in the seamless field world (state.world), with the legacy field's mount presentation: the converted
# mount scene (state/conversion-cache/mounts/<id>/mount.scn), the rider on the seat bind of its original
# c0101 PAP (FieldRider.attach), the mount's own ground move/idle loop and the rider seat clips.
#
# Source of truth: world.self.mountId / movement ("foot"|"mount"|"flight"), world.companions[].riding and .mountId (the
# authority's own mount per rider, rule companion-mount-v1) and world.self.mountCall (summon call with its rider list).
# Not presented: the take-off/landing state (flight shows as the ground mount; movement "flight" is not presented).
# The rider is reparented onto the mount's seat socket, so the drawn feet position of a rider is the mount's:
# use drawn_position(), never actors[id].position, for anything that follows the character.

const FieldRider = preload("FieldRider.gd")
const FootJumpMotion = preload("FootJumpMotion.gd")
const MountCallMotion = preload("MountCallMotion.gd")

var host: Node
var mounts: Dictionary = {}        # rider id -> mount node
var mount_ids: Dictionary = {}     # rider id -> mount id
var events: Array = []             # evidence: {ms, event, rider, mountId, ok}
var missing_scene: Dictionary = {} # mount id -> true (no converted scene: gap, nothing drawn)
var calling := false               # self.mountCallCompletesAt present (summon in progress)
var call_events: Dictionary = {}   # "rider@startedAt" -> true (evidence that a summon call reached a rider)

func _log(event: String, rider: String, mount_id: int, ok: bool = true) -> void:
    events.append({"ms": Time.get_ticks_msec(), "event": event, "rider": rider, "mountId": mount_id, "ok": ok})
    if events.size() > 200: events.pop_front()

func riding(id: String) -> bool:
    return mounts.has(id) and is_instance_valid(mounts[id])

# Called with every state that carries a world (after the actors exist).
# Mount ids: world.self.mountId for the leader and world.companions[].mountId for each riding companion (rule
# companion-mount-v1; an authority that sends no mountId on a companion shows the leader's mount there, the old behaviour).
# The summon call (world.self.mountCall {characterId, mountId, startedAt, completesAt, riders}) plays MountCallMotion on every rider
# on foot while it runs; when it completes the rider boards through the legacy field's release clip (finish_on_foot / pending_board).
func sync(world: Dictionary) -> void:
    var me = world.get("self")
    if not me is Dictionary: return
    calling = me.get("mountCallCompletesAt") != null
    var wanted: Dictionary = {}
    var leader_mount := int(me.get("mountId", 0))
    var leader_id := str(me.get("id", ""))
    if leader_mount > 0: wanted[leader_id] = leader_mount
    var companion_ids: Array = []
    for companion in world.get("companions", []):
        var cid := str(companion.id)
        companion_ids.append(cid)
        var own_mount := int(companion.get("mountId", leader_mount)) if companion.has("mountId") else leader_mount
        if bool(companion.get("riding", false)) and own_mount > 0: wanted[cid] = own_mount
    var call = me.get("mountCall")
    var hold_on_foot: Dictionary = {}
    var tick := int(world.get("serverTick", 0))
    var riders: Array = [leader_id] + companion_ids
    for id in riders:
        var node: Node3D = host.actors.get(id)
        if node == null: continue
        var rides_call: bool = call is Dictionary and (call.get("riders", []) as Array).has(id)
        var motion = MountCallMotion.get_motion(node, rides_call)
        if motion == null: continue
        var person := {"mountCall": call if rides_call else null, "mountId": int(wanted.get(id, 0)), "driver": null,
            "altitude": float(me.get("altitude", 0.0)) if id == leader_id else 0.0, "jump": me.get("jump") if id == leader_id else null}
        if rides_call and int(call.get("mountId", 0)) > 0: person["callMountId"] = int(call.mountId)
        if motion.update_state(person, tick):
            hold_on_foot[id] = true        # the release clip of the call still plays on foot
            wanted.erase(id)
        if rides_call and not call_events.has(id + "@" + str(call.get("startedAt", 0))):
            call_events[id + "@" + str(call.get("startedAt", 0))] = true
            _log("mount-call", id, int(call.get("mountId", 0)))
    for id in mounts.keys():
        if not wanted.has(id) or int(mount_ids.get(id, 0)) != int(wanted[id]) or not is_instance_valid(host.actors.get(id)): dismount(id)
    for id in wanted:
        if not mounts.has(id) and host.actors.has(id):
            if mount(id, int(wanted[id])):
                var rider: Node3D = host.actors.get(id)
                var motion = MountCallMotion.get_motion(rider, false)
                if motion != null and motion.pending_board:
                    motion.pending_board = false
                    FieldRider.start_boarding(rider, motion.library, int(wanted[id]), 0)

func mount(id: String, mount_id: int) -> bool:
    if missing_scene.has(mount_id): return false
    var rider: Node3D = host.actors.get(id)
    if rider == null: return false
    var path: String = host.project_root.path_join("state/conversion-cache/mounts/%d/mount.scn" % mount_id)
    if not FileAccess.file_exists(path):
        missing_scene[mount_id] = true
        _log("no-converted-scene", id, mount_id, false)
        return false
    var vehicle: Node3D = load(path).instantiate()
    vehicle.set_meta("mount_id", mount_id)
    host.add_child(vehicle)
    vehicle.position = rider.position
    vehicle.rotation.y = rider.rotation.y
    FieldRider.size_mount(vehicle, mount_id, str(rider.get_meta("native_asset_manifest", {}).get("race_model", "c0101")))
    if not FieldRider.attach(vehicle, rider, mount_id, 0):
        vehicle.queue_free()
        missing_scene[mount_id] = true
        _log("attach-failed", id, mount_id, false)
        return false
    mounts[id] = vehicle
    mount_ids[id] = mount_id
    rider.set_meta("world_mount", true)
    _log("mounted", id, mount_id)
    return true

func dismount(id: String) -> void:
    var vehicle: Node3D = mounts.get(id)
    var rider: Node3D = host.actors.get(id)
    if is_instance_valid(rider):
        if rider.has_meta("riding_parent"): FieldRider.detach(rider)
        rider.remove_meta("world_mount")
        if is_instance_valid(vehicle): rider.position = vehicle.position
    if is_instance_valid(vehicle): vehicle.queue_free()
    _log("dismounted", id, int(mount_ids.get(id, 0)))
    mounts.erase(id)
    mount_ids.erase(id)

func clear() -> void:
    for id in mounts.keys(): dismount(id)

# Feet position the character is drawn at: the mount's while riding, the actor's otherwise.
func drawn_position(id: String) -> Vector3:
    if riding(id): return FootJumpMotion.ground_position(mounts[id])
    var node: Node3D = host.actors.get(id)
    return node.position if node != null else Vector3.ZERO

# Per-frame placement of a riding character: moves the mount (the rider follows its seat). Returns false when not riding.
func place(id: String, feet: Vector3, moving: bool, facing: float, delta: float) -> bool:
    if not riding(id): return false
    var vehicle: Node3D = mounts[id]
    FootJumpMotion.place(vehicle, feet, moving)
    if not is_nan(facing): vehicle.rotation.y = lerp_angle(vehicle.rotation.y, facing, 1.0 - exp(-delta * 18.0))
    host._play(vehicle, "cbnm_02f_lp0" if moving else "cbnm_id0")
    var rider: Node3D = host.actors.get(id)
    if is_instance_valid(rider): FieldRider.update_motion(rider, moving, false)
    return true
