extends RefCounted

# Tick-stamped positions of one remote entity. Sampling at the playback tick interpolates between the two
# bracketing snapshots, extrapolates briefly when the newest one is older than the playback tick, and never
# blends across a teleport. Pure maths so tests/client/MotionSmoothingCheck.gd can drive it headless.

const MAX_SAMPLES := 40
const EXTRAPOLATE_TICKS := 8.0      # at most ~130 ms of dead reckoning when snapshots are late
const TELEPORT_METERS := 6.0        # a jump this large between snapshots is never interpolated
const MAX_SPEED := 16.0             # m/s; faster apparent motion between snapshots is treated as a teleport
const MOVING_ON := 0.45             # m/s horizontal speed that starts the "moving" pose
const MOVING_OFF := 0.18            # m/s below which it stops (hysteresis: no flicker at walk start/stop)

var samples: Array = []             # [tick:int, position:Vector3, yaw:float (NAN = none)]
var moving := false
var velocity := Vector3.ZERO
var yaw := NAN                      # facing derived from data or interpolated motion
var discontinuity := false          # set when the last push replaced the history (teleport/reset)

func clear() -> void:
    samples.clear()
    moving = false
    velocity = Vector3.ZERO
    yaw = NAN

func is_empty() -> bool:
    return samples.is_empty()

func newest_tick() -> int:
    return -1 if samples.is_empty() else int(samples[-1][0])

func newest_position() -> Vector3:
    return Vector3.ZERO if samples.is_empty() else samples[-1][1]

func push(tick: int, position: Vector3, heading: float = NAN) -> void:
    discontinuity = false
    if not samples.is_empty():
        var last: Array = samples[-1]
        if tick <= int(last[0]): return
        var step := Vector2(position.x-last[1].x,position.z-last[1].z).length()
        var seconds := (tick-int(last[0]))/60.0
        if step > TELEPORT_METERS or step > MAX_SPEED*maxf(seconds,1.0/60.0)+0.25:
            samples.clear()
            discontinuity = true
    else:
        discontinuity = true
    samples.append([tick,position,heading])
    if samples.size() > MAX_SAMPLES: samples.pop_front()

# Position at fractional tick `at`. Updates `velocity`, `yaw` and the hysteretic `moving` flag.
func sample(at: float) -> Vector3:
    if samples.is_empty(): return Vector3.ZERO
    var position: Vector3 = _position_at(at)
    var earlier: Vector3 = _position_at(at-4.0)
    velocity = (position-earlier)*15.0  # 4 ticks = 1/15 s
    var flat := Vector2(velocity.x,velocity.z).length()
    if moving and flat < MOVING_OFF: moving = false
    elif not moving and flat > MOVING_ON: moving = true
    var heading := _heading_at(at)
    if not is_nan(heading): yaw = heading
    elif moving: yaw = atan2(velocity.x,velocity.z)
    return position

func _position_at(at: float) -> Vector3:
    var first: Array = samples[0]
    if at <= float(first[0]): return first[1]
    var last: Array = samples[-1]
    if at >= float(last[0]):
        if samples.size() < 2: return last[1]
        var previous: Array = samples[-2]
        var span := float(int(last[0])-int(previous[0]))
        if span <= 0.0 or span > 30.0: return last[1]
        var ahead := minf(at-float(last[0]),EXTRAPOLATE_TICKS)
        return last[1]+(last[1]-previous[1])*(ahead/span)
    var hi := samples.size()-1
    var lo := 0
    while hi-lo > 1:
        var mid := (lo+hi)/2
        if float(samples[mid][0]) <= at: lo = mid
        else: hi = mid
    var a: Array = samples[lo]
    var b: Array = samples[hi]
    var t := (at-float(a[0]))/maxf(1.0,float(int(b[0])-int(a[0])))
    return (a[1] as Vector3).lerp(b[1],t)

func _heading_at(at: float) -> float:
    var first: Array = samples[0]
    var last: Array = samples[-1]
    if at <= float(first[0]): return float(first[2])
    if at >= float(last[0]): return float(last[2])
    for i in range(samples.size()-1,0,-1):
        var a: Array = samples[i-1]
        if float(a[0]) <= at:
            var b: Array = samples[i]
            var ha := float(a[2])
            var hb := float(b[2])
            if is_nan(ha) or is_nan(hb): return hb
            return lerp_angle(ha,hb,(at-float(a[0]))/maxf(1.0,float(int(b[0])-int(a[0]))))
    return float(last[2])
