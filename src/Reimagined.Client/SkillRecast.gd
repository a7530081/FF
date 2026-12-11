extends TextureRect

var seconds := Label.new()
var frames: Array
var started_at := 0.0
var ready_at := 0.0

static func load_frames(project_root: String) -> Array:
    var folder=project_root.path_join("state/conversion-cache/ui/hotbar")
    var layout=folder.path_join("actionbar-layout.json")
    if not FileAccess.file_exists(layout): return []
    var data=JSON.parse_string(FileAccess.get_file_as_string(layout))
    var frames_out=[]
    for sheet in data.atlas:
        if str(sheet.nativePath).to_lower()!="ui/uld/icona_recast.tex": continue
        var img=Image.load_from_file(folder.path_join(str(sheet.path).replace("\\","/").get_file()))
        if img==null: return []
        var atlas=ImageTexture.create_from_image(img)
        for group in data.parts:
            for rect in group.Parts:
                if rect.TextureId!=sheet.Id: continue
                var part=AtlasTexture.new()
                part.atlas=atlas
                part.region=Rect2(rect.U,rect.V,rect.W,rect.H)
                part.filter_clip=true
                frames_out.append(part)
        break
    return frames_out

func _ready() -> void:
    expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    stretch_mode=TextureRect.STRETCH_SCALE
    mouse_filter=Control.MOUSE_FILTER_IGNORE
    add_child(seconds)
    seconds.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    seconds.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
    seconds.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
    seconds.mouse_filter=Control.MOUSE_FILTER_IGNORE
    seconds.add_theme_font_size_override("font_size",17)
    seconds.add_theme_constant_override("outline_size",5)
    seconds.add_theme_color_override("font_outline_color",Color("131b24"))
    hide()

func update_at(authority_tick: float) -> void:
    visible=ready_at>authority_tick and ready_at>started_at
    if not visible: return
    var remaining=(ready_at-authority_tick)/60.0
    var value="%.1f" % (ceilf(remaining*10.0)/10.0) if remaining<10.0 else str(ceili(remaining))
    if seconds.text!=value: seconds.text=value
    if frames.size()>1:
        var progress=clampf((authority_tick-started_at)/(ready_at-started_at),0,1)
        # The last native part is the ready flash. Show the uncovered skill when ready.
        var part=mini(floori(progress*(frames.size()-1)),frames.size()-2)
        if texture!=frames[part]: texture=frames[part]
