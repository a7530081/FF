extends SceneTree

const Motion = preload("res://NativeActionMotion.gd")
const Spells = preload("res://SpellEffects.gd")

var project := ProjectSettings.globalize_path("res://../..").simplify_path()
var output := project.path_join("evidence/client/class-playback")
var world := Node3D.new()
var camera := Camera3D.new()
var effects = Spells.new()

func _initialize() -> void:
    call_deferred("check")

func actor(path: String, point: Vector3) -> Node3D:
    var model: Node3D=(load(path) as PackedScene).instantiate()
    world.add_child(model)
    model.position=point
    return model

func capture(name: String) -> void:
    if DisplayServer.get_name()=="headless": return
    await RenderingServer.frame_post_draw
    root.get_texture().get_image().save_png(output.path_join(name+".png"))

func event(kind: String,action: int,instance: String) -> Dictionary:
    return {"kind":kind,"sourceActionId":action,"actorId":"actor","targetId":"target","instanceId":instance,
        "amount":100 if kind=="damage" else 0,"tick":0}

func view() -> void:
    root.add_child(world)
    world.add_child(camera)
    camera.environment=Environment.new()
    camera.environment.background_mode=Environment.BG_COLOR
    camera.environment.background_color=Color("25343f")
    camera.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    camera.environment.ambient_light_color=Color("e0e9f0")
    camera.environment.ambient_light_energy=0.68
    camera.fov=32
    camera.position=Vector3(1.43,1.63,3.68)
    camera.look_at(Vector3(0,.92,0))
    var sun:=DirectionalLight3D.new()
    sun.rotation_degrees=Vector3(-38,-21,0)
    sun.light_energy=1.2
    world.add_child(sun)
    world.add_child(effects)
    effects.configure(project)

func layers(phase: String) -> int:
    var count:=0
    for effect in effects.effects:
        if effect.phase==phase: count+=effect.layers.size()
    return count

func check() -> void:
    view()
    var source:Dictionary=JSON.parse_string(FileAccess.get_file_as_string(output.path_join("source.json")))
    var gla=actor(project.path_join(source.GLA.scene),Vector3(-.58,0,0))
    gla.rotation.y=deg_to_rad(-87)
    var appearance={"modelRaceCode":"c0101","faceId":1,"hairId":4,"hairColor":"52372c"}
    preload("res://NativeAppearance.gd").apply(gla,appearance)
    preload("res://PlayerColors.gd").apply(gla,appearance)
    var field:Dictionary=JSON.parse_string(FileAccess.get_file_as_string(project.path_join("state/conversion-cache/field-hunts/enemies.json")))
    var hunts:Array=JSON.parse_string(FileAccess.get_file_as_string(project.path_join("config/travel/field-hunts.json")))
    var target_source:Dictionary=hunts[0].stages[0].enemies[0]
    var target_key="%s@v%04d"%[target_source.nativeModelPath,int(target_source.nativeMaterialVariant)]
    var ladybug=actor(field[target_key].animatedScene,Vector3(.58,0,0))
    ladybug.scale=Vector3.ONE*float(target_source.modelScale)
    ladybug.rotation.y=deg_to_rad(-70)
    ladybug.set_meta("target_height",.68)
    var motion=Motion.new()
    gla.add_child(motion)
    var players={"actor":gla}
    var enemies={"target":ladybug}
    await process_frame
    await capture("fast-blade-before")
    effects.present_event(event("cast-completed",9,"sword"),{},players,0,enemies)
    var miss=event("damage",9,"sword-miss")
    miss.amount=0
    effects.present_event(miss,{},players,0,enemies)
    var miss_layers=layers("impact")
    effects.present_event(event("damage",9,"sword"),{},players,0,enemies)
    var slash:Dictionary={"casterLayers":layers("release"),"targetLayers":layers("impact"),"zeroDamageTargetLayers":miss_layers}
    var clips=[]
    for sample in [[6,"cbbm_ws_h01"],[28,"cbbm_ws_h02"]]:
        motion.start(9,sample[0])
        var name=str(motion.player.current_animation)
        clips.append(name)
        if name!=sample[1]: quit(4); return
    await create_timer(.32).timeout
    await capture("fast-blade-contact")
    await create_timer(.26).timeout
    var played=[]
    for voice in effects.weapon_voices.values():
        for sound in voice._history: played.append(str(sound.native_path))
    slash["clips"]=clips
    slash["playedSounds"]=played
    gla.visible=false
    ladybug.visible=false
    effects.clear()
    var book=actor(project.path_join(source.ACN.scene),Vector3(-.56,0,0))
    book.rotation.y=deg_to_rad(-134)
    preload("res://NativeAppearance.gd").apply(book,appearance)
    preload("res://PlayerColors.gd").apply(book,appearance)
    players={"actor":book}
    var book_player:AnimationPlayer=book.get_node(book.get_meta("animation_player_path"))
    book_player.play("cast_start")
    var cast_clips=[str(book_player.current_animation)]
    var casting=[{"id":"actor","cast":{"sourceActionId":25798,"instanceId":"summon","startedAt":0}}]
    effects.sync_casts(casting,players,{},0)
    book_player.play("cast_loop")
    cast_clips.append(str(book_player.current_animation))
    var charge_layers=layers("charge")
    effects.present_event(event("cast-cancelled",25798,"summon"),{},players,20,{})
    var cancelled=not effects.charges.has("summon")
    effects.sync_casts(casting,players,{},0)
    await create_timer(.25).timeout
    await capture("summon-charge")
    var release=event("cast-completed",25798,"summon")
    release.targetId="actor"
    effects.present_event(release,{},players,0,{})
    var release_layers=layers("release")
    motion=Motion.new()
    book.add_child(motion)
    motion.start(25798,8)
    var book_clip=str(motion.player.current_animation)
    # Preview fixture instantiates the sourced companion. The authority has no ACN pet lifecycle yet.
    var pet=actor(project.path_join(source.summonAppearance.scene),Vector3(.65,0,0))
    pet.rotation.y=deg_to_rad(-24)
    var pet_player:AnimationPlayer=pet.get_node(pet.get_meta("animation_player_path"))
    var rig:Skeleton3D=pet.get_node(pet.get_meta("skeleton_path"))
    var pet_clips=[]
    for clip in ["cbbm_id0","cbnm_01f_lp0"]:
        pet_player.play(clip)
        pet_player.advance(.15)
        pet_clips.append(str(pet_player.current_animation))
    pet_player.play("cbbm_id0")
    await create_timer(.50).timeout
    await capture("carbuncle-with-arcanist")
    var pet_build:Dictionary=JSON.parse_string(FileAccess.get_file_as_string(project.path_join("state/conversion-cache/vfx/class-adapters/pet/scene.json")))
    var report={"device":RenderingServer.get_video_adapter_name(),"mode":"Source presentation fixture with simulated cast and damage messages",
        "gladiator":slash,"arcanist":{"chargeLayers":charge_layers,"cancelRemovedCharge":cancelled,"releaseLayers":release_layers,
            "castClips":cast_clips,"releaseClip":book_clip,"companionModelChara":source.summonAppearance.modelChara,"companionRigBones":rig.get_bone_count(),
            "petClips":pet_clips,"movingPetBones":pet_build.clips.cbnm_01f_lp0.changed_bones_at_45pct},
        "scope":"Verifies common presentation event, renderer, PAP, decoded sound, and source pet body. In-world ACN ownership, AI, dismissal and combat are not exercised."}
    var passed:bool=miss_layers==0 and slash.casterLayers>0 and slash.targetLayers>0 and played.has("sound/vfx/weponskill/SE_VFX_Wep_FastBlade_c.scd") and played.has("sound/vfx/weponskill/SE_VFX_Wep_FastBlade_t.scd") and charge_layers>0 and cancelled and release_layers>0 and book_clip=="cbbm_mgc_callpet_3" and rig.get_bone_count()==33 and pet_build.clips.cbnm_01f_lp0.changed_bones_at_45pct>0
    report["passed"]=passed
    FileAccess.open(output.path_join("playback.json"),FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    print(JSON.stringify(report))
    quit(0 if passed else 3)
