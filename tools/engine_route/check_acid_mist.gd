extends "check_combat_controls.gd"

func participant_command(api,id,kind,args) -> Dictionary:
    return await api.request("/api/command",{"requestId":api.operation_id(),"characterId":id,"kind":kind,"args":args})

func run() -> void:
    client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    client.automated_check=true
    client.api.base_url=OS.get_cmdline_user_args()[0]
    var session=await client.api.request("/api/session",{})
    client.api.token=session.token
    var created=await client.api.request("/api/characters",{"jobId":"THM","name":"花霧","requestId":client.api.operation_id()})
    var own=created.career.characterId
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for ability in client.catalog.abilities: client.abilities[ability.id]=ability
    buddy=preload("res://Authority.gd").new()
    root.add_child(buddy)
    var peers=[]
    var peer_ids=[]
    for nickname in ["朱槿","玉簪","木蘭"]:
        var peer=preload("res://Authority.gd").new()
        root.add_child(peer)
        peer.base_url=client.api.base_url
        peers.append(peer)
        peer_ids.append(await create(peer,"THM",nickname))
    output=client.project_root.path_join("evidence/enemy-motion")
    var entered=await participant_command(client.api,own,"enter",{"routeId":"totorak.study","buildId":"thm.foundation"})
    await participant_command(client.api,own,"autocast",{"enabled":false})
    for i in peers.size():
        var joined=await participant_command(peers[i],peer_ids[i],"party-join",{"partyId":entered.state.partyId,"buildId":"thm.foundation"})
        check(joined.get("accepted",false),"Joined observing player "+str(i))
        await participant_command(peers[i],peer_ids[i],"autocast",{"enabled":false})
    client.character_id=own
    await client._poll()
    await client._command("target",{"targetId":"coeurl-nine-tails-1"})
    var observed={}
    var found={}
    var deadline=Time.get_ticks_msec()+25000
    while Time.get_ticks_msec()<deadline and observed.is_empty():
        await process_frame
        for cue in client.spell_effects.effects:
            if cue.element!="acid_mist" or cue.age<1.8: continue
            var both=cue.layers.filter(func(layer):return layer.node.is_visible_in_tree())
            if both.size()!=2:continue
            var name=str(cue.get_meta("actor_id"))
            var enemy=client.encounter_view.entities.get(name)
            if not check(is_instance_valid(enemy),"Native caster exists in normal encounter"):break
            var live=client.state.combat.enemies.filter(func(e):return e.id==name and int(e.health)>0)
            if live.is_empty() or client.intermission.visible: continue
            var events=client.state.combat.events.filter(func(e):return e.kind=="enemy-attack-resolved" and e.abilityId=="acid-mist" and e.actorId==name)
            check(not events.is_empty() and cue.get_meta("instance_id")==events.back().instanceId,"Cue matches one authoritative Acid Mist release")
            check(cue.position.distance_to(enemy.position)<.02,"Fog starts at the flower's rendered ground position")
            var mesh=both[1].node.mesh
            check(both[0].node.mesh is QuadMesh and mesh is ArrayMesh and mesh.get_faces().size()==448*3,"Native smoke card and 448-triangle dome are visible")
            check(both[0].material.get_shader_parameter("cloud") is Texture2D and both[1].material.get_shader_parameter("smoke") is Texture2D,"Both original smoke and cloud textures are bound")
            var visible_count=client.spell_effects.effects.filter(func(f):return f.element=="acid_mist" and f.get_meta("instance_id")==cue.get_meta("instance_id")).size()
            check(visible_count==1,"One cue per cast")
            observed={"room":client.state.combat.encounterId,"enemy":name,"release":cue.get_meta("instance_id"),
                "ageSeconds":cue.age,"lifetimeSeconds":cue.lifetime,"layers":both.map(func(l):return {"frame":l.start_frame,"texture":l.particle.texture,"scale":str(l.node.scale)}),
                "domeFaces":mesh.get_faces().size()/3}
            found={"cue":weakref(cue)}
            await screenshot("acid-mist-in-game")
            break
    check(not observed.is_empty(),"Two sourced fog layers appeared in live combat")
    if not found.is_empty():
        var old=found.cue
        deadline=Time.get_ticks_msec()+6000
        while old.get_ref()!=null and Time.get_ticks_msec()<deadline:await process_frame
        check(old.get_ref()==null,"The old cast releases its visuals after the original particle lifetimes")
    FileAccess.open(output.path_join("acid-mist-gameplay.json"),FileAccess.WRITE).store_string(JSON.stringify({
        "passed":issues.is_empty(),"checks":results,"errors":issues,"observed":observed,"screenshots":shots},"  "))
    print("ACID MIST ",issues)
    for peer in peers: peer.queue_free()
    await release_client()
    quit(0 if issues.is_empty() else 1)
