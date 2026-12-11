extends Node

# PAP playback and TMB C010 ranges in this adapter use a 30 fps presentation clock.
const FRAMES_PER_SECOND = 30.0
var sequences: Dictionary
var player: AnimationPlayer
var cues: Array = []
var started_ms = 0.0
var last_frame = 0
var arrow: Node3D
var arrow_windows: Dictionary
var active_windows: Array=[]
var project_root: String
var added_cues: Dictionary = {}

func _ready() -> void:
    var actor = get_parent()
    sequences = actor.get_meta("native_asset_manifest").action_sequences
    arrow_windows = actor.get_meta("native_asset_manifest").get("nocked_arrow_windows",{})
    if not arrow_windows.is_empty():arrow=actor.find_child("NockedArrow",true,false) as Node3D
    player = actor.get_node(actor.get_meta("animation_player_path"))
    set_process(false)

func start(action_id: int, elapsed_ticks: int) -> void:
    var sequence = _additional_sequence(action_id) if action_id in [41,110,114,3561] else sequences.get(str(action_id))
    if not sequence is Array or sequence.is_empty(): return
    var last: Dictionary = sequence.back()
    var end = int(last.frame + last.duration)
    var elapsed = maxf(0.0,elapsed_ticks / 60.0)
    if elapsed * FRAMES_PER_SECOND >= end: return
    cues = sequence
    active_windows=arrow_windows.get(str(action_id),[])
    if not active_windows.is_empty(): arrow=preload("ArcherArrow.gd").nocked_on(get_parent())
    last_frame = end
    started_ms = Time.get_ticks_msec() - 1000.0 * elapsed
    get_parent().set_meta("clip_until",ceili(started_ms + 1000.0 * end / FRAMES_PER_SECOND))
    set_process(true)
    _process(0.0)

func _additional_sequence(action_id: int) -> Array:
    var id=str(action_id)
    if added_cues.has(id) or project_root.is_empty(): return added_cues.get(id,[])
    var key="overpower" if action_id==41 else "ballad"
    var body=str(get_parent().get_meta("native_asset_manifest",{}).get("race_model","c0101"))
    var folder=project_root.path_join("state/conversion-cache/vfx/%s/motions"%key)
    var path=folder.path_join(body).path_join("swing.res" if action_id==41 else "bow.res")
    if not FileAccess.file_exists(path): return []
    if not player.has_animation_library(key):
        var library=load(path) as AnimationLibrary
        if library==null: return []
        player.add_animation_library(key,library)
    if action_id==41:
        added_cues[id]=JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("sequence.json")))
    else:
        var config=JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("actions.json")))
        if not config is Dictionary: return []
        added_cues.merge(config.sequences)
        arrow_windows=arrow_windows.duplicate()
        arrow_windows.merge(config.nockedArrowWindows,true)
    return added_cues.get(id,[])

func _process(_delta: float) -> void:
    var frame = (Time.get_ticks_msec() - started_ms) * FRAMES_PER_SECOND / 1000.0
    if is_instance_valid(arrow):
        arrow.visible=not active_windows.any(func(window):return frame>=window[0] and frame<window[0]+window[1])
    if frame >= last_frame:
        set_process(false)
        return
    if preload("NativeJump.gd").is_active(get_parent()): return
    # The later C010 takes priority when time-controlled clips overlap.
    for i in range(cues.size()-1,-1,-1):
        var cue: Dictionary = cues[i]
        if frame < cue.frame or frame >= cue.frame + cue.duration: continue
        var elapsed = frame - cue.frame
        var pose = float(cue.sourceFrames[0]) + elapsed
        if cue.timeControl:
            pose = lerpf(cue.sourceFrames[0],cue.sourceFrames[1],elapsed / cue.duration)
        if player.current_animation != cue.clip: player.play(cue.clip,0.0,0.0)
        player.seek(pose / FRAMES_PER_SECOND,true)
        return
