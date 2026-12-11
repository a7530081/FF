extends Node3D

var ring := Sprite3D.new()
var pointer := Sprite3D.new()
var enemies: Dictionary = {}
var selected := ""

func configure(project_root: String) -> void:
    var dir=project_root.path_join("state/conversion-cache/ui/targetcursor")
    var cursor_path=dir.path_join("TargetCursor.png")
    var sheet=dir.path_join("targetcursor-layout.json")
    if FileAccess.file_exists(cursor_path) and FileAccess.file_exists(sheet):
        var whole=ImageTexture.create_from_image(Image.load_from_file(cursor_path))
        var parts=JSON.parse_string(FileAccess.get_file_as_string(sheet)).parts[0].Parts
        for sprite in [ring,pointer]:
            var rect=parts[0 if sprite==ring else 2]
            var atlas=AtlasTexture.new()
            atlas.atlas=whole
            atlas.region=Rect2(rect.U,rect.V,rect.W,rect.H)
            atlas.filter_clip=true
            sprite.texture=atlas
            sprite.modulate=Color("ffe191")
            sprite.shaded=false
            sprite.hide()
            add_child(sprite)
        ring.rotation.x=-PI/2
        pointer.billboard=BaseMaterial3D.BILLBOARD_ENABLED
        pointer.pixel_size=.008
        pointer.no_depth_test=true

func sync(rows: Array, entities: Dictionary, current: String) -> void:
    enemies=entities
    selected=""
    for row in rows:
        if str(row.id)==current and row.health>0 and enemies.has(current):
            selected=current
            break

func clear() -> void:
    selected=""
    enemies={}
    ring.hide()
    pointer.hide()

func _process(_delta: float) -> void:
    if not is_visible_in_tree(): return
    var target=enemies.get(selected)
    var marked=is_instance_valid(target) and target.visible
    ring.visible=marked
    pointer.visible=marked
    if marked:
        var radius=float(target.get_meta("target_radius",.85))
        var feet=to_local(target.global_position)
        ring.pixel_size=radius*2.5/102
        ring.position=feet+Vector3.UP*.09
        pointer.position=feet+Vector3.UP*(float(target.get_meta("target_height",1.4))+.50)
