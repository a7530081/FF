extends RefCounted

# Maps the authority's tick counter (nominally 60 Hz, top-level `serverTick` of every state) onto local time
# and drives a smooth playback clock that runs a short, adaptive delay behind the newest data.
# Pure maths: callers pass local time in seconds so the headless check can feed synthetic streams.

const NOMINAL_RATE := 60.0
const WINDOW_SECONDS := 3.0
const MIN_DELAY_TICKS := 6.0     # 100 ms at 60 Hz
const MAX_DELAY_TICKS := 15.0    # 250 ms
const SNAP_TICKS := 30.0         # playback this far off the target restarts instead of slewing
const MAX_DILATION := 0.1        # playback may run at most 10 % fast or slow while converging
const STARVE_TICKS := 6.0        # playback never runs more than this past the newest snapshot

var rate := NOMINAL_RATE
var samples: Array = []          # [local_seconds, tick] of distinct ticks, oldest first
var newest_tick := -1
var gap_ema := 3.0               # ticks between successive distinct snapshots
var late_ema := 0.0              # how far behind the envelope a snapshot arrives (ticks)
var late_dev := 0.5
var delay_ticks := MIN_DELAY_TICKS
var render_tick := -1.0
var started := false

func reset() -> void:
    rate = NOMINAL_RATE
    samples.clear()
    newest_tick = -1
    gap_ema = 3.0
    late_ema = 0.0
    late_dev = 0.5
    delay_ticks = MIN_DELAY_TICKS
    render_tick = -1.0
    started = false

# One authoritative state, from any source (stream, poll or command reply). Duplicate ticks are ignored.
func observe(tick: int, now: float) -> void:
    if newest_tick >= 0 and tick < newest_tick - 600:
        reset()   # host restarted: its tick counter went back
    if tick <= newest_tick: return
    if newest_tick >= 0:
        var gap := float(mini(tick-newest_tick,60))
        gap_ema = lerpf(gap_ema,gap,0.1)
    if not samples.is_empty():
        var late := maxf(0.0,server_now(now)-tick)
        late_dev = lerpf(late_dev,absf(late-late_ema),0.1)
        late_ema = lerpf(late_ema,late,0.1)
    newest_tick = tick
    samples.append([now,tick])
    while samples.size() > 2 and now-float(samples[0][0]) > WINDOW_SECONDS: samples.pop_front()
    var span := now-float(samples[0][0])
    if span >= 1.5:
        var measured := (tick-float(samples[0][1]))/span
        rate = clampf(lerpf(rate,measured,0.05),30.0,75.0)
    delay_ticks = clampf(gap_ema+late_ema+2.0*late_dev+1.0,MIN_DELAY_TICKS,MAX_DELAY_TICKS)
    if not started:
        started = true
        render_tick = tick-delay_ticks

# Best estimate of the authority tick at local time `now`: the least-delayed recent sample, carried forward.
func server_now(now: float) -> float:
    if samples.is_empty(): return float(newest_tick)
    var best := -INF
    for s in samples:
        best = maxf(best,float(s[1])+rate*(now-float(s[0])))
    return best

# Advance the playback clock by one frame; returns the tick at which remote entities are drawn.
func advance(delta: float, now: float) -> float:
    if not started: return render_tick
    var target := server_now(now)-delay_ticks
    var error := target-render_tick
    if absf(error) > SNAP_TICKS:
        render_tick = target
    else:
        render_tick += delta*rate*(1.0+clampf(error*0.04,-MAX_DILATION,MAX_DILATION))
    # Starved (no newer snapshot): stop a short way past the newest data instead of running ahead of it, so
    # entities pause rather than pop when data resumes; the dilation above then recovers the delay smoothly.
    render_tick = minf(render_tick,newest_tick+STARVE_TICKS)
    return render_tick

func delay_ms() -> float:
    return delay_ticks*1000.0/rate
