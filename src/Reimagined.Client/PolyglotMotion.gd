extends RefCounted

static func clip(actor: Node3D,project: String,phase: String) -> String:
    if not actor.has_meta("animation_player_path"):return ""
    var player: AnimationPlayer=actor.get_node(actor.get_meta("animation_player_path"))
    if not player.has_animation_library("polyglot"):
        var code=str(actor.get_meta("native_asset_manifest",{}).get("race_model","c0101"))
        var path=project.path_join("state/conversion-cache/vfx/polyglot/motions/%s/cast.res"%code)
        if not FileAccess.file_exists(path):return ""
        var library=load(path) as AnimationLibrary
        if library==null:return ""
        library.get_animation("cbbm_mgc_blk_2lp").loop_mode=Animation.LOOP_LINEAR
        player.add_animation_library("polyglot",library)
    return "polyglot/cbbm_mgc_blk_"+phase
