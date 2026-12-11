extends RefCounted

# Field fights (seamless world): when a fight starts and the player has not touched the camera for GRACE_MS,
# the orbit camera eases its yaw until the fight target lies inside a comfortable cone of the view direction.
# The player always wins: any right-press/drag, wheel, middle click or Home (OrbitCamera.last_user_input_ms)
# before the fight skips the assist, and the same input during it ends it for this fight, with no snap back.
# Yaw is changed through OrbitCamera.yaw_delta, the value the movement mapping (to_world) also uses, so W keeps
# walking away from the camera as it turns. While the player is walking (held input) nothing is moved.

const GRACE_MS := 4000
const TIMEOUT_MS := 5000
const CONE := deg_to_rad(22.0)          # target within this angle of the view direction counts as framed
const EASE_RATE := deg_to_rad(75.0)     # maximum yaw speed, radians per second

var was_in_combat := false
var active := false
var started_ms := 0
var events: Array = []                  # evidence: {ms, event, ...}
var yaw_moved := 0.0                    # total radians eased in the current fight

func _log(event: String, extra: Dictionary = {}) -> void:
    var row := {"ms": Time.get_ticks_msec(), "event": event}
    row.merge(extra)
    events.append(row)
    if events.size() > 100: events.pop_front()

# The own actor's current target id in the field world ("" when none).
func target_id(main: Node) -> String:
    var combat = main.state.get("combat")
    if combat is Dictionary:
        for actor in combat.get("actors", []):
            if str(actor.get("id", "")) == main.character_id and actor.get("targetId") != null: return str(actor.targetId)
    return ""

func target_node(main: Node) -> Node3D:
    var id := target_id(main)
    return main.encounter_view.entities.get(id) if not id.is_empty() else null

# Signed horizontal angle from the camera's view direction to the node (radians, + = counter-clockwise from above).
static func angle_to(camera: Camera3D, target: Vector3) -> float:
    var forward := -camera.global_transform.basis.z
    forward.y = 0.0
    var toward := target - camera.global_position
    toward.y = 0.0
    if forward.length() < 0.001 or toward.length() < 0.001: return 0.0
    return forward.normalized().signed_angle_to(toward.normalized(), Vector3.UP)

# True when the point is in front of the camera and inside the viewport minus a margin (fraction of each side).
static func framed(camera: Camera3D, point: Vector3, margin: float = 0.12) -> bool:
    if camera.is_position_behind(point): return false
    var size := camera.get_viewport().get_visible_rect().size
    var at := camera.unproject_position(point)
    return at.x >= size.x * margin and at.x <= size.x * (1.0 - margin) and at.y >= size.y * margin and at.y <= size.y * (1.0 - margin)

func update(main: Node, delta: float) -> void:
    var world = main.state.get("world")
    var in_combat: bool = world is Dictionary and bool(world.get("inCombat", false)) and not main.scene_cover.active
    var now := Time.get_ticks_msec()
    if in_combat and not was_in_combat:
        var idle_ms: int = now - int(main.orbit.last_user_input_ms)
        active = idle_ms >= GRACE_MS
        started_ms = now
        yaw_moved = 0.0
        _log("fight-start", {"cameraIdleMs": idle_ms, "assist": active})
    elif not in_combat and was_in_combat:
        if active: _log("fight-end-while-active", {"yawMoved": yaw_moved})
        active = false
    was_in_combat = in_combat
    if not active: return
    if int(main.orbit.last_user_input_ms) >= started_ms:
        active = false
        _log("yielded-to-player", {"yawMoved": yaw_moved})
        return
    if now - started_ms > TIMEOUT_MS:
        active = false
        _log("timeout", {"yawMoved": yaw_moved})
        return
    if main.held_intent != Vector3.ZERO or main.orbit.dragging: return
    var target := target_node(main)
    if target == null or not target.visible: return
    var point: Vector3 = target.global_position + Vector3.UP * float(target.get_meta("target_height", 1.0)) * 0.5
    var angle := angle_to(main.camera, point)
    if absf(angle) <= CONE and framed(main.camera, point):
        active = false
        _log("target-framed", {"yawMoved": yaw_moved})
        return
    var wanted: float = angle - signf(angle) * CONE * 0.5
    var step: float = clampf(wanted, -EASE_RATE * delta, EASE_RATE * delta)
    main.orbit.yaw_delta = wrapf(main.orbit.yaw_delta + step, -PI, PI)
    yaw_moved += absf(step)
