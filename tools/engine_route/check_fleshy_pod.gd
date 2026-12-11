extends "check_combat_controls.gd"

func command(api,id,kind,args) -> Dictionary:
    return await api.request("/api/command",{"requestId":api.operation_id(),"characterId":id,"kind":kind,"args":args})

func run() -> void:
    client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    client.automated_check=true
    client.api.base_url=OS.get_cmdline_user_args()[0]
    var own=await create(client.api,"THM","繭影")
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for ability in client.catalog.abilities: client.abilities[ability.id]=ability
    buddy=preload("res://Authority.gd").new()
    root.add_child(buddy)
    var peers=[]
    var peer_ids=[]
    for nickname in ["赤玉","格桑","禾苗"]:
        var peer=preload("res://Authority.gd").new()
        root.add_child(peer)
        peer.base_url=client.api.base_url
        peers.append(peer)
        peer_ids.append(await create(peer,"THM",nickname))
    output=client.project_root.path_join("evidence/enemy-motion")
    var entered=await command(client.api,own,"enter",{"routeId":"totorak.study","buildId":"thm.foundation"})
    for i in peers.size():
        var joined=await command(peers[i],peer_ids[i],"party-join",{"partyId":entered.state.partyId,"buildId":"thm.foundation"})
        check(joined.get("accepted",false),"Joined field observer "+str(i))
    client.character_id=own
    await client._poll()
    var observed={}
    var stages=[]
    var seen_attacks={}
    var seen_enemies={}
    var burst_tick=-1
    var instance=""
    var deadline=Time.get_ticks_msec()+100000
    while Time.get_ticks_msec()<deadline:
        await process_frame
        if client.page!="dungeon":continue
        var combat=client.state.combat
        if combat.encounterId not in stages:
            stages.append(combat.encounterId)
            print("POD ROUTE ",combat.encounterId)
            if combat.encounterId=="totorak.graffias":
                await client._command("autocast",{"enabled":false})
                for i in peers.size():await command(peers[i],peer_ids[i],"autocast",{"enabled":false})
        for enemy in combat.enemies:seen_enemies[enemy.id]=enemy.health
        for e in combat.events:
            if e.kind.begins_with("enemy-"):
                var action=str(e.get("abilityId"))
                if not seen_attacks.has(action):print("POD ACTION ",action)
                seen_attacks[action]=e.tick
                if e.kind=="enemy-despawned" and e.get("targetId")==instance and action=="pod-poison-burst":
                    burst_tick=e.tick
        var career_run=client.state.character.run
        if career_run.intermission is Dictionary and career_run.intermission.status=="pending":
            await client._command("intermission",{"choiceId":career_run.intermission.id,"option":"safe"});continue
        if career_run.offers is Dictionary:
            var option=career_run.offers.options[0]
            var choice={"offerId":career_run.offers.id,"abilityId":option.abilityId}
            if option.replacementRequired:choice.replacementAbilityId=option.replaceableAbilityIds[0]
            await client._command("select",choice);continue
        if not instance.is_empty():
            if burst_tick>=0 and not client.encounter_view.entities.has(instance): break
            continue
        for enemy in combat.enemies:
            if not str(enemy.id).begins_with("fleshy-pod") or enemy.health<=0 or not client.encounter_view.entities.has(enemy.id): continue
            var model=client.encounter_view.entities[enemy.id].get_node_or_null("Visual")
            if not check(model!=null,"Pod spawned with its original visual"):break
            instance=str(enemy.id)
            var meshes=model.find_children("*","MeshInstance3D",true,false)
            var triangles=0
            var material_names=[]
            for child in meshes:
                triangles+=child.mesh.get_faces().size()/3
                for i in child.mesh.get_surface_count():
                    var mat=child.get_active_material(i)
                    if not mat.resource_name in material_names:material_names.append(mat.resource_name)
            check(stages==["totorak.coeurl-one","totorak.coeurl-two","totorak.graffias"],"Reached Graffias through both flower bosses")
            check(enemy.nativeModelPath.ends_with("/f1r1_k1_ochu2.mdl") and model.scale.is_equal_approx(Vector3.ONE*.7),"Authoritative pod model and base scale")
            check(triangles==1077 and material_names.size()==3 and model.is_visible_in_tree(),"Original 1077 triangles and three materials are drawn")
            check(not enemy.targetable,"Pod remains a non-targetable area mechanic")
            observed={"instance":instance,"nativeModelPath":enemy.nativeModelPath,"triangles":triangles,"materials":material_names,
                "spawnTick":combat.tick,"position":enemy.position,"stages":stages}
            await screenshot("fleshy-pod-in-game")
            break
    check(burst_tick>=0 and not observed.is_empty() and not client.encounter_view.entities.has(instance),"Spawned pod disappears after its attack")
    observed["despawnTick"]=burst_tick
    FileAccess.open(output.path_join("fleshy-pod-gameplay.json"),FileAccess.WRITE).store_string(JSON.stringify({
        "passed":issues.is_empty(),"checks":results,"errors":issues,"observed":observed,"screenshots":shots,"stages":stages,"seenEnemies":seen_enemies,"seenAttacks":seen_attacks},"  "))
    print("POD ",issues)
    for peer in peers:peer.queue_free()
    await release_client()
    quit(0 if issues.is_empty() else 1)
