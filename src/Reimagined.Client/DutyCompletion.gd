extends Control

signal leave_confirmed(run_id:String,character_id:String)
const Style=preload("BattleUiStyle.gd")
var banner=TextureRect.new()
var shield=ColorRect.new()
var confirm:Button
var cancel:Button
var run_id:=""
var character_id:=""
var anim:Tween
var banner_count:=0
const PLAYBACK_FPS=30.0

func configure(project:String)->void:
    name="DutyCompletion"
    mouse_filter=Control.MOUSE_FILTER_IGNORE
    set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    z_index=20
    var path=project.path_join("state/conversion-cache/ui/duty-complete/banner-tc.png")
    if FileAccess.file_exists(path):
        var bitmap=Image.load_from_file(path)
        if bitmap!=null:banner.texture=ImageTexture.create_from_image(bitmap)
    banner.name="DutyCompleteBanner"
    banner.mouse_filter=Control.MOUSE_FILTER_IGNORE
    banner.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    banner.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_CENTERED
    add_child(banner)
    banner.anchor_left=.06;banner.anchor_right=.94
    banner.anchor_top=.19;banner.anchor_bottom=.54
    banner.resized.connect(func():banner.pivot_offset=banner.size*.5)
    var glow=Shader.new()
    glow.code="shader_type canvas_item; uniform float brightness=0.0; void fragment(){ COLOR.rgb+=vec3(brightness); }"
    var paint=ShaderMaterial.new();paint.shader=glow;banner.material=paint
    banner.hide()
    shield.name="LeaveConfirmation"
    shield.color=Color(0,0,0,.36)
    shield.mouse_filter=Control.MOUSE_FILTER_STOP
    add_child(shield)
    shield.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    var center=CenterContainer.new()
    shield.add_child(center)
    center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    var shell=PanelContainer.new()
    shell.add_theme_stylebox_override("panel",Style.window_frame())
    shell.custom_minimum_size=Vector2(350,108);center.add_child(shell)
    var body=VBoxContainer.new();body.add_theme_constant_override("separation",14);shell.add_child(body)
    var prompt=Style.label("確定要退出任務嗎？",19,Style.TEXT)
    prompt.name="LeavePrompt";prompt.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER;body.add_child(prompt)
    var actions=HBoxContainer.new();actions.alignment=BoxContainer.ALIGNMENT_CENTER
    actions.add_theme_constant_override("separation",16);body.add_child(actions)
    confirm=Style.button("是",Style.GOLD);confirm.name="ConfirmLeave"
    cancel=Style.button("否",Style.TEXT);cancel.name="CancelLeave"
    for item in [confirm,cancel]:
        item.custom_minimum_size.x=120
        actions.add_child(item)
    confirm.pressed.connect(_confirm)
    cancel.pressed.connect(_cancel)
    shield.hide()

func observe(previous,next,ordinary:bool)->void:
    if not next is Dictionary or (run_id!="" and str(next.id)!=run_id):
        reset()
        return
    if not ordinary:
        banner.hide()
        return
    if previous is Dictionary and previous.id==next.id and previous.phase=="active" and next.phase=="completed" and banner.texture:
        banner_count+=1
        banner.show();banner.modulate.a=0.0
        banner.pivot_offset=banner.size*.5
        banner.scale=Vector2.ONE*1.2
        banner.material.set_shader_parameter("brightness",0.0)
        if anim:anim.kill()
        anim=create_tween()
        # Image.uld keyframes 15/19/22/111/119. Playback rate is a client choice.
        anim.tween_interval(15.0/PLAYBACK_FPS)
        anim.tween_property(banner,"modulate:a",1.0,4.0/PLAYBACK_FPS)
        anim.parallel().tween_property(banner,"scale",Vector2.ONE,4.0/PLAYBACK_FPS)
        anim.parallel().tween_method(_brightness,0.0,60.0/255,4.0/PLAYBACK_FPS)
        anim.tween_method(_brightness,60.0/255,0.0,3.0/PLAYBACK_FPS)
        anim.tween_interval(89.0/PLAYBACK_FPS)
        anim.tween_property(banner,"modulate:a",0.0,8.0/PLAYBACK_FPS)
        anim.tween_callback(banner.hide)

func _brightness(value:float)->void:
    banner.material.set_shader_parameter("brightness",value)

func ask(id:String,owner:String)->void:
    run_id=id;character_id=owner
    shield.show();cancel.grab_focus()

func _confirm()->void:
    if not shield.visible:return
    shield.hide()
    leave_confirmed.emit(run_id,character_id)

func _cancel()->void:
    shield.hide()
    run_id="";character_id=""

func _input(event:InputEvent)->void:
    if shield.visible and event is InputEventKey and event.pressed and event.physical_keycode==KEY_ESCAPE:
        _cancel();get_viewport().set_input_as_handled()

func reset()->void:
    if anim:anim.kill();anim=null
    banner.hide()
    _cancel()
