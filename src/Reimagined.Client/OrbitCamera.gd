extends Node

# Shared follow/orbit camera for town, field (on foot, mounted, flying) and dungeon/combat scenes.
# Each scene keeps its own default framing (offset from the followed point and a look offset). The player's
# right-drag yaw/pitch and wheel zoom are stored as deltas from that default, so they persist across scene
# changes in this session and an untouched camera frames exactly as before.
# Movement input is rotated by the same yaw delta, so W always walks away from the camera and the default
# yaw keeps the previous world directions.

const MIN_PITCH := deg_to_rad(-10.0)
const MAX_PITCH := deg_to_rad(80.0)
const MIN_DISTANCE := 2.0
const MAX_DISTANCE := 25.0
const DRAG_THRESHOLD := 4.0      # pixels before a right press becomes a drag (a plain click stays a click)
const YAW_PER_PIXEL := 0.006
const PITCH_PER_PIXEL := 0.005
const ZOOM_STEP := 1.12
const GROUND_CLEARANCE := 0.4

var enabled := false
var yaw_delta := 0.0
var pitch_delta := 0.0
var zoom := 1.0                  # current distance multiplier (smoothed)
var zoom_target := 1.0
var default_pitch := 0.5         # of the scene framing used last; bounds pitch_delta
var default_distance := 8.0
var right_down := false
var dragging := false
var press_screen := Vector2i.ZERO   # cursor position (screen pixels) to restore after a drag
var dragged := Vector2.ZERO
var last_user_input_ms := -1000000   # last right-press/drag, wheel, middle click or Home (FightCameraAssist yields to it)
var applied_yaw := 0.0
var applied_pitch := 0.0
var applied_zoom := 1.0
# Wall-occlusion hook: (anchor_look_point: Vector3, eye: Vector3) -> Vector3. Proper occlusion will use the
# shared collision data once client and server share it; until then the eye is only kept above the ground.
var occlusion: Callable = func(_look: Vector3, eye: Vector3) -> Vector3: return eye

static func spherical(offset: Vector3) -> Vector3:
    # x = yaw, y = pitch, z = distance
    return Vector3(atan2(offset.x,offset.z),atan2(offset.y,Vector2(offset.x,offset.z).length()),offset.length())

static func from_spherical(yaw: float, pitch: float, distance: float) -> Vector3:
    return Vector3(sin(yaw)*cos(pitch),sin(pitch),cos(yaw)*cos(pitch))*distance

static func orbit_offset(default_offset: Vector3, yaw_offset: float, pitch_offset: float, zoom_factor: float) -> Vector3:
    if is_zero_approx(yaw_offset) and is_zero_approx(pitch_offset) and is_equal_approx(zoom_factor,1.0):
        return default_offset
    var s := spherical(default_offset)
    var pitch := clampf(s.y+pitch_offset,MIN_PITCH,MAX_PITCH)
    var distance := clampf(s.z*zoom_factor,MIN_DISTANCE,MAX_DISTANCE)
    return from_spherical(s.x+yaw_offset,pitch,distance)

# Screen-relative input (x right, y = +back/-forward as WASD gives it) to a world ground direction.
# base_yaw is any rotation the scene already applied at the default framing (Sastasha rooms).
static func world_direction(input: Vector2, yaw_offset: float, base_yaw: float = 0.0) -> Vector2:
    var angle := yaw_offset+base_yaw
    if is_zero_approx(angle): return input
    var turned := Vector3(input.x,0.0,input.y).rotated(Vector3.UP,angle)
    return Vector2(turned.x,turned.z)

static func clamp_pitch_offset(pitch_offset: float, scene_pitch: float) -> float:
    return clampf(pitch_offset,MIN_PITCH-scene_pitch,MAX_PITCH-scene_pitch)

static func clamp_zoom(factor: float, scene_distance: float) -> float:
    return clampf(factor,MIN_DISTANCE/maxf(scene_distance,0.01),MAX_DISTANCE/maxf(scene_distance,0.01))

func to_world(input: Vector2, base_yaw: float = 0.0) -> Vector2:
    return world_direction(input,yaw_delta,base_yaw)

func reset_view() -> void:
    yaw_delta = 0.0
    pitch_delta = 0.0
    zoom_target = 1.0

func offset(default_offset: Vector3) -> Vector3:
    return orbit_offset(default_offset,yaw_delta,pitch_delta,zoom)

# Called every frame by the active scene. anchor = followed point (predicted player), look_offset relative
# to the anchor in the default framing (rotated with the yaw delta). rate = the scene's follow rate (1/s).
func follow(camera: Camera3D, anchor: Vector3, default_offset: Vector3, look_offset: Vector3, delta: float, rate: float, ground: Callable = Callable()) -> void:
    var s := spherical(default_offset)
    default_pitch = s.y
    default_distance = s.z
    pitch_delta = clamp_pitch_offset(pitch_delta,default_pitch)
    zoom_target = clamp_zoom(zoom_target,default_distance)
    zoom = lerpf(zoom,zoom_target,1.0-exp(-delta*10.0)) if absf(zoom-zoom_target) > 0.0005 else zoom_target
    # Orbit input acts immediately: rotate/scale the camera's current offset by this frame's change, then
    # follow with the scene's usual smoothing (which also keeps manual camera placement in checks intact).
    var turn := yaw_delta-applied_yaw
    var tilt := pitch_delta-applied_pitch
    var scale := zoom/maxf(applied_zoom,0.0001)
    if not is_zero_approx(turn) or not is_zero_approx(tilt) or not is_equal_approx(scale,1.0):
        var current := spherical(camera.position-anchor)
        camera.position = anchor+from_spherical(current.x+turn,clampf(current.y+tilt,MIN_PITCH,MAX_PITCH),
            clampf(current.z*scale,MIN_DISTANCE*0.5,MAX_DISTANCE*1.5))
    applied_yaw = yaw_delta
    applied_pitch = pitch_delta
    applied_zoom = zoom
    var eye := anchor+offset(default_offset)
    camera.position = camera.position.lerp(eye,1.0-exp(-delta*rate))
    var look := anchor+Vector3(look_offset.x,0.0,look_offset.z).rotated(Vector3.UP,yaw_delta)+Vector3.UP*look_offset.y
    camera.position = occlusion.call(look,camera.position)
    if ground.is_valid():
        var floor_height = ground.call(camera.position.x,camera.position.z)
        if floor_height is float and is_finite(floor_height) and camera.position.y < floor_height+GROUND_CLEARANCE:
            camera.position.y = floor_height+GROUND_CLEARANCE
    if camera.position.distance_squared_to(look) > 0.0001:
        var up := Vector3.UP if absf((look-camera.position).normalized().y) < 0.999 else Vector3.FORWARD
        camera.look_at(look,up)

# Immediate placement on scene entry (no smoothing from the previous scene's camera).
func place(camera: Camera3D, anchor: Vector3, default_offset: Vector3, look_offset: Vector3) -> void:
    var s := spherical(default_offset)
    default_pitch = s.y
    default_distance = s.z
    applied_yaw = yaw_delta
    applied_pitch = pitch_delta
    applied_zoom = zoom
    camera.position = anchor+offset(default_offset)
    var look := anchor+Vector3(look_offset.x,0.0,look_offset.z).rotated(Vector3.UP,yaw_delta)+Vector3.UP*look_offset.y
    if camera.position.distance_squared_to(look) > 0.0001: camera.look_at(look)

func _release_capture() -> void:
    if dragging:
        Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
        # Screen → window client coordinates, independent of the canvas_items stretch of the viewport.
        DisplayServer.warp_mouse(press_screen-DisplayServer.window_get_position())
    dragging = false
    right_down = false

func set_enabled(active: bool) -> void:
    if enabled == active: return
    enabled = active
    if not active: _release_capture()

func _notification(what: int) -> void:
    if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_WM_WINDOW_FOCUS_OUT:
        _release_capture()

func _input(event: InputEvent) -> void:
    if not right_down: return
    if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_RIGHT and not event.pressed:
        var was_drag := dragging
        _release_capture()
        if was_drag: get_viewport().set_input_as_handled()
    elif event is InputEventMouseMotion:
        if not dragging:
            dragged += event.relative
            if dragged.length() < DRAG_THRESHOLD: return
            dragging = true
            Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
        last_user_input_ms = Time.get_ticks_msec()
        yaw_delta = wrapf(yaw_delta-event.relative.x*YAW_PER_PIXEL,-PI,PI)
        pitch_delta = clamp_pitch_offset(pitch_delta+event.relative.y*PITCH_PER_PIXEL,default_pitch)
        get_viewport().set_input_as_handled()

# Presses and wheel arrive here only when no interface control took them, so drags never start over UI.
func _unhandled_input(event: InputEvent) -> void:
    if not enabled: return
    if event is InputEventMouseButton and event.pressed:
        match event.button_index:
            MOUSE_BUTTON_RIGHT:
                last_user_input_ms = Time.get_ticks_msec()
                right_down = true
                dragging = false
                dragged = Vector2.ZERO
                press_screen = DisplayServer.mouse_get_position()
            MOUSE_BUTTON_WHEEL_UP:
                last_user_input_ms = Time.get_ticks_msec()
                zoom_target = clamp_zoom(zoom_target/ZOOM_STEP,default_distance)
                get_viewport().set_input_as_handled()
            MOUSE_BUTTON_WHEEL_DOWN:
                last_user_input_ms = Time.get_ticks_msec()
                zoom_target = clamp_zoom(zoom_target*ZOOM_STEP,default_distance)
                get_viewport().set_input_as_handled()
            MOUSE_BUTTON_MIDDLE:
                last_user_input_ms = Time.get_ticks_msec()
                reset_view()
                get_viewport().set_input_as_handled()
    elif event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_HOME:
        if get_viewport().gui_get_focus_owner() is LineEdit: return
        last_user_input_ms = Time.get_ticks_msec()
        reset_view()
        get_viewport().set_input_as_handled()
