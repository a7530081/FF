extends RefCounted

const TEXT = Color("f0f3fa")
const MUTED = Color("afbbd0")
const GOLD = Color("eac78b")
const BORDER = Color("34445f")
static var window_parts: Dictionary={}

static func _window_part(key: String) -> Texture2D:
    if not window_parts.has(key):
        var path=ProjectSettings.globalize_path("res://../../state/conversion-cache/ui/windows/"+key+".png")
        if FileAccess.file_exists(path):
            window_parts[key]=ImageTexture.create_from_image(Image.load_from_file(path))
    return window_parts.get(key)

static func window_frame() -> StyleBoxTexture:
    var box=StyleBoxTexture.new()
    box.texture=_window_part("frame")
    for side in [SIDE_LEFT,SIDE_TOP,SIDE_RIGHT,SIDE_BOTTOM]:
        box.set_texture_margin(side,64 if side==SIDE_TOP else 32 if side==SIDE_BOTTOM else 16)
        box.set_content_margin(side,16)
    box.axis_stretch_horizontal=StyleBoxTexture.AXIS_STRETCH_MODE_TILE_FIT
    box.axis_stretch_vertical=StyleBoxTexture.AXIS_STRETCH_MODE_TILE_FIT
    return box

static func title_rule() -> NinePatchRect:
    var line=NinePatchRect.new()
    line.texture=_window_part("title")
    line.custom_minimum_size.y=4
    line.patch_margin_left=12
    line.patch_margin_right=12
    line.mouse_filter=Control.MOUSE_FILTER_IGNORE
    return line

static func collection_theme() -> Theme:
    var theme=Theme.new()
    var selector=StyleBoxTexture.new()
    selector.texture=_window_part("dropdown")
    selector.texture_margin_left=16
    selector.texture_margin_right=16
    selector.content_margin_left=8
    selector.content_margin_right=16
    selector.content_margin_top=4
    selector.content_margin_bottom=4
    for state in ["normal","hover","pressed","hover_pressed","disabled"]:
        var variant=selector.duplicate()
        variant.modulate_color=Color(.65,.65,.65) if state=="disabled" else Color(1.19,1.19,1.19) if state=="hover" else Color.WHITE
        theme.set_stylebox(state,"OptionButton",variant)
    theme.set_icon("arrow","OptionButton",_window_part("arrow"))
    var thumb=StyleBoxTexture.new()
    thumb.texture=_window_part("scroll")
    thumb.texture_margin_top=4
    thumb.texture_margin_bottom=4
    for state in ["grabber","grabber_highlight","grabber_pressed"]:
        theme.set_stylebox(state,"VScrollBar",thumb)
    return theme

static func journal_section(text: String) -> Label:
    var label_node=label(text,15,Color("221e18"))
    var background=StyleBoxTexture.new()
    background.texture=_window_part("section")
    background.texture_margin_left=22
    background.texture_margin_right=8
    background.content_margin_left=22
    background.content_margin_top=1
    label_node.add_theme_stylebox_override("normal",background)
    label_node.custom_minimum_size.y=24
    return label_node

static func panel(color: Color, border: Color, radius: int, padding: int = 0) -> StyleBoxFlat:
    var style = StyleBoxFlat.new()
    style.bg_color = color
    style.border_color = border
    style.set_border_width_all(1)
    style.set_corner_radius_all(radius)
    for edge in [SIDE_LEFT,SIDE_RIGHT,SIDE_TOP,SIDE_BOTTOM]:
        style.set_content_margin(edge,padding)
    return style

static func label(value: String, size: int, color: Color = TEXT) -> Label:
    var item = Label.new()
    item.text = value
    item.add_theme_font_size_override("font_size",size)
    item.add_theme_color_override("font_color",color)
    return item

static func button(value: String, accent: Color, primary: bool = false) -> Button:
    var item = Button.new()
    item.text = value
    item.custom_minimum_size.y = 33
    item.add_theme_font_size_override("font_size",15)
    for state in ["normal","hover","pressed","disabled"]:
        var box=StyleBoxTexture.new()
        box.texture=_window_part("button")
        box.texture_margin_left=16
        box.texture_margin_right=16
        for side in [SIDE_LEFT,SIDE_TOP,SIDE_RIGHT,SIDE_BOTTOM]: box.set_content_margin(side,7)
        box.modulate_color={"normal":Color.WHITE,"hover":Color(1.2,1.17,1.10),"pressed":Color(.79,.77,.73),"disabled":Color(.67,.67,.67)}[state]
        item.add_theme_stylebox_override(state,box)
    if primary: item.add_theme_color_override("font_color",accent)
    var focus = panel(Color.TRANSPARENT,accent,5)
    focus.set_border_width_all(2)
    item.add_theme_stylebox_override("focus",focus)
    return item

static func icon(texture: Texture2D, size: int, accent: Color, fallback: String = "") -> PanelContainer:
    var frame = PanelContainer.new()
    frame.custom_minimum_size = Vector2(size,size)
    frame.add_theme_stylebox_override("panel",panel(Color("0c1524"),accent.darkened(0.30),6,2))
    if texture == null:
        if not fallback.is_empty():
            var initial = label(fallback,17,accent)
            initial.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
            initial.mouse_filter = Control.MOUSE_FILTER_IGNORE
            frame.add_child(initial)
        return frame
    var image = TextureRect.new()
    image.texture = texture
    image.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
    image.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
    image.mouse_filter = Control.MOUSE_FILTER_IGNORE
    frame.add_child(image)
    return frame

static func chip(value: String, accent: Color) -> PanelContainer:
    var capsule = PanelContainer.new()
    capsule.add_theme_stylebox_override("panel",panel(accent.darkened(0.84),accent.darkened(0.55),5,4))
    capsule.add_child(label(value,13,accent))
    capsule.size_flags_vertical = Control.SIZE_SHRINK_CENTER
    return capsule
