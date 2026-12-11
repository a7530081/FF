extends HBoxContainer

const Style=preload("BattleUiStyle.gd")
var duration=Control.new()
var countdown=Style.label("",18,Color.WHITE)
var pulse=Style.label("",14,Style.GOLD)
var song:Dictionary={}
var tick_received:=0
var received_ms:=0

func configure(project:String) -> void:
    name="BardSongGauge"
    var folder=project.path_join("state/conversion-cache/ui/brd")
    var instrument=Control.new()
    instrument.custom_minimum_size=Vector2(190,73)
    add_child(instrument)
    var drawing=Control.new()
    drawing.scale=Vector2(.72,.72)
    instrument.add_child(drawing)
    _part(drawing,folder,"staff",Vector2(65,37))
    duration.position=Vector2(65,37)
    duration.size=Vector2(160,50)
    duration.clip_contents=true
    drawing.add_child(duration)
    _part(duration,folder,"duration",Vector2.ZERO)
    _part(drawing,folder,"lyre",Vector2.ZERO)
    _part(drawing,folder,"ornament",Vector2(193,-3))
    var labels=VBoxContainer.new()
    labels.size_flags_vertical=Control.SIZE_SHRINK_CENTER
    add_child(labels)
    countdown.name="SongCountdown"
    pulse.name="Repertoire"
    labels.add_child(countdown)
    labels.add_child(pulse)
    hide()

func _part(parent:Control,folder:String,id:String,at:Vector2) -> void:
    var path=folder.path_join(id+".png")
    if not FileAccess.file_exists(path): return
    var bitmap=Image.load_from_file(path)
    if bitmap==null: return
    var rect=TextureRect.new()
    rect.texture=ImageTexture.create_from_image(bitmap)
    rect.position=at
    rect.mouse_filter=Control.MOUSE_FILTER_IGNORE
    parent.add_child(rect)

func sync(actor:Dictionary,tick:int) -> void:
    var data=actor.get("bardSong")
    song=data if data is Dictionary else {}
    visible=actor.get("jobId")=="BRD" and not song.is_empty() and int(song.get("expiresAt",0))>tick
    if not visible:return
    tick_received=tick
    received_ms=Time.get_ticks_msec()
    _process(0)

func _process(_delta:float) -> void:
    if not visible or song.is_empty():return
    var now=tick_received+(Time.get_ticks_msec()-received_ms)*.06
    var left=maxf(0,int(song.expiresAt)-now)
    if left<=0: hide();return
    duration.size.x=160.0*clampf(left/maxf(1,int(song.expiresAt)-int(song.startedAt)),0,1)
    countdown.text="賢者的敘事謠　%d 秒"%ceili(left/60.0)
    pulse.visible=song.get("lastRepertoireAt")!=null and now-float(song.lastRepertoireAt)<90
    pulse.text="詩心"
