extends "SkillRenderCheck.gd"

var abilities = {}

func _initialize() -> void:
    call_deferred("exercise")

func exercise() -> void:
    var project: String = OS.get_cmdline_user_args()[0]
    for file in ["conjurer-starter.json","job-promotions.json"]:
        var catalog = JSON.parse_string(FileAccess.get_file_as_string(project+"/data/jobs/"+file))
        for ability in catalog.abilities: abilities[ability.id] = ability
    var baseline = await build_stage(project)
    for id in ["cnj.stone","cnj.cure","cnj.aero","whm.cure2"]:
        var school = {"cnj.stone":"earth","cnj.cure":"heal","cnj.aero":"wind","whm.cure2":"cure_ii"}[id]
        if id != "cnj.aero":
            var cast = {"id":"caster","cast":{"instanceId":id,"abilityId":id,"startedAt":0,"completesAt":90}}
            fx.sync_casts([cast],people,abilities,48)
            fx._process(0.02)
            await capture(baseline,school,"charge",-1.8)
        var event = {"actorId":"caster","targetId":"ally","abilityId":id,"instanceId":id,"tick":90,
            "origin":{"x":-1.8,"z":0},"targetPosition":{"x":1.8,"z":0},"resolvesAt":90,"amount":100}
        event.kind = "cast-completed"
        fx.present_event(event,abilities,people,90)
        fx._process(0.12)
        await capture(baseline,school,"release",-1.8)
        fx.clear()
        event.kind = "healed" if id in ["cnj.cure","whm.cure2"] else "damage"
        fx.present_event(event,abilities,people,90)
        if event.kind=="healed": people.ally.position.x = 0.8
        fx._process(0.48 if id=="whm.cure2" else 0.31)
        await capture(baseline,school,"impact",people.ally.position.x)
        fx.clear()
        people.ally.position.x = 1.8
    camera.get_world_3d().environment.background_color=Color.WHITE
    await process_frame
    await RenderingServer.frame_post_draw
    var bright_baseline=root.get_texture().get_image()
    for id in ["cnj.cure","whm.cure2"]:
        var event={"kind":"healed","actorId":"caster","targetId":"caster","abilityId":id,"instanceId":id,"tick":90,
            "origin":{"x":-1.8,"z":0},"targetPosition":{"x":-1.8,"z":0},"resolvesAt":90,"amount":400}
        fx.present_event(event,abilities,people,94)
        people.caster.position.x=-0.6
        fx._process(.40 if id=="whm.cure2" else .15)
        var school="cure" if id=="cnj.cure" else "cure_ii"
        await capture(bright_baseline,school+"-bright","impact",people.caster.position.x)
        fx.clear()
        people.caster.position.x=-1.8
    var detail = fx.evidence()
    passed = passed and not detail.visiblePhases.has("wind.charge") and int(detail.conjurerSourceEffects)==9
    var report = {"passed":passed,"frames":captures,"runtime":detail,
        "scope":"Isolated rendered Godot client spell events. Source primary textures, selected native models and linear RGBA tracks. Arrangement, clock, binding approximation and shaders remain project presentation."}
    FileAccess.open(out_dir+"/conjurer-effects.json",FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    print("CONJURER_RENDER ",passed," frames ",captures.size())
    quit(0 if passed else 1)

