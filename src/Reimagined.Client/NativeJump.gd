extends RefCounted

# The airborne PAP take has a finite start and end pose. Replaying it every
# snapshot would repeatedly tuck the actor's legs while waiting for touchdown.
const CLIPS = {"jump_start":"jump_start", "jump_loop":"jump_air", "jump_land":"jump_land"}
const MOUNT_CLIPS = {"jump_start":"cbnm_jump_1", "jump_loop":"cbnm_jump_2", "jump_land":"cbnm_jump_3"}
const PHASE_META = &"native_jump_phase"

static func is_active(actor: Node3D) -> bool:
    return actor.has_meta(PHASE_META)

static func set_phase(actor: Node3D, phase: String, _moving: bool=false, phase_seconds: float=0.0) -> bool:
    if phase.is_empty():
        if is_active(actor): actor.remove_meta(PHASE_META)
        return false
    if not CLIPS.has(phase) or not actor.has_meta("animation_player_path"):
        return false
    if str(actor.get_meta(PHASE_META, "")) == phase:
        return true
    var player: AnimationPlayer = actor.get_node(actor.get_meta("animation_player_path"))
    var clip: String = MOUNT_CLIPS[phase] if actor.has_meta("mount_id") else CLIPS[phase]
    if not player.has_animation(clip):
        return false
    actor.set_meta(PHASE_META, phase)
    var blend=0.025 if phase=="jump_start" else 0.05
    player.play(clip, 0.0 if phase_seconds>=blend else blend)
    player.advance(0.0)
    if phase_seconds>0:
        player.seek(minf(phase_seconds, player.get_animation(clip).length),true)
    return true
