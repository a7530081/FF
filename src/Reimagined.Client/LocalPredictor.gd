extends RefCounted

# Client-side prediction of the locally controlled character, reconciled toward the authority.
# Coordinates: x/z on the ground plane, y = altitude above terrain (field flight) or 0.
# The authoritative sample is carried forward on the server clock (capped) before comparison, so a
# snapshot arriving late does not pull the character back by the age of the data.

const SNAP_METERS := 2.5          # larger disagreement (teleport, knockback, 乙太步, scene change) snaps
const BLEND_SECONDS := 0.06       # small errors bleed out with this time constant (~95 % in 150-180 ms)
const DEADZONE := 0.02
const SETTLE_SECONDS := 0.25      # after an input change the authority still runs the previous input briefly
const SETTLE_TOLERANCE := 0.75
const EXTRAPOLATE_TICKS := 12.0
const BLOCKED_SHARE := 0.15      # authority progress along a held axis below this share of the speed = blocked
const MOVING_ON := 0.45
const MOVING_OFF := 0.18

var position := Vector3.ZERO
var initialized := false
var heading := 0.0
var moving := false
var velocity := Vector3.ZERO      # displayed velocity (prediction plus corrections), smoothed
var server_tick := -1
var server_position := Vector3.ZERO
var server_velocity := Vector3.ZERO  # metres per tick
var last_intent := Vector3.ZERO
var since_intent_change := 10.0
var snapped := false               # true for the frame on which a snap happened
var last_error := 0.0
var input_delay := 0.0             # measured move round trip (s); the blocked-axis test waits at least this long
# Shared-collision hook. A later integration gives client and server one rule; until then every step is
# allowed and walls/bounds are resolved by reconciliation with the authority.
var can_step: Callable = func(_from: Vector3, _to: Vector3) -> bool: return true
# Optional movement rule (from, motion) -> new position. When set it replaces can_step and the altitude
# clamp: y is then the feet height the rule stands the character on (full-territory town, where the
# rule is the TerritoryCollision port of the authority's CharacterMover).
var mover: Callable = Callable()

func reset(at: Vector3) -> void:
    position = at
    initialized = true
    velocity = Vector3.ZERO
    moving = false
    server_tick = -1
    server_velocity = Vector3.ZERO
    server_position = at
    snapped = true

func observe(tick: int, at: Vector3) -> void:
    if not initialized:
        reset(at)
    if tick <= server_tick: return
    if server_tick >= 0:
        var span := tick-server_tick
        server_velocity = (at-server_position)/float(span) if span <= 30 and at.distance_to(server_position) < SNAP_METERS else Vector3.ZERO
        if mover.is_valid():
            # Feet height comes from the rule (ledge drops, steps): only planar motion is carried forward, and a
            # per-tick jump faster than any walk (a 1 m ledge drop with its down-resolve push) is a discontinuity,
            # not a velocity. Extrapolating it pushed the blend below the floor (Ul'dah stair landing, 2026-12-05).
            server_velocity.y = 0.0
            if Vector2(server_velocity.x,server_velocity.z).length() > 0.2: server_velocity = Vector3.ZERO
    server_tick = tick
    server_position = at

func authority_now(server_now: float) -> Vector3:
    var ahead := clampf(server_now-server_tick,0.0,EXTRAPOLATE_TICKS)
    return server_position+server_velocity*ahead

# intent: x/z ground direction (length <= 1) and y vertical (field flight), already in world space.
# ground_speed / vertical_speed in m/s at the authority's nominal tick rate; rate_scale = measured/60.
func step(delta: float, server_now: float, intent: Vector3, ground_speed: float, vertical_speed: float = 0.0, rate_scale: float = 1.0) -> Vector3:
    snapped = false
    if not initialized: return position
    var before := position
    if not intent.is_equal_approx(last_intent):
        since_intent_change = 0.0
        last_intent = intent
    else:
        since_intent_change += delta
    var length := maxf(1.0,intent.length())
    # With a slow link the authority needs longer than the base settle window to show a new input.
    var settle := maxf(SETTLE_SECONDS,input_delay+0.1)
    var motion := Vector3(intent.x/length*ground_speed,intent.y/length*vertical_speed,intent.z/length*ground_speed)*delta*rate_scale
    # Blocked axis: once the authority has had time to act on this input and still does not advance along a
    # held ground axis (wall, arena bound), stop predicting into it instead of overshooting and being pulled back.
    if server_tick >= 0 and since_intent_change >= settle and ground_speed > 0.0:
        var per_tick := ground_speed/60.0
        for axis in [0,2]:
            var wanted: float = intent[axis]/length
            if absf(wanted) > 0.2 and server_velocity[axis]*signf(wanted) < BLOCKED_SHARE*per_tick*absf(wanted):
                motion[axis] = 0.0
    if motion != Vector3.ZERO and mover.is_valid():
        position = mover.call(position,motion)
    elif motion != Vector3.ZERO:
        var next := position+motion
        next.y = maxf(0.0,next.y)
        if can_step.call(position,next): position = next
    if server_tick >= 0:
        var error := authority_now(server_now)-position
        last_error = error.length()
        if last_error > SNAP_METERS:
            position += error
            snapped = true
        elif last_error > DEADZONE and (since_intent_change >= SETTLE_SECONDS or last_error > SETTLE_TOLERANCE):
            # Soft dead zone: only the part beyond DEADZONE is corrected, so the pull never switches on/off.
            position += error*(1.0-DEADZONE/last_error)*(1.0-exp(-delta/BLEND_SECONDS))
    if snapped:
        velocity = Vector3.ZERO
    elif delta > 0.0:
        velocity = velocity.lerp((position-before)/delta,1.0-exp(-delta/0.05))
    var flat := Vector2(velocity.x,velocity.z).length()
    if moving and flat < MOVING_OFF: moving = false
    elif not moving and flat > MOVING_ON: moving = true
    if Vector2(intent.x,intent.z).length_squared() > 0.0001 and ground_speed > 0.0: heading = atan2(intent.x,intent.z)
    elif moving: heading = atan2(velocity.x,velocity.z)
    return position
