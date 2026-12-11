extends RefCounted

# Game-like name plates (task "Name plates", docs/client-v31.md "Story chain in the client"): a plate keeps one modest screen size
# at every distance (Label3D.fixed_size; nothing grows when the camera is close) and fades out between FADE_START and FADE_END
# metres from the camera. The glyph height on a 1440 x 900 viewport is about SCREEN_PX pixels (calibrated: font 28 at pixel_size
# 0.0009 drew about 32 px, so screen height ~ 1270 * font_size * pixel_size).

const FONT_SIZE := 30
const SCREEN_PX := 17.0
const FADE_START := 14.0
const FADE_END := 32.0

static func style(label: Label3D, screen_px: float = SCREEN_PX) -> void:
    label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
    label.fixed_size = true
    label.no_depth_test = true
    label.font_size = FONT_SIZE
    label.pixel_size = screen_px / (1270.0 * FONT_SIZE)
    label.outline_size = 7

# Alpha for a plate `distance` metres from the camera.
static func alpha_for(distance: float, start: float = FADE_START, end: float = FADE_END) -> float:
    if distance <= start: return 1.0
    if distance >= end: return 0.0
    return 1.0 - (distance - start) / (end - start)

static func fade(label: Label3D, camera: Camera3D, start: float = FADE_START, end: float = FADE_END) -> void:
    if camera == null or not label.is_inside_tree(): return
    var a := alpha_for(camera.global_position.distance_to(label.global_position), start, end)
    var colour := label.modulate
    colour.a = a
    label.modulate = colour
    colour = label.outline_modulate
    colour.a = a
    label.outline_modulate = colour
