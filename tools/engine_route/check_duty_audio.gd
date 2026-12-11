extends SceneTree

var client
var errors=[]
var records={}
var directory=""

func _initialize() -> void: call_deferred("run")

func observe(phase: String, expected: String,route: String) -> void:
    var music=client.native_music
    var state=client.state
    await create_timer(.13).timeout
    var info=music.evidence()
    var checks=records[route]
    var row={"phase":phase,"cue":info.cue,"playing":info.playing,"nativePath":music.cues.get(info.cue,{}).get("nativePath",""),
        "serverTick":state.serverTick,"runPhase":state.character.run.phase,"pagesMatch":client.page=="dungeon"}
    if info.playing:
        var head=music.streams[info.cue].instantiate_playback()
        head.start(minf(1.5,music.streams[info.cue].get_length()/2))
        var frames=head.mix_audio(1.0,4096)
        var energy=0.0
        for frame in frames: energy+=frame.length_squared()
        row["decodedRms"]=sqrt(energy/maxi(1,frames.size()*2))
        row["mixedFrames"]=frames.size()
        head.stop()
    checks.append(row)
    if info.cue!=expected or info.playing!=not expected.is_empty() or (info.playing and row.decodedRms<=0) or not row.pagesMatch:
        errors.append([route,phase,expected,row])

func owner(entry) -> void:
    client.api.token=entry.token
    client.character_id=entry.id

func run() -> void:
    var data=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    client.automated_check=true
    client.set_process(false)
    client.api.base_url=data.url
    client.api.token=data.entries[0].token
    directory=client.project_root+"/evidence/client"
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for ability in client.catalog.abilities: client.abilities[ability.id]=ability
    var music=client.native_music
    for entry in data.entries:
        owner(entry)
        await client._poll()
        if entry.has("accept"):
            var args={"questId":int(entry.accept.args.questId)}
            if entry.accept.args.npcId!=null: args["npcId"]=int(entry.accept.args.npcId)
            await client._command(entry.accept.kind,args)
            if not client.status.text.is_empty(): errors.append("quest "+entry.route+" "+client.status.text)
        await client._command("enter",{"routeId":entry.route,"buildId":entry.build})
        if not client.state.character.get("run") is Dictionary or client.state.character.run.dungeonId!=entry.route:
            errors.append("entry failed "+entry.route+" "+client.status.text)
            continue
        var rule=music.duty_routes[entry.route]
        records[entry.route]=[]
        await observe("entered",rule.exploration if entry.route=="windcut.quarry" else rule.battle,entry.route)
        if entry.route=="windcut.quarry":
            var args={"abilityId":"mrd.tomahawk","targetId":"quarry-scrambler-west"}
            await client._command("ability",args)
            await client._poll()
            await observe("ordinary enemy",rule.battle,entry.route)
            await client._command("target",{"targetId":"quarry-forewatch"})
            for peer in entry.peers:
                client.api.token=peer.token
                var reply=await client.api.request("/api/command",{"kind":"party-join","characterId":peer.id,"requestId":client.api.operation_id(),
                    "args":{"partyId":client.state.partyId,"buildId":peer.build}})
                if not reply.get("accepted",false): errors.append("Could not join quarry party: "+str(reply.get("reason")))
            client.api.token=entry.token
        await client._command("autocast",{"enabled":true})
    data.entries.reverse()
    for entry in data.entries:
        if not records.has(entry.route): continue
        owner(entry)
        var deadline=Time.get_ticks_msec()+66000
        var seen={}
        var rule=music.duty_routes[entry.route]
        while Time.get_ticks_msec()<deadline:
            await client._poll()
            if client.state.character.run.phase!="active": break
            if entry.route=="windcut.quarry":
                var combat=client.state.combat
                var bosses=rule.bossByStage
                var cue=music.cue
                if bosses.has(combat.encounterId) and cue==bosses[combat.encounterId].cue and not seen.has(cue):
                    seen[cue]=true
                    await observe(combat.encounterId,cue,entry.route)
                    var pruned=client.state.duplicate(true)
                    pruned.combat.events=[]
                    for enemy in pruned.combat.enemies:
                        if enemy.id==bosses[combat.encounterId].enemyId: enemy.health=enemy.maxHealth
                    music.update_state(pruned)
                    if music.cue!=cue: errors.append("Lost boss music when the event window advanced.")
                    records[entry.route].back()["retainedAfterEventWindow"]=music.cue==cue
            await create_timer(.2).timeout
        if client.state.character.run.phase=="completed":
            await observe("cleared",rule.victory,entry.route)
        else: errors.append(entry.route+" did not clear")
        if entry.route=="windcut.quarry" and seen.size()!=2: errors.append("Missing quarry boss transitions "+str(seen))
    var file=FileAccess.open(directory+"/duty-music.json",FileAccess.WRITE)
    file.store_string(JSON.stringify({"passed":errors.is_empty(),"errors":errors,"routes":records,
        "scope":"Normal Main -> local authority commands and combat, then Godot Vorbis playback. Only prerequisite progress was seeded in disposable accounts."},"  "))
    print("DUTY MUSIC ",JSON.stringify(errors))
    music.select_cue("","")
    client.encounter_view.reset_run()
    client.spell_effects.clear()
    await create_timer(.6).timeout
    client.queue_free()
    await process_frame
    quit(0 if errors.is_empty() else 1)
