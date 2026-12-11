extends SceneTree

# Equivalence of the client movement-rule port (src/Reimagined.Client/TerritoryCollision.gd) with the C#
# library (src/Reimagined.Geometry), using reference vectors exported by
#   dotnet <Reimagined.Geometry.Checks.dll> --export-vectors <gate-input.json> <vectors.json> [seed]
# Run (headless, no server):
#   Godot --headless --path src/Reimagined.Client --script <abs>/tests/client/TerritoryCollisionCheck.gd -- <vectors.json> [<evidence.json>]
# Positions must agree within 1 cm and blocked/dropped/ground/hit/sight/stand results must be identical.
# Engineering check only; it says nothing about rendered behaviour.

const Collision = preload("res://TerritoryCollision.gd")
const TOLERANCE := 0.01

var failures: Array = []
var report: Dictionary = {}

func _initialize() -> void:
    call_deferred("run")

func _v(a: Array) -> Vector3:
    return Vector3(float(a[0]), float(a[1]), float(a[2]))

func run() -> void:
    var args := OS.get_cmdline_user_args()
    if args.is_empty():
        printerr("usage: -- <vectors.json> [<evidence.json>]")
        quit(2)
        return
    var data = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
    if not data is Dictionary:
        printerr("unreadable vectors " + args[0])
        quit(2)
        return
    var col: Collision = Collision.new()
    var t0 := Time.get_ticks_usec()
    col.load_async(str(data.pack))
    col.wait()
    var load_ms := (Time.get_ticks_usec() - t0) / 1000.0
    if not col.is_ready():
        printerr("load failed: " + col.error)
        quit(3)
        return
    col.min_normal_y = float(data.settings.MinStandNormalY)
    report = {"tool":"tests/client/TerritoryCollisionCheck.gd","vectors":args[0],"pack":data.pack,"bg":data.bg,"seed":data.seed,
        "scope":"Headless engineering check of the GDScript port against C# reference vectors; not rendered-client evidence.",
        "loadAndIndexMsWorkerThread":snappedf(load_ms,0.1),"loadMsInsideTask":snappedf(col.load_msec,0.1),"triangles":col.triangle_count}
    # Grid parameters must be identical.
    var grid: Dictionary = data.grid
    var grid_ok: bool = is_equal_approx(col.origin_x,float(grid.originX)) and is_equal_approx(col.origin_z,float(grid.originZ)) \
        and col.cells_x == int(grid.cellsX) and col.cells_z == int(grid.cellsZ) and col.triangle_count == int(data.triangles)
    report["gridIdentical"] = grid_ok
    if not grid_ok: failures.append("grid differs: %s vs %s" % [[col.origin_x,col.origin_z,col.cells_x,col.cells_z],grid])

    # Ground.
    var g_mis := 0; var g_max := 0.0; var g_tri := 0; var g_n := 0; var g_us := 0
    for q in data.ground:
        var s := Time.get_ticks_usec()
        var ok: bool = col.try_ground(float(q.x),float(q.z),float(q.top),float(q.bottom))
        g_us += Time.get_ticks_usec()-s
        g_n += 1
        if ok != bool(q.ok):
            g_mis += 1
            if g_mis <= 5: failures.append("ground ok differs at %s,%s: %s vs %s" % [q.x,q.z,ok,q.ok])
            continue
        if ok:
            var e := absf(col.ground_y-float(q.y))
            g_max = maxf(g_max,e)
            if e > TOLERANCE:
                g_mis += 1
                if g_mis <= 5: failures.append("ground y differs at %s,%s: %f vs %s" % [q.x,q.z,col.ground_y,q.y])
            if col.ground_triangle != int(q.tri): g_tri += 1
    report["ground"] = {"queries":g_n,"mismatches":g_mis,"maxErrorM":g_max,"differentTriangleSameHeight":g_tri,"microsecondsPerQuery":snappedf(float(g_us)/maxi(1,g_n),0.01)}

    # Single moves.
    var m_mis := 0; var m_pos := 0; var m_flag := 0; var m_max := 0.0; var m_us := 0; var m_n := 0; var m_worst := 0
    var per_length := {}
    for q in data.moves:
        var from := _v(q.from)
        var delta := Vector3(float(q.delta[0]),0,float(q.delta[1]))
        var s := Time.get_ticks_usec()
        var to: Vector3 = col.move(from,delta)
        var us := Time.get_ticks_usec()-s
        m_us += us
        m_worst = maxi(m_worst,us)
        m_n += 1
        var key := str(snappedf(delta.length(),0.001))
        var bucket: Dictionary = per_length.get(key,{"n":0,"us":0})
        bucket.n += 1
        bucket.us += us
        per_length[key] = bucket
        var e := to.distance_to(_v(q.to))
        m_max = maxf(m_max,e)
        var flags_ok: bool = col.move_blocked == bool(q.blocked) and col.move_dropped == bool(q.dropped) and col.move_substeps == int(q.substeps)
        if e > TOLERANCE: m_pos += 1
        if not flags_ok: m_flag += 1
        if e > TOLERANCE or not flags_ok:
            m_mis += 1
            if m_mis <= 8: failures.append("move from %s delta %s: %s blocked=%s dropped=%s vs %s blocked=%s dropped=%s" % [from,delta,to,col.move_blocked,col.move_dropped,q.to,q.blocked,q.dropped])
    var buckets := {}
    for key in per_length: buckets[key] = snappedf(float(per_length[key].us)/per_length[key].n,0.1)
    report["moves"] = {"queries":m_n,"mismatches":m_mis,"positionOver1cm":m_pos,"flagDifferences":m_flag,"maxErrorM":m_max,
        "microsecondsPerMove":snappedf(float(m_us)/maxi(1,m_n),0.1),"worstMicroseconds":m_worst,"microsecondsByDisplacementM":buckets,
        "csharpMicrosecondsPerMove":data.get("csharpMicrosecondsPerMove")}

    # Chained walks (4 m/s at 60 Hz): each step starts from the port's own previous result.
    var w_div := 0; var w_steps := 0; var w_step_mis := 0; var w_max := 0.0; var w_us := 0; var w_worst := 0
    var walks_out := []
    for walk in data.walks:
        var p := _v(walk.from)
        var first := -1
        var worst := 0.0
        var i := 0
        for step in walk.steps:
            var delta := Vector3(float(step.delta[0]),0,float(step.delta[1]))
            var s := Time.get_ticks_usec()
            p = col.move(p,delta)
            var us := Time.get_ticks_usec()-s
            w_us += us
            w_worst = maxi(w_worst,us)
            w_steps += 1
            var e := p.distance_to(_v(step.to))
            worst = maxf(worst,e)
            if e > TOLERANCE or col.move_blocked != bool(step.blocked) or col.move_dropped != bool(step.dropped):
                w_step_mis += 1
                if first < 0: first = i
            i += 1
        w_max = maxf(w_max,worst)
        if first >= 0: w_div += 1
        walks_out.append({"firstDivergentStep":first,"maxErrorM":snappedf(worst,0.0001)})
    report["walks"] = {"walks":data.walks.size(),"stepsPerWalk":240,"walksDiverged":w_div,"stepMismatches":w_step_mis,"steps":w_steps,
        "maxErrorM":w_max,"microsecondsPerStep4mps60Hz":snappedf(float(w_us)/maxi(1,w_steps),0.1),"worstStepMicroseconds":w_worst,"perWalk":walks_out}
    if w_div > 0: failures.append("%d of %d chained walks diverged" % [w_div,data.walks.size()])

    # Raycasts and line of sight.
    var r_mis := 0; var r_tri := 0; var r_los := 0; var r_max := 0.0; var r_us := 0; var r_n := 0
    for q in data.rays:
        var a := _v(q.a)
        var b := _v(q.b)
        var s := Time.get_ticks_usec()
        var hit: bool = col.raycast(a,b)
        r_us += Time.get_ticks_usec()-s
        r_n += 1
        var frac := col.ray_fraction
        var tri := col.ray_triangle
        var los: bool = col.has_line_of_sight(a,b)
        if hit != bool(q.hit):
            r_mis += 1
            if r_mis <= 5: failures.append("ray %s->%s hit %s vs %s" % [a,b,hit,q.hit])
        elif hit:
            var e := absf(frac-float(q.fraction))*a.distance_to(b)
            r_max = maxf(r_max,e)
            if e > TOLERANCE:
                r_mis += 1
                if r_mis <= 5: failures.append("ray %s->%s distance error %f" % [a,b,e])
            if tri != int(q.tri): r_tri += 1
        if los != bool(q.los):
            r_los += 1
            if r_los <= 5: failures.append("line of sight %s->%s %s vs %s" % [a,b,los,q.los])
    report["rays"] = {"queries":r_n,"hitMismatches":r_mis,"lineOfSightMismatches":r_los,"differentTriangleSameDistance":r_tri,"maxHitErrorM":r_max,
        "microsecondsPerRay":snappedf(float(r_us)/maxi(1,r_n),0.1)}

    # Stand and snap.
    var s_mis := 0
    for q in data.stand:
        var p := _v(q.p)
        var can: bool = col.can_stand_at(p)
        var snap := col.snap_ground(p)
        var snap_ok := is_finite(snap)
        if can != bool(q.canStand) or snap_ok != bool(q.snapOk) or (snap_ok and absf(snap-float(q.snapY)) > TOLERANCE):
            s_mis += 1
            if s_mis <= 5: failures.append("stand at %s: can=%s snap=%s vs %s %s %s" % [p,can,snap,q.canStand,q.snapOk,q.snapY])
    report["stand"] = {"queries":data.stand.size(),"mismatches":s_mis}

    var total: int = g_n+m_n+w_steps+r_n*2+data.stand.size()
    var mism: int = g_mis+m_mis+w_step_mis+r_mis+r_los+s_mis
    report["totalComparisons"] = total
    report["totalMismatches"] = mism
    report["mismatchRate"] = float(mism)/maxi(1,total)
    report["failures"] = failures
    report["pass"] = failures.is_empty()
    var out := args[1] if args.size() > 1 else ProjectSettings.globalize_path("res://../../evidence/territories/%s/collision-client-port.json" % str(data.bg)).simplify_path()
    DirAccess.make_dir_recursive_absolute(out.get_base_dir())
    var file := FileAccess.open(out,FileAccess.WRITE)
    file.store_string(JSON.stringify(report,"  "))
    file.close()
    print(JSON.stringify({"pass":report.pass,"mismatches":mism,"comparisons":total,"moveUs":report.moves.microsecondsPerMove,
        "walkStepUs":report.walks.microsecondsPerStep4mps60Hz,"groundUs":report.ground.microsecondsPerQuery,"rayUs":report.rays.microsecondsPerRay,"out":out}))
    for f in failures.slice(0,12): printerr(f)
    quit(0 if failures.is_empty() else 1)
