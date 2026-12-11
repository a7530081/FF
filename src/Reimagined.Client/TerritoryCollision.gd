extends RefCounted

# Client port of the shared movement rule (src/Reimagined.Geometry: CollisionPack, CollisionWorld,
# CharacterMover, MaterialPolicy defaults) over a baked RCOL v1 pack
# (state/conversion-cache/territories/<bg>/collision/collision.rcol; layout in docs/territory-pipeline.md).
#
# The port follows the C# code statement by statement: same 2 m XZ grid and origin formula, same ascending
# triangle order per cell, same substep/resolve/step-up/snap/ledge logic and constants. Differences that do
# not change results by construction:
#   - each cell's solid triangles are split into a floor list (standable faces) and a blocker list, both in
#     ascending triangle order; the C# loops skip the other kind, so the visited sequences are identical;
#   - an XZ bounding-box rejection before clipping (a face whose box lies farther than the radius from the
#     body centre cannot produce contact or penetration).
# GDScript scalars are float64 while the C# library computes in float32, so positions can differ in the last
# bits; tests/client/TerritoryCollisionCheck.gd measures the agreement against vectors exported by
# tests/Reimagined.Geometry.Checks --export-vectors.
#
# Coordinates are FFXIV native world coordinates (Y up), as in the pack. Callers convert.
# Loading: load_async() parses and indexes on a WorkerThreadPool task; is_ready() polls. Queries are
# read-only afterwards and are meant for the main thread.

const CELL := 2.0
const SIGHT_MASK := 0x4000
const NO_STAND_MASK := 0x2000000
const SLAB_EPSILON := 0.01

# MoveSettings defaults (CharacterMover.cs).
var radius := 0.4
var height := 1.8
var step_height := 0.5
var max_slope_degrees := 50.0
var max_substep := 0.2
var snap_down := 0.6
var ledge_drop := true
var max_drop := 40.0
var step_depth := 0.15
var lip_height := 0.3          # rises up to this are climbed without the step-depth rule
var support_radius := 0.15     # 8-point support ring when no standable face is under the centre
const PROFILE_SPACING := 0.05  # swept step-up samples inside one substep
const THIN_STRIP := 0.025
const SUPPORT_RING := [[1.0, 0.0], [-1.0, 0.0], [0.0, 1.0], [0.0, -1.0], [0.70710677, 0.70710677], [0.70710677, -0.70710677], [-0.70710677, 0.70710677], [-0.70710677, -0.70710677]]
# float32 value of MathF.Cos(50 * PI / 180) as the C# library computes it (exported by --export-vectors).
var min_normal_y := 0.64278764

var path := ""
var error := ""
var triangle_count := 0
var bounds_min := Vector3.ZERO
var bounds_max := Vector3.ZERO
var origin_x := 0.0
var origin_z := 0.0
var cells_x := 1
var cells_z := 1
var load_msec := 0.0

var _v := PackedFloat32Array()        # 9 per triangle
var _n := PackedFloat32Array()        # unit normal, 3 per triangle
var _min_y := PackedFloat32Array()
var _max_y := PackedFloat32Array()
var _box := PackedFloat32Array()      # minX, maxX, minZ, maxZ per triangle
var _sight := PackedByteArray()       # 1 when the material carries 0x4000
var _floor_start := PackedInt32Array()
var _floor_tris := PackedInt32Array()
var _block_start := PackedInt32Array()
var _block_tris := PackedInt32Array()
var _poly := PackedFloat64Array()     # clip scratch, 48 values
var _f32 := PackedFloat32Array()      # float32 rounding scratch
var _task := -1
var _ready := false
var _mutex := Mutex.new()
# Results of the last ground query (avoids allocating a return container per call).
var ground_y := 0.0
var ground_triangle := -1

func _init() -> void:
    _poly.resize(48)
    _f32.resize(2)

# ---------------------------------------------------------------- loading

func load_async(rcol_path: String) -> void:
    path = rcol_path
    _task = WorkerThreadPool.add_task(_load_task.bind(rcol_path), false, "TerritoryCollision " + rcol_path.get_file())

func load_now(rcol_path: String) -> bool:
    path = rcol_path
    _load_task(rcol_path)
    return _ready

func is_ready() -> bool:
    if _task >= 0 and WorkerThreadPool.is_task_completed(_task):
        WorkerThreadPool.wait_for_task_completion(_task)
        _task = -1
    _mutex.lock()
    var ok := _ready
    _mutex.unlock()
    return ok and _task < 0

func is_loading() -> bool:
    return _task >= 0

func wait() -> bool:
    if _task >= 0:
        WorkerThreadPool.wait_for_task_completion(_task)
        _task = -1
    return _ready

func _fail(text: String) -> void:
    _mutex.lock()
    error = text
    _mutex.unlock()

func _load_task(rcol_path: String) -> void:
    var started := Time.get_ticks_usec()
    if not FileAccess.file_exists(rcol_path):
        _fail("Missing collision pack: " + rcol_path)
        return
    var bytes := FileAccess.get_file_as_bytes(rcol_path)
    if bytes.size() < 48 or bytes.slice(0, 4).get_string_from_ascii() != "RCOL":
        _fail("Not an RCOL collision pack: " + rcol_path)
        return
    if bytes.decode_u32(4) != 1:
        _fail("Unsupported RCOL version")
        return
    var n := bytes.decode_u32(8)
    var vertex_end := 48 + n * 36
    if bytes.size() < vertex_end + n * 12:
        _fail("Truncated RCOL pack")
        return
    var v := bytes.slice(48, vertex_end).to_float32_array()
    var materials := bytes.slice(vertex_end, vertex_end + n * 8).to_int64_array()
    # Bounds are recomputed from the vertices (CollisionPack constructor), not read from the header.
    var lo := Vector3(INF, INF, INF)
    var hi := Vector3(-INF, -INF, -INF)
    for i in range(0, v.size(), 3):
        var p := Vector3(v[i], v[i + 1], v[i + 2])
        lo = lo.min(p)
        hi = hi.max(p)
    if n == 0:
        lo = Vector3.ZERO
        hi = Vector3.ZERO
    # Grid (CollisionWorld constructor).
    var ox := floorf(lo.x / CELL) * CELL - CELL
    var oz := floorf(lo.z / CELL) * CELL - CELL
    var cx_count := maxi(1, int(ceilf((hi.x - ox) / CELL)) + 2)
    var cz_count := maxi(1, int(ceilf((hi.z - oz) / CELL)) + 2)
    var normals := PackedFloat32Array()
    normals.resize(n * 3)
    var min_y := PackedFloat32Array()
    min_y.resize(n)
    var max_y := PackedFloat32Array()
    max_y.resize(n)
    var box := PackedFloat32Array()
    box.resize(n * 4)
    var sight := PackedByteArray()
    sight.resize(n)
    var kind := PackedByteArray()      # 0 not solid, 1 floor, 2 blocker
    kind.resize(n)
    var cell_count := cx_count * cz_count
    var floor_counts := PackedInt32Array()
    floor_counts.resize(cell_count + 1)
    var block_counts := PackedInt32Array()
    block_counts.resize(cell_count + 1)
    var ranges := PackedInt32Array()
    ranges.resize(n * 4)
    var min_n := min_normal_y
    for t in n:
        var o := t * 9
        var ax := v[o]; var ay := v[o + 1]; var az := v[o + 2]
        var e1x := v[o + 3] - ax; var e1y := v[o + 4] - ay; var e1z := v[o + 5] - az
        var e2x := v[o + 6] - ax; var e2y := v[o + 7] - ay; var e2z := v[o + 8] - az
        var nx := e1y * e2z - e1z * e2y
        var ny := e1z * e2x - e1x * e2z
        var nz := e1x * e2y - e1y * e2x
        var length := sqrt(nx * nx + ny * ny + nz * nz)
        if length > 1e-12:
            nx /= length; ny /= length; nz /= length
        else:
            nx = 0.0; ny = 0.0; nz = 0.0
        normals[t * 3] = nx
        normals[t * 3 + 1] = ny
        normals[t * 3 + 2] = nz
        min_y[t] = minf(ay, minf(v[o + 4], v[o + 7]))
        max_y[t] = maxf(ay, maxf(v[o + 4], v[o + 7]))
        var bx0 := minf(ax, minf(v[o + 3], v[o + 6]))
        var bx1 := maxf(ax, maxf(v[o + 3], v[o + 6]))
        var bz0 := minf(az, minf(v[o + 5], v[o + 8]))
        var bz1 := maxf(az, maxf(v[o + 5], v[o + 8]))
        box[t * 4] = bx0; box[t * 4 + 1] = bx1; box[t * 4 + 2] = bz0; box[t * 4 + 3] = bz1
        var m: int = materials[t]
        sight[t] = 1 if (m & SIGHT_MASK) != 0 else 0
        # MaterialPolicy.Default: everything collides; standing refused for 0x2000000 and low bits == 0x11.
        if not (length > 1e-12):
            kind[t] = 0
            continue
        var stand_material := (m & NO_STAND_MASK) == 0 and (m & 0x1F) != 0x11
        # Compare with the float32-stored normal, as the C# arrays hold float32.
        var floor_face := normals[t * 3 + 1] >= min_n and stand_material
        kind[t] = 1 if floor_face else 2
        var x0 := clampi(floori((bx0 - ox) / CELL), 0, cx_count - 1)
        var x1 := clampi(floori((bx1 - ox) / CELL), 0, cx_count - 1)
        var z0 := clampi(floori((bz0 - oz) / CELL), 0, cz_count - 1)
        var z1 := clampi(floori((bz1 - oz) / CELL), 0, cz_count - 1)
        ranges[t * 4] = x0; ranges[t * 4 + 1] = x1; ranges[t * 4 + 2] = z0; ranges[t * 4 + 3] = z1
        for z in range(z0, z1 + 1):
            for x in range(x0, x1 + 1):
                if floor_face: floor_counts[z * cx_count + x] += 1
                else: block_counts[z * cx_count + x] += 1
    var floor_start := PackedInt32Array()
    floor_start.resize(cell_count + 1)
    var block_start := PackedInt32Array()
    block_start.resize(cell_count + 1)
    for i in cell_count:
        floor_start[i + 1] = floor_start[i] + floor_counts[i]
        block_start[i + 1] = block_start[i] + block_counts[i]
    var floor_tris := PackedInt32Array()
    floor_tris.resize(floor_start[cell_count])
    var block_tris := PackedInt32Array()
    block_tris.resize(block_start[cell_count])
    var floor_fill := PackedInt32Array()
    floor_fill.resize(cell_count)
    var block_fill := PackedInt32Array()
    block_fill.resize(cell_count)
    for t in n:
        var k := kind[t]
        if k == 0: continue
        for z in range(ranges[t * 4 + 2], ranges[t * 4 + 3] + 1):
            for x in range(ranges[t * 4], ranges[t * 4 + 1] + 1):
                var c := z * cx_count + x
                if k == 1:
                    floor_tris[floor_start[c] + floor_fill[c]] = t
                    floor_fill[c] += 1
                else:
                    block_tris[block_start[c] + block_fill[c]] = t
                    block_fill[c] += 1
    _mutex.lock()
    _v = v; _n = normals; _min_y = min_y; _max_y = max_y; _box = box; _sight = sight
    _floor_start = floor_start; _floor_tris = floor_tris; _block_start = block_start; _block_tris = block_tris
    triangle_count = n; bounds_min = lo; bounds_max = hi
    origin_x = ox; origin_z = oz; cells_x = cx_count; cells_z = cz_count
    load_msec = (Time.get_ticks_usec() - started) / 1000.0
    _ready = true
    _mutex.unlock()

# ---------------------------------------------------------------- CollisionWorld

func inside_grid(x: float, z: float) -> bool:
    return x >= origin_x and z >= origin_z and x < origin_x + cells_x * CELL and z < origin_z + cells_z * CELL

func normal_y(t: int) -> float:
    return _n[t * 3 + 1]

func height_at(t: int, x: float, z: float) -> float:
    # NAN when (x,z) is outside the triangle's XZ projection (CollisionWorld.HeightAt).
    var o := t * 9
    var ax := _v[o]; var ay := _v[o + 1]; var az := _v[o + 2]
    var ux := _v[o + 3] - ax; var uy := _v[o + 4] - ay; var uz := _v[o + 5] - az
    var vx := _v[o + 6] - ax; var vy := _v[o + 7] - ay; var vz := _v[o + 8] - az
    var den := ux * vz - uz * vx
    if absf(den) < 1e-9: return NAN
    var ox := x - ax; var oz := z - az
    var p := (ox * vz - oz * vx) / den
    var q := (ux * oz - uz * ox) / den
    if p < -1e-5 or q < -1e-5 or p + q > 1.0 + 1e-5: return NAN
    return ay + p * uy + q * vy

# Multi-level ground: highest standable face at (x,z) with height in [y_bottom, y_top]. Result in ground_y /
# ground_triangle. (CollisionWorld.TryGetGround with the mover's minimum normal.)
func try_ground(x: float, z: float, y_top: float, y_bottom: float) -> bool:
    ground_y = -INF
    ground_triangle = -1
    if not _ready or not inside_grid(x, z): return false
    var c := int(floorf((z - origin_z) / CELL)) * cells_x + int(floorf((x - origin_x) / CELL))
    var tris := _floor_tris
    var v := _v
    for i in range(_floor_start[c], _floor_start[c + 1]):
        var t: int = tris[i]
        if _min_y[t] > y_top or _max_y[t] < y_bottom: continue
        var o := t * 9
        var ax := v[o]; var ay := v[o + 1]; var az := v[o + 2]
        var ux := v[o + 3] - ax; var uz := v[o + 5] - az
        var vx := v[o + 6] - ax; var vz := v[o + 8] - az
        var den := ux * vz - uz * vx
        if absf(den) < 1e-9: continue
        var px := x - ax; var pz := z - az
        var p := (px * vz - pz * vx) / den
        var q := (ux * pz - uz * px) / den
        if p < -1e-5 or q < -1e-5 or p + q > 1.0 + 1e-5: continue
        var h := ay + p * (v[o + 4] - ay) + q * (v[o + 7] - ay)
        if h > y_top or h < y_bottom: continue
        if h > ground_y or (h == ground_y and t < ground_triangle):
            ground_y = h
            ground_triangle = t
    return ground_triangle >= 0

# Ground at or just below a point: floor within step height above, down to max_drop below
# (CharacterMover.TrySnapToGround). NAN when there is none.
func snap_ground(at: Vector3) -> float:
    return ground_y if try_support(at.x, at.z, at.y + step_height, at.y - max_drop) else NAN

# Floor at or just below y (within `above` metres above y), searching `below` metres down. NAN when none.
func floor_below(x: float, y: float, z: float, above: float = 0.5, below: float = 40.0) -> float:
    return ground_y if try_ground(x, z, y + above, y - below) else NAN

# ---------------------------------------------------------------- raycast

var ray_fraction := 1.0
var ray_triangle := -1

# First solid face hit by segment a->b (both faces), cells walked in XZ order (CollisionWorld.Raycast).
# sight_only = faces with 0x4000 (line of sight). Result in ray_fraction / ray_triangle.
func raycast(a: Vector3, b: Vector3, sight_only: bool = false) -> bool:
    ray_fraction = 1.0
    ray_triangle = -1
    if not _ready: return false
    var d := b - a
    var x := (a.x - origin_x) / CELL
    var z := (a.z - origin_z) / CELL
    var ex := (b.x - origin_x) / CELL
    var ez := (b.z - origin_z) / CELL
    var cx := floori(x); var cz := floori(z); var tx := floori(ex); var tz := floori(ez)
    var dx := ex - x; var dz := ez - z
    var sx := 1 if dx > 0 else -1
    var sz := 1 if dz > 0 else -1
    var t_delta_x := absf(1.0 / dx) if dx != 0 else INF
    var t_delta_z := absf(1.0 / dz) if dz != 0 else INF
    var t_max_x := ((cx + 1 - x) if sx > 0 else (x - cx)) * t_delta_x if dx != 0 else INF
    var t_max_z := ((cz + 1 - z) if sz > 0 else (z - cz)) * t_delta_z if dz != 0 else INF
    var best := INF
    var best_tri := -1
    var guard := absi(tx - cx) + absi(tz - cz) + 2
    var t_cell_start := 0.0
    while guard > 0:
        guard -= 1
        if cx >= 0 and cz >= 0 and cx < cells_x and cz < cells_z:
            var c := cz * cells_x + cx
            for list in 2:
                var start := _floor_start[c] if list == 0 else _block_start[c]
                var end := _floor_start[c + 1] if list == 0 else _block_start[c + 1]
                var tris := _floor_tris if list == 0 else _block_tris
                for i in range(start, end):
                    var t: int = tris[i]
                    if sight_only and _sight[t] == 0: continue
                    var f := _segment_triangle(a, d, t)
                    if f >= 0.0 and (f < best or (f == best and t < best_tri)):
                        best = f
                        best_tri = t
        var t_cell_end := minf(minf(t_max_x, t_max_z), 1.0)
        if best_tri >= 0 and best <= t_cell_end + 1e-6: break
        if cx == tx and cz == tz: break
        if t_max_x < t_max_z:
            t_cell_start = t_max_x
            t_max_x += t_delta_x
            cx += sx
        else:
            t_cell_start = t_max_z
            t_max_z += t_delta_z
            cz += sz
        if t_cell_start > 1.0: break
    if best_tri < 0: return false
    ray_fraction = best
    ray_triangle = best_tri
    return true

func has_line_of_sight(from: Vector3, to: Vector3) -> bool:
    return not raycast(from, to, true)

# Möller-Trumbore, both faces; returns the segment fraction in [0,1] or -1.
func _segment_triangle(origin: Vector3, dir: Vector3, t: int) -> float:
    var o := t * 9
    var v0 := Vector3(_v[o], _v[o + 1], _v[o + 2])
    var e1 := Vector3(_v[o + 3], _v[o + 4], _v[o + 5]) - v0
    var e2 := Vector3(_v[o + 6], _v[o + 7], _v[o + 8]) - v0
    var p := dir.cross(e2)
    var det := e1.dot(p)
    if absf(det) < 1e-12: return -1.0
    var inv := 1.0 / det
    var s := origin - v0
    var u := s.dot(p) * inv
    if u < 0.0 or u > 1.0: return -1.0
    var q := s.cross(e1)
    var w := dir.dot(q) * inv
    if w < 0.0 or u + w > 1.0: return -1.0
    var f := e2.dot(q) * inv
    return f if f >= 0.0 and f <= 1.0 else -1.0

# ---------------------------------------------------------------- CharacterMover

var move_blocked := false
var move_dropped := false
var move_substeps := 0

# True when a character can stand with its feet at this point without penetrating walls.
func can_stand_at(feet: Vector3, tolerance: float = 0.1) -> bool:
    if not try_support(feet.x, feet.z, feet.y + tolerance, feet.y - tolerance): return false
    return not _penetrates(feet.x, feet.z, feet.y)

# CharacterMover.TryGetSupport: the standable face under the centre, otherwise the highest standable face under
# any of 8 points at support_radius. Result in ground_y.
func try_support(x: float, z: float, y_top: float, y_bottom: float) -> bool:
    if try_ground(x, z, y_top, y_bottom): return true
    var r := support_radius
    if not (r > 0.0): return false
    var found := false
    var best := -INF
    for u in SUPPORT_RING:
        if try_ground(x + u[0] * r, z + u[1] * r, y_top, y_bottom) and ground_y > best:
            best = ground_y
            found = true
    ground_y = best
    return found

func _has_step_depth(x: float, z: float, ux: float, uz: float, h: float) -> bool:
    return try_ground(x + ux * step_depth, z + uz * step_depth, h + step_height, h - 0.1)

func _is_thin_strip(x: float, z: float, ux: float, uz: float, h: float) -> bool:
    return not try_ground(x + ux * THIN_STRIP, z + uz * THIN_STRIP, h + 0.1, h - 0.1)         and not try_ground(x - ux * THIN_STRIP, z - uz * THIN_STRIP, h + 0.1, h - 0.1)

# Move a grounded character by a horizontal displacement (Y of delta ignored). Returns the new feet position;
# move_blocked / move_dropped / move_substeps describe the result (CharacterMover.Move).
func move(feet: Vector3, delta: Vector3) -> Vector3:
    move_blocked = false
    move_dropped = false
    move_substeps = 0
    var length := sqrt(delta.x * delta.x + delta.z * delta.z)
    if not (length > 1e-6) or not is_finite(length) or not _ready: return feet
    # The substep count follows the C# float32 arithmetic, so a displacement of exactly n x 0.2 m gives n
    # substeps as there (float64 would round some of them up to n + 1).
    var steps := maxi(1, int(ceilf(_round32(_round32(sqrt(_round32(_round32(delta.x * delta.x) + _round32(delta.z * delta.z)))) / _round32(max_substep)))))
    move_substeps = steps
    var sx := delta.x / steps
    var sz := delta.z / steps
    var p := feet
    for i in steps:
        if not _substep(p, sx, sz):
            move_blocked = true
            break
        move_dropped = move_dropped or _sub_dropped
        if absf(_sub_x - (p.x + sx)) + absf(_sub_z - (p.z + sz)) > 1e-4: move_blocked = true   # slid
        p = Vector3(_sub_x, _sub_y, _sub_z)
    return p

func _round32(x: float) -> float:
    _f32[0] = x
    return _f32[0]

var _sub_x := 0.0
var _sub_y := 0.0
var _sub_z := 0.0
var _sub_dropped := false
var _rx := 0.0
var _rz := 0.0

func _substep(from: Vector3, dx: float, dz: float) -> bool:
    _sub_dropped = false
    if not _resolve(from.x, from.z, from.x + dx, from.z + dz, from.y): return false
    var px := _rx
    var pz := _rz
    var move_x := px - from.x
    var move_z := pz - from.z
    var moved := sqrt(move_x * move_x + move_z * move_z)
    if moved < 1e-5: return false
    var feet_y := from.y
    var ux := move_x / moved
    var uz := move_z / moved
    # Swept step-up rule: sampled every PROFILE_SPACING (sample count in float32 as the C# library).
    var samples := int(ceilf(_round32(_round32(moved) / _round32(PROFILE_SPACING)))) - 1
    for i in range(1, samples + 1):
        var f := _round32(float(i) / float(samples + 1))
        var sx := from.x + move_x * f
        var sz := from.z + move_z * f
        if not try_ground(sx, sz, feet_y + step_height, feet_y + lip_height + 1e-3): continue
        var h := ground_y
        if not _has_step_depth(sx, sz, ux, uz, h) and not _is_thin_strip(sx, sz, ux, uz, h): return false
    var g := 0.0
    var grounded := try_support(px, pz, feet_y + step_height, feet_y - snap_down)
    g = ground_y
    if grounded and g > feet_y + lip_height and not _has_step_depth(px, pz, ux, uz, g):
        # Step up: a raised sliver thinner than THIN_STRIP is not a rail; the body passes at its own level.
        if not _is_thin_strip(px, pz, ux, uz, g): return false
        grounded = try_support(px, pz, feet_y + lip_height, feet_y - snap_down)
        g = ground_y
    if not grounded:
        if ledge_drop and try_ground(px, pz, feet_y - snap_down, feet_y - max_drop):
            g = ground_y
            _sub_dropped = true
        else:
            return false
    if g > feet_y and _penetrates(px, pz, g): return false   # headroom / walls at the stepped-up height
    if g < feet_y and _penetrates(px, pz, g):
        # Going down beside a face: push away on the side we are already on (at most one radius) and require
        # floor there at the same level; otherwise keep the level being left while the body is still over it.
        var ok := true
        var rx := px
        var rz := pz
        var g2 := g
        if not _resolve(px, pz, px, pz, g): ok = false
        else:
            rx = _rx
            rz = _rz
            if (rx - px) * (rx - px) + (rz - pz) * (rz - pz) > radius * radius * 1.01: ok = false
            elif not try_support(rx, rz, g + step_height, g - snap_down) or ground_y > g + 0.1: ok = false
            else:
                g2 = ground_y
                if _penetrates(rx, rz, g2): ok = false
        if ok:
            px = rx
            pz = rz
            g = g2
        elif not _sub_dropped and try_support(px, pz, feet_y + 0.05, feet_y - 0.05) and not _penetrates(px, pz, ground_y):
            g = ground_y
        else:
            return false
    _sub_x = px
    _sub_y = g
    _sub_z = pz
    return true

# Push (px,pz) out of every blocking face in the body slab, preferring the side of the previous position.
# Result in _rx/_rz (CharacterMover.Resolve).
func _resolve(prev_x: float, prev_z: float, px: float, pz: float, feet_y: float) -> bool:
    var r := radius
    var lo := feet_y + step_height + SLAB_EPSILON
    var hi := feet_y + height
    var tris := _block_tris
    var starts := _block_start
    for iteration in 8:
        var any := false
        var x0 := clampi(floori((px - r - origin_x) / CELL), 0, cells_x - 1)
        var x1 := clampi(floori((px + r - origin_x) / CELL), 0, cells_x - 1)
        var z0 := clampi(floori((pz - r - origin_z) / CELL), 0, cells_z - 1)
        var z1 := clampi(floori((pz + r - origin_z) / CELL), 0, cells_z - 1)
        for cz in range(z0, z1 + 1):
            for cx in range(x0, x1 + 1):
                var c := cz * cells_x + cx
                for i in range(starts[c], starts[c + 1]):
                    var t: int = tris[i]
                    if _max_y[t] < lo or _min_y[t] > hi: continue
                    var b := t * 4
                    if _box[b] > px + r or _box[b + 1] < px - r or _box[b + 2] > pz + r or _box[b + 3] < pz - r: continue
                    if not _contact(t, px, pz, lo, hi, prev_x, prev_z): continue
                    px += _cn_x * _c_push
                    pz += _cn_z * _c_push
                    any = true
        if not any:
            _rx = px
            _rz = pz
            return true
    _rx = px
    _rz = pz
    return not _penetrates(px, pz, feet_y)

func _penetrates(px: float, pz: float, feet_y: float) -> bool:
    var r := radius - 2e-3
    var lo := feet_y + step_height + SLAB_EPSILON
    var hi := feet_y + height
    var x0 := clampi(floori((px - r - origin_x) / CELL), 0, cells_x - 1)
    var x1 := clampi(floori((px + r - origin_x) / CELL), 0, cells_x - 1)
    var z0 := clampi(floori((pz - r - origin_z) / CELL), 0, cells_z - 1)
    var z1 := clampi(floori((pz + r - origin_z) / CELL), 0, cells_z - 1)
    var tris := _block_tris
    var starts := _block_start
    for cz in range(z0, z1 + 1):
        for cx in range(x0, x1 + 1):
            var c := cz * cells_x + cx
            for i in range(starts[c], starts[c + 1]):
                var t: int = tris[i]
                if _max_y[t] < lo or _min_y[t] > hi: continue
                var b := t * 4
                if _box[b] > px + r or _box[b + 1] < px - r or _box[b + 2] > pz + r or _box[b + 3] < pz - r: continue
                var count := _clip_to_slab(t, lo, hi)
                if count < 2: continue
                _closest(count, px, pz)
                if _cl_inside or _cl_dist < r: return true
    return false

var _cn_x := 0.0
var _cn_z := 0.0
var _c_push := 0.0

# Contact of the body circle at (px,pz) with face t clipped to [lo,hi] (CharacterMover.Contact).
func _contact(t: int, px: float, pz: float, lo: float, hi: float, prev_x: float, prev_z: float) -> bool:
    var r := radius
    var count := _clip_to_slab(t, lo, hi)
    if count < 2: return false
    _closest(count, px, pz)
    var d := _cl_dist
    if not _cl_inside and d >= r - 1e-4: return false
    if _cl_inside or d < 1e-6:
        var nx: float = _n[t * 3]
        var nz: float = _n[t * 3 + 2]
        var hl := sqrt(nx * nx + nz * nz)
        if hl < 1e-4:
            nx = prev_x - px
            nz = prev_z - pz
            hl = sqrt(nx * nx + nz * nz)
            if hl < 1e-6: return false
        nx /= hl
        nz /= hl
        if (prev_x - px) * nx + (prev_z - pz) * nz < 0:
            nx = -nx
            nz = -nz
        var exit := -INF
        for k in count:
            exit = maxf(exit, (_poly[k * 3] - px) * nx + (_poly[k * 3 + 2] - pz) * nz)
        _cn_x = nx
        _cn_z = nz
        _c_push = maxf(0.0, exit) + r
        return true
    var nx2 := (px - _cl_x) / d
    var nz2 := (pz - _cl_z) / d
    if (prev_x - _cl_x) * nx2 + (prev_z - _cl_z) * nz2 < -1e-6:
        # Crossed a zero-thickness face during this substep: push back to the side we came from.
        _cn_x = -nx2
        _cn_z = -nz2
        _c_push = d + r
    else:
        _cn_x = nx2
        _cn_z = nz2
        _c_push = r - d
    return true

# Clip triangle t to lo <= y <= hi. Scratch layout as in C#: polygon A at _poly[0..23], B at _poly[24..47];
# the result is in A. Returns the vertex count (CharacterMover.ClipToSlab).
func _clip_to_slab(t: int, lo: float, hi: float) -> int:
    var o := t * 9
    for i in 9:
        _poly[i] = _v[o + i]
    var n := _clip_plane(0, 3, 24, lo, true)
    if n == 0: return 0
    return _clip_plane(24, n, 0, hi, false)

func _clip_plane(src: int, count: int, dst: int, level: float, keep_above: bool) -> int:
    var n := 0
    for i in count:
        var j := (i + 1) % count
        var ay: float = _poly[src + i * 3 + 1]
        var by: float = _poly[src + j * 3 + 1]
        var ain := ay >= level if keep_above else ay <= level
        var bin := by >= level if keep_above else by <= level
        if ain:
            _poly[dst + n * 3] = _poly[src + i * 3]
            _poly[dst + n * 3 + 1] = ay
            _poly[dst + n * 3 + 2] = _poly[src + i * 3 + 2]
            n += 1
        if ain != bin and n < 8:
            var f := (level - ay) / (by - ay)
            _poly[dst + n * 3] = _poly[src + i * 3] + f * (_poly[src + j * 3] - _poly[src + i * 3])
            _poly[dst + n * 3 + 1] = level
            _poly[dst + n * 3 + 2] = _poly[src + i * 3 + 2] + f * (_poly[src + j * 3 + 2] - _poly[src + i * 3 + 2])
            n += 1
    return n

var _cl_x := 0.0
var _cl_z := 0.0
var _cl_dist := 0.0
var _cl_inside := false

# Closest XZ point of the convex polygon A to (px,pz) (CharacterMover.Closest).
func _closest(count: int, px: float, pz: float) -> void:
    var poly := _poly
    var best := INF
    _cl_x = poly[0]
    _cl_z = poly[2]
    var area := 0.0
    var pos := 0
    var neg := 0
    for i in count:
        var j := (i + 1) % count
        var ax := poly[i * 3]; var az := poly[i * 3 + 2]; var bx := poly[j * 3]; var bz := poly[j * 3 + 2]
        var ex := bx - ax; var ez := bz - az
        var l2 := ex * ex + ez * ez
        var f := clampf(((px - ax) * ex + (pz - az) * ez) / l2, 0.0, 1.0) if l2 > 1e-12 else 0.0
        var qx := ax + f * ex; var qz := az + f * ez
        var d2 := (px - qx) * (px - qx) + (pz - qz) * (pz - qz)
        if d2 < best:
            best = d2
            _cl_x = qx
            _cl_z = qz
        var cross := ex * (pz - az) - ez * (px - ax)
        area += ax * bz - bx * az
        if cross > 1e-7: pos += 1
        elif cross < -1e-7: neg += 1
    _cl_dist = sqrt(best)
    _cl_inside = absf(area) > 1e-5 and (pos == 0 or neg == 0) and _cl_dist > 1e-6
