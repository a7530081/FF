extends SkeletonModifier3D

# Plays a monster's own additive damage clip (cbba_add_dmg_f in its resident PAP) over whatever clip the
# AnimationPlayer is playing.
# Decode, established 2026-12-05 against the Havok binding (docs/skill-vfx-reference.md "Hit reaction decode"): the PAP
# binding of cbba_add_dmg_f has blendHint 1 (additive; every other clip of the file has none) and its 40 frames end on the
# identity rotation, i.e. the tracks are rotation DELTAS. The converted clip stores rest*delta (its last frame equals the
# skeleton rest pose), so rest^-1*q recovers the raw Havok delta exactly (same per-frame angles as the raw tracks of the pack
# GLB: m0007 j_sebo_a 71 77 27 99 121 92 ... 0). The delta is composed onto the current pose in the bone's own space.
# The delta values themselves are large (peak 85 to 121 degrees on single bones, median 20 to 40), so the export was not
# wrong; the original engine's blend weight for the layer is not in any local file. WEIGHT and CAP_DEGREES are project
# choices that keep the flinch brief and small; the clip shape and timing are the source's. Translation tracks are not
# applied (they hold bone offsets, not deltas). A model whose converted scene has no such clip gets no reaction.
# Stacking: one layer per skeleton. A new hit restarts the clip and blends from the offsets currently shown, so overlapping
# hits or casters never add up; every applied bone offset is also capped at CAP_DEGREES.
const CLIP = "cbba_add_dmg_f"
const EASE_IN = 2.0/30.0
const WEIGHT = 0.15
const CAP_DEGREES = 12.0           # per bone, own space
const CHAIN_CAP_DEGREES = 25.0    # sum along a bone chain, so no limb or tail swings further than this from where it was
const HIT_REACTION_ENABLED = true
static var enabled := HIT_REACTION_ENABLED
var peak_degrees := 0.0     # widest bone offset applied during the current play (evidence)
var restarts := 0
var playing := false
var carry := {}             # bone -> offset shown when the last restart happened
var shown := {}             # bone -> offset applied on the latest update

var clip: Animation
var time := 0.0
var tracks: Array = []      # [track index, bone index, track type]
var plays := 0

# Returns "played", or the reason nothing was played.
static func react(visual: Node) -> String:
    if not enabled: return "disabled"
    if not is_instance_valid(visual) or not visual.has_meta("animation_player_path"): return "no-animated-model"
    var player := visual.get_node_or_null(visual.get_meta("animation_player_path")) as AnimationPlayer
    var found: Array = [visual.get_node_or_null(visual.get_meta("skeleton_path"))] if visual.has_meta("skeleton_path") else visual.find_children("*","Skeleton3D",true,false)
    var rig := (found[0] if not found.is_empty() else null) as Skeleton3D
    if player == null or rig == null: return "no-animated-model"
    if not player.has_animation(CLIP): return "clip-not-converted"
    var layer = rig.get_node_or_null("HitReaction")
    if layer == null:
        layer = new()
        layer.name = "HitReaction"
        layer.clip = player.get_animation(CLIP)
        rig.add_child(layer)
        var base := player.get_node(player.root_node)
        for index in layer.clip.get_track_count():
            var kind: int = layer.clip.track_get_type(index)
            if kind != Animation.TYPE_ROTATION_3D: continue
            var path: NodePath = layer.clip.track_get_path(index)
            if path.get_subname_count() == 0 or base.get_node_or_null(NodePath(path.get_concatenated_names())) != rig: continue
            var bone := rig.find_bone(path.get_subname(0))
            if bone >= 0: layer.tracks.append([index,bone,kind])
    if layer.tracks.is_empty(): return "clip-has-no-bone-tracks"
    if layer.playing:
        layer.carry = layer.shown.duplicate()
        layer.restarts += 1
    else:
        layer.carry = {}
    layer.time = 0.0
    if not layer.playing: layer.peak_degrees = 0.0
    layer.plays += 1
    layer.playing = true
    layer.active = true
    layer.set_process(true)
    return "played"

func _process(delta: float) -> void:
    time += delta
    if clip == null or time >= clip.length:
        active = false
        playing = false
        set_process(false)

func _process_modification() -> void:
    var rig := get_skeleton()
    if rig == null or clip == null or time >= clip.length: return
    var ramp := clampf(time/EASE_IN,0.0,1.0)
    var by_bone := {}
    for row in tracks: by_bone[row[1]] = row[0]
    var chain := PackedFloat32Array()
    chain.resize(rig.get_bone_count())
    for bone in rig.get_bone_count():
        var parent := rig.get_bone_parent(bone)
        var before := chain[parent] if parent >= 0 else 0.0
        chain[bone] = before
        if not by_bone.has(bone): continue
        var target: Quaternion = rig.get_bone_rest(bone).basis.get_rotation_quaternion().inverse()*clip.rotation_track_interpolate(by_bone[bone],time)
        if target.w < 0.0: target = -target       # same rotation, shorter arc
        target = Quaternion.IDENTITY.slerp(target,WEIGHT)
        var offset: Quaternion = (carry.get(bone,Quaternion.IDENTITY) as Quaternion).slerp(target,ramp)
        var degrees := rad_to_deg(Quaternion.IDENTITY.angle_to(offset))
        var allowed := minf(CAP_DEGREES,maxf(CHAIN_CAP_DEGREES-before,0.0))
        if degrees > allowed:
            offset = Quaternion.IDENTITY.slerp(offset,allowed/degrees) if degrees > 0.0001 else Quaternion.IDENTITY
            degrees = allowed
        chain[bone] = before+degrees
        shown[bone] = offset
        peak_degrees = maxf(peak_degrees,degrees)
        rig.set_bone_pose_rotation(bone,rig.get_bone_pose_rotation(bone)*offset)
