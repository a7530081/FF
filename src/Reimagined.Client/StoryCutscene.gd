extends Control

signal finished(skipped: bool)
const Style = preload("BattleUiStyle.gd")
var library_root := ""
var entries: Dictionary = {}
var playing := false
var current_id := 0
var elapsed := 0.0
var clip_index := -1
var active: Dictionary = {}
var player: AnimationPlayer
var speaker: Node3D
var camera: Camera3D
var caption: Label
var identity: Label
var top_title: Label
var skip: Button
var return_camera: Transform3D
var return_fov := 75.0
var stage: Node3D
var speaker_yaw := 0.0
var original_speed := 1.0
var target_point := Vector3.ZERO
var camera_axis := Vector3.BACK

func configure(project_root: String) -> void:
    library_root=project_root+"/state/conversion-cache/story/cutscenes/"
    for file in ["scenes.json","chapter-scenes.json"]:
        var path=library_root+file
        if FileAccess.file_exists(path): entries.merge(JSON.parse_string(FileAccess.get_file_as_string(path)),true)

func _ready() -> void:
    name="StoryCutscene"
    set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    mouse_filter=Control.MOUSE_FILTER_STOP
    var bar=PanelContainer.new()
    bar.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
    bar.offset_bottom=56
    bar.add_theme_stylebox_override("panel",Style.panel(Color("111a27"),Style.BORDER,0,14))
    add_child(bar)
    var row=HBoxContainer.new()
    bar.add_child(row)
    top_title=Style.label("",17,Style.GOLD)
    top_title.size_flags_horizontal=Control.SIZE_EXPAND_FILL
    row.add_child(top_title)
    skip=Style.button("略過　Esc",Style.MUTED)
    skip.name="SkipCutscene"
    skip.pressed.connect(stop.bind(true))
    row.add_child(skip)
    var subtitle=PanelContainer.new()
    subtitle.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
    subtitle.offset_top=-143
    subtitle.add_theme_stylebox_override("panel",Style.panel(Color(0.025,0.041,0.070,0.97),Style.BORDER,0,16))
    add_child(subtitle)
    var text=VBoxContainer.new()
    subtitle.add_child(text)
    identity=Style.label("",18,Style.GOLD)
    identity.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
    text.add_child(identity)
    caption=Style.label("",23)
    caption.name="SceneSubtitle"
    caption.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
    caption.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
    text.add_child(caption)
    hide()
    set_process(false)

func begin(cut_id: int,town,view: Camera3D,actor: Node3D=null) -> bool:
    if playing or not entries.has(str(cut_id)): return false
    var data: Dictionary=entries[str(cut_id)]
    var station = str(data.get("station",""))
    var library=load(library_root+str(data.library)) as AnimationLibrary
    if library==null or not is_instance_valid(view): return false
    for cue in data.cues:
        if not library.has_animation(str(cue.clip)): return false
    if data.has("actorScene"):
        var scene=load(library_root.path_join("../../"+str(data.actorScene)).simplify_path()) as PackedScene
        var location=Image.load_from_file(library_root+str(data.backdrop))
        if scene==null or location==null or location.is_empty(): return false
        stage=Node3D.new()
        view.get_parent().add_child(stage)
        stage.global_position=Vector3(0,3500,0)
        speaker=scene.instantiate()
        stage.add_child(speaker)
        var scenery=Sprite3D.new()
        scenery.texture=ImageTexture.create_from_image(location)
        scenery.pixel_size=maxf(17.5/location.get_width(),10.0/location.get_height())
        scenery.transparent=false
        scenery.modulate=Color(0.73,0.73,0.73)
        stage.add_child(scenery)
        scenery.position=Vector3(0,1.3,-2.8)
    elif actor!=null:
        speaker=actor
    elif is_instance_valid(town) and town.origin_town_id==str(data.get("city","")) and town.people.has(station):
        speaker=town.people[station]
    else: return false
    if not speaker.has_meta("animation_player_path"):
        if is_instance_valid(stage): stage.queue_free(); stage=null
        speaker=null
        return false
    player=speaker.get_node(speaker.get_meta("animation_player_path"))
    if player.has_animation_library("story"): player.remove_animation_library("story")
    player.add_animation_library("story",library)
    camera=view
    return_camera=camera.global_transform
    return_fov=camera.fov
    camera.fov=42.0
    speaker_yaw=speaker.rotation.y
    original_speed=player.speed_scale
    var skeleton=speaker.get_node(speaker.get_meta("skeleton_path")) as Skeleton3D
    var head=skeleton.find_bone("j_kao")
    target_point=skeleton.to_global(skeleton.get_bone_global_rest(head).origin) if head>=0 else speaker.global_position+Vector3.UP
    camera_axis=Vector3.BACK if is_instance_valid(stage) else Vector3(view.global_position.x-target_point.x,0,view.global_position.z-target_point.z).normalized()
    if camera_axis.length_squared()<0.2: camera_axis=Vector3.BACK
    speaker.global_rotation.y=atan2(camera_axis.x,camera_axis.z)
    current_id=cut_id
    active=data
    elapsed=0.0
    clip_index=-1
    playing=true
    var who=str(data.get("speaker",""))
    if who.is_empty() and is_instance_valid(town) and station!="": who=town.resident_name(station)
    identity.text=who
    top_title.text=str(data.get("title","冒險者行會"))+"　·　原任務動作與對白節錄"+("　／　原地區插畫" if is_instance_valid(stage) else "")
    set_process(true)
    show()
    _pose()
    return true

func _process(delta: float) -> void:
    if not playing: return
    elapsed+=delta
    if elapsed>=float(active.duration):
        stop(false)
        return
    _pose()

func _pose() -> void:
    var frame=elapsed*30.0
    var index=0
    for i in range(active.cues.size()):
        if float(active.cues[i].frame)<=frame: index=i
    var cue: Dictionary=active.cues[index]
    if index!=clip_index:
        clip_index=index
        player.play("story/"+str(cue.clip),0.0)
        player.speed_scale=0.0
    var phase=clampf((frame-float(cue.frame))/maxf(1.0,float(cue.duration)),0.0,1.0)
    player.seek(lerpf(float(cue.range[0]),float(cue.range[1]),phase)/30.0,true)
    var total=clampf(elapsed/float(active.duration),0.0,1.0)
    var side=Vector3.UP.cross(camera_axis)
    var framing=target_point-Vector3.UP*0.20
    camera.global_position=framing+camera_axis*lerpf(1.85,1.60,total)+side*lerpf(0.26,0.10,total)+Vector3.UP*0.03
    camera.look_at(framing)
    var lines=active.get("dialogue",[])
    caption.text=""
    if not lines.is_empty() and frame>=float(active.get("subtitleFrame",0)):
        caption.text=str(lines[mini(lines.size()-1,int(total*lines.size()))]).trim_prefix("(-"+identity.text+"-)")

func stop(skipped: bool) -> void:
    if not playing: return
    playing=false
    set_process(false)
    if is_instance_valid(player):
        player.stop()
        player.speed_scale=original_speed
        if player.has_animation_library("story"): player.remove_animation_library("story")
        if player.has_animation("idle"): player.play("idle",0.0)
    if is_instance_valid(camera):
        camera.global_transform=return_camera
        camera.fov=return_fov
    if is_instance_valid(speaker): speaker.rotation.y=speaker_yaw
    if is_instance_valid(stage): stage.queue_free(); stage=null
    speaker=null
    player=null
    hide()
    finished.emit(skipped)

func _input(event: InputEvent) -> void:
    if playing and event is InputEventKey and event.pressed and not event.echo and event.physical_keycode==KEY_ESCAPE:
        get_viewport().set_input_as_handled()
        stop(true)
