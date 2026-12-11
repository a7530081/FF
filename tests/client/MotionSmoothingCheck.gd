extends SceneTree

# Standalone, server-free check of the client motion pipeline (no game server, no rendering):
#   ServerClock + SnapshotBuffer  — remote entities drawn at an adaptive delay between tick-stamped snapshots
#   LocalPredictor                — own character predicted from input and reconciled to a simulated authority
#   OrbitCamera (static maths)    — default framing, camera-relative input, pitch/zoom clamps
#   StateStream                   — handshake (Bearer header, URL), >64 KiB frames, reconnect, health
#   threaded preload              — one real enemy animated scene through ResourceLoader.load_threaded_request
# Run: Godot --headless --path src/Reimagined.Client --script res://../../tests/client/MotionSmoothingCheck.gd
# Output: evidence/client/perf/motion-smoothing-check.json ; exit code 0 only when every assertion passes.

const ServerClock = preload("res://ServerClock.gd")
const SnapshotBuffer = preload("res://SnapshotBuffer.gd")
const LocalPredictor = preload("res://LocalPredictor.gd")
const OrbitCamera = preload("res://OrbitCamera.gd")
const StateStream = preload("res://StateStream.gd")

var rng := RandomNumberGenerator.new()
var failures: Array = []
var report: Dictionary = {"scope":"Synthetic snapshot streams and a simulated authority; engineering check only, not rendered play"}

func _initialize() -> void:
    call_deferred("run")

func check(ok: bool, message: String) -> void:
    if not ok: failures.append(message)

static func cv(values: Array) -> float:
    if values.size() < 3: return INF
    var mean := 0.0
    for v in values: mean += v
    mean /= values.size()
    var variance := 0.0
    for v in values: variance += (v-mean)*(v-mean)
    return sqrt(variance/values.size())/maxf(mean,0.0001)

func frame_dt() -> float:
    # Uneven frame pacing: mostly 120 Hz with occasional long frames.
    return rng.randf_range(0.0065,0.0105) if rng.randf() > 0.05 else rng.randf_range(0.016,0.034)

# ---------------------------------------------------------------- remote entities
# path: Callable(tick:int) -> Vector3 (authority position at a tick)
# sends: Array of server send times in seconds; latency: Callable() -> seconds; tick_rate: authority ticks/s
func remote_run(path: Callable, sends: Array, latency: Callable, tick_rate: float, seconds: float, drop: Callable = Callable()) -> Dictionary:
    var packets: Array = []
    for send in sends:
        var tick := int(round(send*tick_rate))
        if drop.is_valid() and drop.call(send): continue
        packets.append([send+latency.call(),tick])
    packets.sort_custom(func(a,b): return a[0] < b[0])
    var clock = ServerClock.new()
    var buffer = SnapshotBuffer.new()
    var chase := Vector3.ZERO   # the previous client: exponential chase (rate 18) of the newest snapshot
    var chase_started := false
    var latest := Vector3.ZERO
    var t := 0.0
    var next := 0
    var frames: Array = []
    while t < seconds:
        var dt := frame_dt()
        t += dt
        while next < packets.size() and packets[next][0] <= t:
            var tick: int = packets[next][1]
            clock.observe(tick,t)
            buffer.push(tick,path.call(tick))
            latest = path.call(tick)
            if not chase_started:
                chase = latest
                chase_started = true
            next += 1
        var render: float = clock.advance(dt,t)
        if buffer.is_empty(): continue
        var drawn: Vector3 = buffer.sample(render)
        chase = chase.lerp(latest,1.0-exp(-dt*18.0))
        frames.append({"t":t,"dt":dt,"pos":drawn,"render":render,"chase":chase,"delay":clock.delay_ms(),"moving":buffer.moving})
    return {"frames":frames,"clock":clock}

func speeds(frames: Array, from_t: float, to_t: float, key: String = "pos") -> Array:
    var out: Array = []
    for i in range(1,frames.size()):
        var f: Dictionary = frames[i]
        if f.t < from_t or f.t > to_t: continue
        out.append(Vector2(f[key].x-frames[i-1][key].x,f[key].z-frames[i-1][key].z).length()/f.dt)
    return out

func moving_only(values: Array) -> Array:
    return values.filter(func(v): return v > 0.2)

func remote_scenarios() -> void:
    var walk := func(tick: int) -> Vector3: return Vector3(4.5*tick/60.0,0,0.8*sin(tick/90.0))
    var stream_sends: Array = []
    for k in range(0,600,3): stream_sends.append(k/60.0)       # 50 ms server cadence, 10 s
    var jitter := func() -> float: return rng.randf_range(0.002,0.045)
    # 1. Stream cadence with jitter and 10 % loss.
    var run := remote_run(walk,stream_sends,jitter,60.0,10.0,func(_s): return rng.randf() < 0.1)
    var s := moving_only(speeds(run.frames,1.5,9.5))
    var old := moving_only(speeds(run.frames,1.5,9.5,"chase"))
    report["streamJitterLoss"] = {"speedCV":cv(s),"previousChaseSpeedCV":cv(old),"meanSpeed":_mean(s),"delayMs":run.clock.delay_ms(),"frames":s.size()}
    check(cv(s) < 0.08,"stream cadence: rendered speed CV %.3f >= 0.08" % cv(s))
    check(run.clock.delay_ms() >= 95.0 and run.clock.delay_ms() <= 160.0,"stream cadence: delay %.1f ms outside 95-160" % run.clock.delay_ms())
    # 2. HTTP fallback cadence as measured (8-217 ms between states).
    var http_sends: Array = []
    var at := 0.0
    while at < 10.0:
        http_sends.append(at)
        at += rng.randf_range(0.008,0.217)
    run = remote_run(walk,http_sends,jitter,60.0,10.0)
    s = moving_only(speeds(run.frames,2.0,9.5))
    old = moving_only(speeds(run.frames,2.0,9.5,"chase"))
    report["httpIrregular"] = {"speedCV":cv(s),"previousChaseSpeedCV":cv(old),"delayMs":run.clock.delay_ms()}
    check(cv(s) < 0.2,"HTTP cadence: rendered speed CV %.3f >= 0.2" % cv(s))
    check(cv(s) < cv(old)*0.5,"HTTP cadence: interpolation not clearly smoother than the previous chase")
    # 3. Authority ticking at 64 Hz instead of 60 (timer granularity): clock must follow the measured rate.
    run = remote_run(walk,stream_sends.map(func(x): return x*60.0/64.0),jitter,64.0,9.0)
    s = moving_only(speeds(run.frames,3.0,8.5))
    report["tickRate64"] = {"speedCV":cv(s),"estimatedRate":run.clock.rate}
    check(cv(s) < 0.08 and absf(run.clock.rate-64.0) < 1.5,"64 Hz authority: CV %.3f rate %.2f" % [cv(s),run.clock.rate])
    # 4. Teleport: 25 m jump at tick 300 is drawn as a cut, never as a slide.
    var hop := func(tick: int) -> Vector3: return Vector3(4.5*tick/60.0+(25.0 if tick >= 300 else 0.0),0,0)
    run = remote_run(hop,stream_sends,jitter,60.0,8.0)
    var slide := 0
    var cut_at := -1.0
    for f in run.frames:
        var x: float = f.pos.x
        var before_x: float = 4.5*f.render/60.0
        if absf(x-before_x) > 1.0 and absf(x-(before_x+25.0)) > 1.0: slide += 1
        if cut_at < 0.0 and x > 4.5*300/60.0+10.0: cut_at = f.t
    report["teleport"] = {"framesBetween":slide,"cutVisibleAtSeconds":cut_at,"authorityJumpSeconds":5.0}
    check(slide == 0,"teleport: %d frames drawn between old and new position" % slide)
    check(cut_at > 0.0 and cut_at < 5.0+0.2,"teleport: cut shown late (%.3f s)" % cut_at)
    # 5. Starvation: 300 ms without snapshots, then recovery.
    run = remote_run(walk,stream_sends,jitter,60.0,8.0,func(send): return send >= 4.0 and send < 4.3)
    var worst := 0.0
    for f in run.frames:
        if f.t > 4.0 and f.t < 5.0: worst = maxf(worst,Vector2(f.pos.x-walk.call(0).x-4.5*f.render/60.0,0).length())
    var after := moving_only(speeds(run.frames,5.0,7.5))
    var peak := 0.0
    for v in speeds(run.frames,4.0,5.0): peak = maxf(peak,v)
    report["starvation300ms"] = {"maxPositionErrorMeters":worst,"peakSpeedDuringRecovery":peak,"speedCVAfter":cv(after)}
    check(worst < 0.5,"starvation: drawn position strayed %.2f m" % worst)
    check(peak < 9.0,"starvation: recovery popped at %.1f m/s" % peak)
    check(cv(after) < 0.08,"starvation: not smooth after recovery (CV %.3f)" % cv(after))
    # 6. Walk/stop animation state: stops after the authority stops; no flicker while walking.
    var stop := func(tick: int) -> Vector3: return Vector3(4.5*mini(tick,240)/60.0,0,0)
    run = remote_run(stop,stream_sends,jitter,60.0,7.0)
    var flips := 0
    var last_moving := false
    var stopped_at := -1.0
    for f in run.frames:
        if f.moving != last_moving: flips += 1
        last_moving = f.moving
        if stopped_at < 0.0 and f.render > 245 and not f.moving: stopped_at = f.t
    report["walkStopPose"] = {"poseChanges":flips,"poseStoppedSeconds":stopped_at}
    check(flips == 2,"walk/stop pose changed %d times (expected start and stop only)" % flips)

func _mean(values: Array) -> float:
    var total := 0.0
    for v in values: total += v
    return total/maxf(1,values.size())

# ---------------------------------------------------------------- local prediction
# A simulated authority at 60 Hz: input applied on receipt (latency), expiry after 18 ticks, optional wall,
# optional server-driven motion; snapshots every 3 ticks reach the client after latency.
func local_run(schedule: Callable, seconds: float, options: Dictionary = {}) -> Dictionary:
    var predictor = LocalPredictor.new()
    var clock = ServerClock.new()
    var speed: float = options.get("speed",4.5)
    var wall: float = options.get("wall",INF)
    var drive: Callable = options.get("drive",Callable())     # server-driven velocity (m/s) by time
    var kick: float = options.get("kickAt",-1.0)
    var latency: float = options.get("latency",0.0)          # extra one-way delay each direction (s)
    var server := Vector3.ZERO
    var server_input := Vector3.ZERO
    var last_input_tick := -1000
    var tick := 0
    var inbound: Array = []    # [arrive_time, input] client → server
    var outbound: Array = []   # [arrive_time, tick, position] server → client
    var t := 0.0
    var sent := Vector3(INF,0,0)
    var keepalive := 0.0
    var frames: Array = []
    var kicked := false
    while t < seconds:
        var dt := frame_dt()
        t += dt
        # authority ticks up to time t
        while (tick+1)/60.0 <= t:
            tick += 1
            var now := tick/60.0
            for message in inbound.duplicate():
                if message[0] <= now:
                    server_input = message[1]
                    last_input_tick = tick
                    inbound.erase(message)
            if tick-last_input_tick > 18: server_input = Vector3.ZERO
            var step: Vector3 = server_input.limit_length(1.0)*speed/60.0
            if drive.is_valid(): step += drive.call(now)/60.0
            var next := server+step
            if next.x <= wall: server = next
            if kick > 0.0 and not kicked and now >= kick:
                kicked = true
                server += Vector3(0,0,8)
            if tick % 3 == 0: outbound.append([now+latency+rng.randf_range(0.004,0.045),tick,server])
        for message in outbound.duplicate():
            if message[0] <= t:
                clock.observe(message[1],t)
                predictor.observe(message[1],message[2])
                outbound.erase(message)
        var intent: Vector3 = schedule.call(t)
        keepalive += dt
        if not intent.is_equal_approx(sent) or (intent != Vector3.ZERO and keepalive >= 0.1):
            keepalive = 0.0
            sent = intent
            inbound.append([t+latency+rng.randf_range(0.004,0.045),intent])
        predictor.input_delay = options.get("inputDelay",0.0)
        if not predictor.initialized: continue
        var drawn: Vector3 = predictor.step(dt,clock.server_now(t),intent,speed,0.0,clock.rate/60.0)
        frames.append({"t":t,"dt":dt,"pos":drawn,"server":server,"snapped":predictor.snapped,"moving":predictor.moving})
    return {"frames":frames,"server":server}

func local_scenarios() -> void:
    var hold := func(t: float) -> Vector3: return Vector3(1,0,0) if t >= 1.0 and t < 3.0 else Vector3.ZERO
    var run := local_run(hold,5.0)
    var s := moving_only(speeds(run.frames,1.3,2.9))
    var overshoot := 0.0
    var settled := INF
    for f in run.frames:
        if f.t > 3.0: overshoot = maxf(overshoot,f.pos.x-run.server.x)
        if f.t > 3.6: settled = minf(settled,0.0) if absf(f.pos.x-run.server.x) < 0.05 else INF
    var final_error: float = absf(run.frames[-1].pos.x-run.server.x)
    var first_motion := -1.0
    for f in run.frames:
        if first_motion < 0.0 and f.pos.x > 0.02: first_motion = f.t
    report["localHold"] = {"speedCV":cv(s),"meanSpeed":_mean(s),"firstMotionSeconds":first_motion,"overshootMeters":overshoot,"finalErrorMeters":final_error}
    check(cv(s) < 0.06,"prediction: held-input speed CV %.3f >= 0.06" % cv(s))
    check(absf(_mean(s)-4.5) < 0.2,"prediction: mean speed %.2f not 4.5" % _mean(s))
    check(first_motion >= 0.0 and first_motion < 1.0+0.025,"prediction: first motion %.3f s after a 1.000 s press" % first_motion)
    check(overshoot < 0.15 and final_error < 0.05,"prediction: stop overshoot %.3f m / final error %.3f m" % [overshoot,final_error])
    # High latency (≈0.35 s round trip, beyond the settle window). Known limit: reconciliation compares with
    # the extrapolated authority, which lags by the outbound delay, so one pull-back follows the press
    # (input-history reconciliation is the planned fix). Guard: the blocked-axis test, which waits for the
    # measured round trip, must not add stalls on top of that (CV stays at the pre-change level).
    run = local_run(hold,5.0,{"latency":0.15,"inputDelay":0.35})
    s = moving_only(speeds(run.frames,1.3,2.9))
    report["localHoldHighLatency"] = {"roundTripSeconds":0.35,"speedCV":cv(s),"meanSpeed":_mean(s),"finalErrorMeters":absf(run.frames[-1].pos.x-run.server.x)}
    check(cv(s) < 0.2 and absf(run.frames[-1].pos.x-run.server.x) < 0.05,"high latency: held-input speed CV %.3f mean %.2f" % [cv(s),_mean(s)])
    # Tap: short presses must not be lost or doubled.
    var tap := func(t: float) -> Vector3: return Vector3(0,0,-1) if (t >= 1.0 and t < 1.12) or (t >= 1.6 and t < 1.7) else Vector3.ZERO
    run = local_run(tap,3.0)
    report["localTaps"] = {"finalErrorMeters":run.frames[-1].pos.distance_to(run.server),"authorityTravel":run.server.length()}
    check(run.frames[-1].pos.distance_to(run.server) < 0.05,"prediction: taps left %.3f m error" % run.frames[-1].pos.distance_to(run.server))
    # Wall: authority refuses to pass x = 3; prediction must settle near it without oscillating.
    run = local_run(func(t): return Vector3(1,0,0) if t >= 0.5 and t < 4.0 else Vector3.ZERO,5.0,{"wall":3.0})
    var ahead: Array = []
    for f in run.frames:
        if f.t > 2.5 and f.t < 4.0: ahead.append(f.pos.x-3.0)
    var spread := 0.0
    for a in ahead: spread = maxf(spread,absf(a-_mean(ahead)))
    report["wall"] = {"meanOffsetMeters":_mean(ahead),"maxDeviationMeters":spread,"finalErrorMeters":absf(run.frames[-1].pos.x-run.server.x)}
    # Blocked axis: once the authority stops advancing along held input, prediction stops pushing into the wall,
    # so the drawn character rests on the authority (inside the dead zone) instead of a steady v*tau overshoot.
    check(absf(_mean(ahead)) < 0.1 and spread < 0.08,"wall: offset %.3f m, wobble %.3f m" % [_mean(ahead),spread])
    check(absf(run.frames[-1].pos.x-run.server.x) < 0.05,"wall: did not settle on the authority after release")
    # Server-driven motion with no input (auto-pilot / forced movement): followed smoothly.
    run = local_run(func(_t): return Vector3.ZERO,5.0,{"drive":func(now): return Vector3(0,0,3.0) if now >= 1.0 and now < 4.0 else Vector3.ZERO})
    s = moving_only(speeds(run.frames,1.6,3.8))
    var lag := 0.0
    for f in run.frames:
        if f.t > 2.0 and f.t < 3.8: lag = maxf(lag,absf(f.pos.z-f.server.z))
    report["serverDriven"] = {"speedCV":cv(s),"meanSpeed":_mean(s),"maxLagMeters":lag}
    check(cv(s) < 0.1 and lag < 0.4,"server-driven: CV %.3f lag %.3f m" % [cv(s),lag])
    # Knockback / 乙太步-style relocation: snap, no slide.
    run = local_run(func(_t): return Vector3.ZERO,3.0,{"kickAt":1.5})
    var snapped_at := -1.0
    var slid := 0
    for f in run.frames:
        if snapped_at < 0.0 and f.pos.z > 7.0: snapped_at = f.t
        if f.pos.z > 0.5 and f.pos.z < 7.5 and f.t > 1.5: slid += 1
    report["relocation"] = {"visibleAtSeconds":snapped_at,"framesBetween":slid}
    check(snapped_at > 1.5 and snapped_at < 1.6 and slid == 0,"relocation: shown at %.3f s with %d sliding frames" % [snapped_at,slid])
    # Casting slow (0.45) and bind (0): prediction uses the authority multiplier.
    run = local_run(hold,4.0,{"speed":4.5*0.45})
    s = moving_only(speeds(run.frames,1.3,2.9))
    report["castSlow"] = {"meanSpeed":_mean(s),"speedCV":cv(s)}
    check(absf(_mean(s)-2.025) < 0.1 and cv(s) < 0.06,"cast slow: mean %.3f CV %.3f" % [_mean(s),cv(s)])
    run = local_run(hold,4.0,{"speed":0.0})
    var bound_travel := 0.0
    for f in run.frames: bound_travel = maxf(bound_travel,absf(f.pos.x))
    report["bind"] = {"maxTravelMeters":bound_travel}
    check(bound_travel < 0.001,"bind: predicted %.3f m of travel" % bound_travel)

# ---------------------------------------------------------------- orbit camera maths
func orbit_checks() -> void:
    var result := {}
    for offset in [Vector3(10,12,14),Vector3(0,3.4,5.5),Vector3(1.5,3.8,6.4),Vector3(8,4.5,0)]:
        check(OrbitCamera.orbit_offset(offset,0.0,0.0,1.0) == offset,"orbit: untouched framing changed for %s" % offset)
        var round_trip: Vector3 = OrbitCamera.orbit_offset(offset,0.0,0.0,1.0000001)
        check(round_trip.distance_to(offset) < 0.001,"orbit: spherical round trip drifted for %s" % offset)
    check(OrbitCamera.world_direction(Vector2(0,-1),0.0) == Vector2(0,-1),"orbit: default yaw changed W")
    var turned: Vector2 = OrbitCamera.world_direction(Vector2(0,-1),PI/2)
    check(turned.distance_to(Vector2(-1,0)) < 0.0001,"orbit: W after +90° yaw is %s, expected (-1,0)" % turned)
    # W walks away from the camera for every default framing and any orbit yaw: the base heading is the
    # default camera heading (Main._dungeon_base_yaw, mounted field heading), forward is opposite to the
    # camera's horizontal offset.
    for offset in [Vector3(0,3.4,5.5),Vector3(10,12,14),Vector3(8,4.5,0),Vector3(1.5,3.8,6.4),Vector3(-6,5,-3)]:
        var base := atan2(offset.x,offset.z)
        for yaw in [0.0,0.3,1.4,-2.2,3.0]:
            var cam: Vector3 = OrbitCamera.orbit_offset(offset,yaw,0.0,1.0)
            var w: Vector2 = OrbitCamera.world_direction(Vector2(0,-1),yaw,base)
            check(w.dot(-Vector2(cam.x,cam.z).normalized()) > 0.9999,"orbit: W not away from camera at offset %s yaw %.2f" % [offset,yaw])
            var d: Vector2 = OrbitCamera.world_direction(Vector2(1,0),yaw,base)
            check(absf(d.dot(w)) < 0.0001,"orbit: D not perpendicular to W at offset %s yaw %.2f" % [offset,yaw])
            # D is to the camera's right: (camera forward) x (D) points up.
            check(Vector3(w.x,0,w.y).cross(Vector3(d.x,0,d.y)).y < 0.0,"orbit: D not to the right at offset %s yaw %.2f" % [offset,yaw])
    var high: Vector3 = OrbitCamera.orbit_offset(Vector3(10,12,14),0.0,5.0,1.0)
    var low: Vector3 = OrbitCamera.orbit_offset(Vector3(10,12,14),0.0,-5.0,1.0)
    result["pitchLimitsDegrees"] = [rad_to_deg(OrbitCamera.spherical(low).y),rad_to_deg(OrbitCamera.spherical(high).y)]
    check(absf(rad_to_deg(OrbitCamera.spherical(high).y)-80.0) < 0.01 and absf(rad_to_deg(OrbitCamera.spherical(low).y)+10.0) < 0.01,"orbit: pitch not clamped to -10..80")
    check(absf(OrbitCamera.clamp_pitch_offset(9.0,0.5)-(deg_to_rad(80.0)-0.5)) < 0.0001,"orbit: stored pitch offset not bounded")
    var near: float = OrbitCamera.orbit_offset(Vector3(0,3.4,5.5),0.0,0.0,0.01).length()
    var far: float = OrbitCamera.orbit_offset(Vector3(0,3.4,5.5),0.0,0.0,100.0).length()
    result["zoomLimitsMeters"] = [near,far]
    check(absf(near-2.0) < 0.001 and absf(far-25.0) < 0.001,"orbit: zoom not clamped to 2..25 m (%.2f, %.2f)" % [near,far])
    check(absf(OrbitCamera.clamp_zoom(0.01,21.0)*21.0-2.0) < 0.001,"orbit: wheel zoom factor not bounded")
    report["orbit"] = result

# ---------------------------------------------------------------- stream transport (local fake server)
func stream_checks() -> void:
    var server := TCPServer.new()
    var port := 0
    for candidate in range(47731,47800):
        if server.listen(candidate,"127.0.0.1") == OK:
            port = candidate
            break
    if port == 0:
        failures.append("stream: no local port for the fake stream server")
        return
    var stream = StateStream.new()
    root.add_child(stream)
    stream.configure({"base_url":"http://127.0.0.1:%d" % port,"token":"token-123"})
    stream.disabled = false
    var received: Array = []
    stream.state_received.connect(func(s): received.append(s))
    stream.follow("角色-1")
    var handshake := ""
    var ws: WebSocketPeer = null
    var sent_big := false
    var closed_once := false
    var healthy_seen := false
    var reconnected := false
    var deadline := Time.get_ticks_msec()+15000
    var pad := "x".repeat(150000)
    while Time.get_ticks_msec() < deadline:
        await process_frame
        if server.is_connection_available():
            var tcp := server.take_connection()
            if handshake.is_empty():
                # First connection: read the raw upgrade request, then drop it (client must retry).
                var until := Time.get_ticks_msec()+2000
                while Time.get_ticks_msec() < until and not handshake.contains("\r\n\r\n"):
                    tcp.poll()
                    var n := tcp.get_available_bytes()
                    if n > 0: handshake += tcp.get_utf8_string(n)
                    await process_frame
                tcp.disconnect_from_host()
            else:
                if ws != null: closed_once = true
                ws = WebSocketPeer.new()
                ws.outbound_buffer_size = 1 << 21
                ws.accept_stream(tcp)
                sent_big = false
        if ws != null:
            ws.poll()
            if ws.get_ready_state() == WebSocketPeer.STATE_OPEN and not sent_big:
                sent_big = true
                ws.send_text(JSON.stringify({"type":"state","state":{"serverTick":received.size()+1,"pad":pad}}))
            if stream.healthy(): healthy_seen = true
            if received.size() == 1 and not closed_once and ws.get_ready_state() == WebSocketPeer.STATE_OPEN:
                ws.close()   # server drops the socket: client must reconnect
            if received.size() >= 2:
                reconnected = true
                break
    report["stream"] = {"handshakeHasBearer":handshake.contains("Authorization: Bearer token-123"),
        "handshakePath":handshake.get_slice("\r\n",0),"framesReceived":received.size(),
        "largestFrameChars":pad.length(),"healthyObserved":healthy_seen,"reconnected":reconnected,"diagnostics":stream.diagnostics()}
    check(handshake.contains("Authorization: Bearer token-123"),"stream: Bearer header missing from the upgrade request")
    check(handshake.begins_with("GET /api/stream?characterId=%E8%A7%92%E8%89%B2-1 "),"stream: unexpected request line %s" % handshake.get_slice("\r\n",0))
    check(not received.is_empty() and str(received[0].get("pad","")).length() == pad.length(),"stream: 150 KB state frame not delivered intact")
    check(healthy_seen and reconnected,"stream: health %s, reconnect %s" % [healthy_seen,reconnected])
    stream.queue_free()
    server.stop()

# ---------------------------------------------------------------- background enemy model load
func preload_check() -> void:
    var project := ProjectSettings.globalize_path("res://../..").simplify_path()
    var lookup_path := project+"/state/conversion-cache/enemies/model-lookup.json"
    var path := ""
    if FileAccess.file_exists(lookup_path):
        var lookup = JSON.parse_string(FileAccess.get_file_as_string(lookup_path))
        var models: Dictionary = lookup.get("models",lookup) if lookup is Dictionary else {}
        for key in models:
            var candidate := str(models[key].get("animatedScene","")) if models[key] is Dictionary else ""
            if not candidate.is_empty() and FileAccess.file_exists(candidate):
                path = candidate
                break
    if path.is_empty():
        report["threadedPreload"] = {"skipped":"no local animated enemy scene in the conversion cache"}
        return
    var started := Time.get_ticks_usec()
    var requested := ResourceLoader.load_threaded_request(path)
    var status := ResourceLoader.load_threaded_get_status(path)
    var longest_frame := 0.0
    while status == ResourceLoader.THREAD_LOAD_IN_PROGRESS and Time.get_ticks_usec()-started < 30000000:
        var frame_start := Time.get_ticks_usec()
        await process_frame
        longest_frame = maxf(longest_frame,(Time.get_ticks_usec()-frame_start)/1000.0)
        status = ResourceLoader.load_threaded_get_status(path)
    var resource = ResourceLoader.load_threaded_get(path) if status == ResourceLoader.THREAD_LOAD_LOADED else null
    report["threadedPreload"] = {"path":path,"requestOk":requested == OK,"loaded":resource is PackedScene,
        "secondsInBackground":(Time.get_ticks_usec()-started)/1000000.0,"longestMainFrameMsWhileLoading":longest_frame}
    check(requested == OK and resource is PackedScene,"threaded preload of an absolute cache path failed (%s)" % path)

func run() -> void:
    rng.seed = 31
    remote_scenarios()
    local_scenarios()
    orbit_checks()
    await stream_checks()
    await preload_check()
    report["failures"] = failures
    report["passed"] = failures.is_empty()
    var project := ProjectSettings.globalize_path("res://../..").simplify_path()
    DirAccess.make_dir_recursive_absolute(project+"/evidence/client/perf")
    var file := FileAccess.open(project+"/evidence/client/perf/motion-smoothing-check.json",FileAccess.WRITE)
    file.store_string(JSON.stringify(report,"  "))
    file.close()
    print(JSON.stringify(report,"  "))
    quit(0 if failures.is_empty() else 1)
