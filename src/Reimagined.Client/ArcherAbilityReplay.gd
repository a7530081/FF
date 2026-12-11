extends RefCounted

# Replay the CombatWorld check's resolved Lv6 actions at the normal client presentation entry.
# The separately exercised level-one live encounter is left on the server.
func verify(client: Node,directory: String) -> Dictionary:
    var source=client.project_root.path_join("evidence/combat/archer-actions.json")
    if not FileAccess.file_exists(source): return {"passed":false,"reason":"Missing recorded authority actions"}
    var recorded=JSON.parse_string(FileAccess.get_file_as_string(source))
    var foes=[]
    var until=Time.get_ticks_msec()+12000
    while foes.is_empty() and Time.get_ticks_msec()<until:
        await client._poll()
        var run=client.state.character.get("run")
        if not run is Dictionary:break
        var offers=run.get("offers")
        if offers is Dictionary and not offers.options.is_empty():
            var choice=offers.options[0]
            var args={"offerId":offers.id,"abilityId":choice.abilityId}
            if choice.get("replacementRequired",false):args.replacementAbilityId=choice.replaceableAbilityIds[0]
            await client._command("select",args)
        var stop=run.get("intermission")
        if stop is Dictionary and stop.status=="pending":await client._command("intermission",{"choiceId":stop.id,"option":"safe"})
        foes=client.state.get("combat",{}).get("enemies",[]).filter(func(e):return e.health>0 and client.encounter_view.entities.has(e.id))
        if foes.is_empty(): await client.get_tree().create_timer(.10).timeout
    if foes.is_empty(): return {"passed":false,"reason":"Missing enemy model"}
    var target_id=foes[0].id
    var caster: Node3D=client.actors[client.character_id]
    var enemy: Node3D=client.encounter_view.entities[target_id]
    var original_camera: Transform3D=client.camera.global_transform
    client.set_process(false)
    client.spell_effects.clear()
    var samples={}
    var success=true
    for original in recorded.events:
        var id=int(original.sourceActionId)
        if id==97: continue
        var event: Dictionary=original.duplicate(true)
        event.actorId=client.character_id
        event.targetId=target_id if id!=101 else client.character_id
        event.origin={"x":caster.position.x,"z":caster.position.z}
        event.targetPosition={"x":enemy.position.x,"z":enemy.position.z} if id!=101 else event.origin
        var subject=caster if id==101 else enemy
        var focus=subject.global_position+Vector3.UP*(1.1 if id==101 else float(enemy.get_meta("target_height",1.5))*.52)
        var side=Vector3(3.2,0,3.9) if id==101 else (caster.global_position-enemy.global_position).rotated(Vector3.UP,.32)
        side.y=0
        client.camera.global_position=focus+side.normalized()*4.9+Vector3.UP*1.55
        client.camera.look_at(focus)
        var tick=int(event.tick)
        var before=client.spell_effects.evidence().visiblePhases
        var element=client.spell_effects.Archer.ACTIONS[id]
        client._present_skill_event(event,tick)
        client.spell_effects.present_event(event,client.abilities,client.actors,tick,client.encounter_view.entities)
        var player: AnimationPlayer=caster.get_node(caster.get_meta("animation_player_path"))
        var observed={}
        var phases={}
        var source_clips=caster.get_meta("native_asset_manifest").action_sequences[str(id)].map(func(c):return c.clip)
        var limit=Time.get_ticks_msec()+3500
        var wanted=["release"] if id==101 else ["release","impact","flight"]
        while Time.get_ticks_msec()<limit:
            await client.get_tree().process_frame
            if player.current_animation in source_clips: observed[str(player.current_animation)]=true
            var now=client.spell_effects.phase_counts
            for phase in wanted:
                var key=element+"."+phase
                if phases.has(phase) or now.get(key,0)<=before.get(key,0): continue
                phases[phase]=true
                if phase==("release" if id==101 else "impact") and DisplayServer.get_name()!="headless":
                    await RenderingServer.frame_post_draw
                    client.get_viewport().get_texture().get_image().save_png(directory.path_join("%d-%s.png"%[id,element]))
            if phases.size()==wanted.size() and observed.size()==source_clips.size(): break
        await client.get_tree().create_timer(.55).timeout
        var voices=[]
        for voice in client.spell_effects.weapon_voices.values():
            var diagnostics=voice.diagnostics()
            voices.append({"receiver":diagnostics.enemy_id,"accepted":diagnostics.accepted_releases,"played":diagnostics.played_sounds})
        var expected_voice_count=1 if id==101 else 2
        var all_sounds=voices.size()==expected_voice_count and voices.all(func(v):return v.played>=1)
        samples[str(id)]={"authorityInstance":original.instanceId,"tick":tick,"clips":observed.keys(),"phases":phases.keys(),"nativeAudio":voices}
        success=success and phases.size()==wanted.size() and observed.size()==source_clips.size() and all_sounds
        client.spell_effects.clear()
    client.set_process(true)
    client.camera.global_transform=original_camera
    return {"passed":success and samples.size()==3,"sampleLevel":recorded.characterLevel,"source":"evidence/combat/archer-actions.json","actions":samples}
