extends CanvasLayer

# Shared loading cover for every scene change onto a streamed original territory: the Ul'dah town
# (TerritoryTown, 130/131), the seamless field (w1f1) and territory-bound duties (Toto-Rak f1r1).
# It stays up until the collision pack is indexed and the base pack plus every cell within READY_RADIUS of the
# arrival point are attached. While it is up the owner holds movement input, and the opaque shade hides the
# scene, so a duty fight that the authority has already started is not shown over a missing floor.
# The authority does not wait for the client: combat keeps running behind the cover (docs/client-v31.md).

const READY_RADIUS := 96.0

var active := false
var title := ""
var stream = null           # TerritoryStream
var collision = null        # TerritoryCollision (may be null: scene only)
var started_usec := 0
var load_log: Array = []    # {title, seconds, cellsAttached, reason}
var _label: Label
# After the readiness test passes the cover stays up for WARM_FRAMES more rendered frames: the cells attached in the last
# loading frames are drawn for the first time behind the shade (GPU pipeline and first-draw cost), so the first uncovered
# frame is an ordinary one. TerritoryStream.open() already creates the variant shader objects (BgMaterial.warm_shaders).
const WARM_FRAMES := 3
var _hold := 0
var hold_log: Array = []    # evidence: {title, heldFrames}

func cancel_hold() -> void:
    _hold = 0

func holding() -> bool:
    return _hold > 0

# Keeps the shade visible for `frames` more frames from now (the caller has already decided the territory is ready).
func hold(frames: int = WARM_FRAMES) -> void:
    _hold = maxi(_hold, frames)
    visible = true

func _process(_delta: float) -> void:
    if _hold <= 0: return
    _hold -= 1
    if _hold == 0:
        hold_log.append({"title": title, "heldFrames": WARM_FRAMES})
        if hold_log.size() > 32: hold_log.pop_front()
        if not active: visible = false

func _init() -> void:
    layer = 40
    visible = false
    var shade := ColorRect.new()
    shade.color = Color(0.03, 0.03, 0.04, 1.0)
    shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    shade.mouse_filter = Control.MOUSE_FILTER_STOP
    add_child(shade)
    _label = Label.new()
    _label.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
    _label.add_theme_font_size_override("font_size", 22)
    _label.add_theme_color_override("font_color", Color("e9d7ab"))
    _label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    add_child(_label)

# Plain cover with a caption (TerritoryTown drives its own readiness and only uses the shade).
func show_text(text: String) -> void:
    _label.text = text
    if not visible: visible = true

func begin(place_name: String, territory_stream, territory_collision) -> void:
    active = true
    title = place_name
    stream = territory_stream
    collision = territory_collision
    started_usec = Time.get_ticks_usec()
    show_text("%s　載入中⋯⋯" % place_name)

func seconds() -> float:
    return (Time.get_ticks_usec() - started_usec) / 1000000.0

# Per frame while active, with the arrival / character point in native world metres. True while covering.
func poll(focus_native: Vector3) -> bool:
    if not active: return false
    if stream == null or not is_instance_valid(stream):
        finish("stream-gone")
        return false
    if collision != null:
        if not str(collision.error).is_empty():
            finish("collision-error: " + str(collision.error))
            return false
        if not collision.is_ready(): return true
    if not cells_ready(stream, focus_native, READY_RADIUS): return true
    finish("ready")
    return false

func finish(reason: String) -> void:
    if not active: return
    active = false
    if reason == "ready": hold()
    else: visible = false
    var cells: int = stream.loaded_cells().size() if stream != null and is_instance_valid(stream) else 0
    load_log.append({"title": title, "seconds": snappedf(seconds(), 0.01), "cellsAttached": cells, "reason": reason})
    if load_log.size() > 32: load_log.pop_front()

# Base pack attached and no unattached cell within `radius` (XZ distance to the cell AABB) of `at`.
static func cells_ready(territory_stream, at: Vector3, radius: float = READY_RADIUS) -> bool:
    var loaded: Array = territory_stream.loaded_cells()
    if not loaded.has("base"): return false
    var cells: Dictionary = territory_stream.manifest.get("cells", {})
    for key in cells:
        if loaded.has(key): continue
        var box: Array = cells[key].get("aabb", [[0, 0, 0], [0, 0, 0]])
        var dx := maxf(0.0, maxf(float(box[0][0]) - at.x, at.x - float(box[1][0])))
        var dz := maxf(0.0, maxf(float(box[0][2]) - at.z, at.z - float(box[1][2])))
        if sqrt(dx * dx + dz * dz) <= radius: return false
    return true
