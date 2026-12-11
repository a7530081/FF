extends RefCounted

const TestInput=preload("ClientTestInput.gd")

var failures: Array[String] = []
var results: Dictionary = {}
var characters: Dictionary = {}
var resident_ids: Dictionary = {}
var resident_appearances: Dictionary = {}
var axe_phases: Dictionary = {}
const STATURE={"THM":100,"CNJ":0,"MRD":65}

func execute(client: Node) -> void:
    var folder = client.project_root + "/evidence/client"
    DirAccess.make_dir_recursive_absolute(folder)
    var guide=await preload("CreationGuideCheck.gd").new().verify(client)
    if not guide.passed: failures.append_array(guide.failures)
    for entry in [["THM","uldah","烏爾達哈","/wil_w1/",2055],["CNJ","gridania","格里達尼亞","/fst_f1/",1995],["MRD","limsa","利姆薩・羅敏薩","/sea_s1/",1749]]:
        var job: String = entry[0]
        var origin: String = entry[1]
        await client._show_characters()
        client._show_create()
        var jobs = client.panel.find_child("StarterJob",true,false) as OptionButton
        var preview = client.panel.find_child("OriginPreview",true,false) as Label
        var name_input = client.panel.find_child("CharacterName",true,false) as LineEdit
        var create_button = client.panel.find_child("CreateCharacter",true,false) as Button
        var stature=client.panel.find_child("CharacterHeight",true,false) as HSlider
        if jobs == null or preview == null or name_input == null or create_button == null or stature==null:
            failures.append("Missing character creation controls")
            break
        var job_index = -1
        for index in jobs.item_count:
            if str(jobs.get_item_metadata(index)) == job: job_index = index
        if job_index == -1:
            failures.append("Missing starter " + job)
            continue
        stature.grab_focus()
        TestInput.key(client.get_viewport(),KEY_HOME if STATURE[job]==0 else KEY_END)
        for step in 100-STATURE[job] if STATURE[job]>0 else 0:
            TestInput.key(client.get_viewport(),KEY_LEFT)
        await client.get_tree().process_frame
        var expected_scale=lerpf(.96,1.04,STATURE[job]/100.0)
        var before_switch: float=client.actors.preview.scale.y
        var alternative=0 if job_index!=0 else 1
        if not await TestInput.select_option(client,jobs,alternative) or not await TestInput.select_option(client,jobs,job_index):
            failures.append("Cannot select initial job "+job)
            continue
        var preview_scale: float=client.actors.preview.scale.y
        if int(stature.value)!=STATURE[job] or absf(before_switch-expected_scale)>.0001 or absf(preview_scale-expected_scale)>.0001:
            failures.append("Character height or native model scale changed while browsing jobs for "+job)
        var preview_text = preview.text
        await TestInput.type_name(client,name_input,"Origin"+job)
        var creator_preview=await preload("CreationGuideCheck.gd").inspect_preview(client,job,origin)
        if not creator_preview.passed: failures.append("Playable model previews failed for "+job+": "+str(creator_preview))
        if not await TestInput.click(client,create_button): failures.append("Cannot submit creation form for "+job);continue
        var deadline = Time.get_ticks_msec() + 20000
        while client.page != "town" and Time.get_ticks_msec() < deadline:
            await client.get_tree().process_frame
        if client.page != "town":
            failures.append("Failed to enter town for " + job + " " + client.status.text)
            break
        var career: Dictionary = client.state.character.career
        var stored: float=career.appearance.get("height",-1)
        var city_scale: float=client.actors[client.character_id].scale.y
        if absf(stored-STATURE[job]/100.0)>.0001 or absf(city_scale-expected_scale)>.0001:
            failures.append("Height did not carry through creation and first town entry for "+job)
        creator_preview["height"]={"slider":STATURE[job],"beforeJobSwitch":before_switch,"afterJobSwitch":preview_scale,
            "normalizedInCareer":stored,"townScale":city_scale,"cmpScale":expected_scale}
        characters[job] = career.characterId
        var city_models: Array = []
        for source in client.town.props_loaded:
            if entry[3] in source: city_models.append(source)
        var town_ok = career.selectedJobId == job and career.get("originTownId") == origin and client.town.origin_town_id == origin
        town_ok = town_ok and entry[2] in preview_text and entry[2] in client.header.text and not city_models.is_empty()
        var actor_manifest: Dictionary = client.actors[client.character_id].get_meta("native_asset_manifest",{})
        var hand = actor_manifest.get("appearance_items",{}).get("main_hand",0)
        if int(hand) != entry[4]: failures.append("Incorrect source weapon for " + job + ": " + str(hand))
        if not client.town.scene_issues.is_empty(): failures.append("City scene load errors: " + job)
        await client.get_tree().create_timer(0.65).timeout
        var music = client.native_music.evidence()
        var area_cue = "town." + origin
        var music_ok = music.cue == area_cue and music.playing and music.playbackSeconds > 0.0 and music.issues.is_empty()
        if client.town.has_method("update"):
            # Full-territory Ul'dah: position-driven territory music (BGM 44 by day at the plaza and spawn).
            music_ok = client.native_music.territory_mode and int(client.native_music.territory_selection.get("bgmId",0)) > 0 and music.issues.is_empty()
        if not music_ok: failures.append("Town music did not play: " + origin)
        var screenshot = ""
        if DisplayServer.get_name() != "headless":
            await RenderingServer.frame_post_draw
            screenshot = folder + "/origin-" + origin + ".png"
            if client.get_viewport().get_texture().get_image().save_png(screenshot) != OK:
                failures.append("Could not save " + origin + " screenshot")
        var walk = preload("ClientRunCheck.gd").new()
        var contacts = {}
        for station in ["quest","gear","route"]:
            var reached: bool = await walk._visit(client,station)
            var resident: Dictionary = client.town.residents.get(station,{})
            var base_id = int(resident.get("baseId",0))
            var model = client.town.people.get(station)
            if not reached or model == null or base_id<=0 or resident_ids.has(base_id):
                failures.append("Missing, duplicate or unreachable resident: " + origin + "/" + station)
                continue
            resident_ids[base_id] = true
            var native_parts: Array[String] = []
            for part in model.get_meta("native_asset_manifest",{}).get("parts",[]):
                var native = str(part.get("native_path",""))
                if not native.is_empty(): native_parts.append(native)
            native_parts.sort()
            var appearance = "|".join(native_parts)
            if appearance.is_empty() or resident_appearances.has(appearance):
                failures.append("Residents share the same source meshes: " + origin + "/" + station)
            resident_appearances[appearance] = true
            await client.get_tree().create_timer(0.9).timeout
            var contact_image = ""
            if DisplayServer.get_name() != "headless":
                await RenderingServer.frame_post_draw
                var contact_dir = folder + "/residents"
                DirAccess.make_dir_recursive_absolute(contact_dir)
                contact_image = contact_dir + "/" + origin + "-" + station + ".png"
                if client.get_viewport().get_texture().get_image().save_png(contact_image) != OK:
                    failures.append("Could not capture " + origin + "/" + station)
            var face_screen: Vector2 = client.camera.unproject_position(client.town.to_global(client.town.face_position(station)))
            var viewport: Vector2 = client.get_viewport().get_visible_rect().size
            contacts[station] = {"name":client.town.resident_name(station),"baseId":base_id,"scene":model.scene_file_path,
                "headHeight":client.town.face_position(station).y-client.town.station_position(station).y,
                "faceScreen":[face_screen.x/viewport.x,face_screen.y/viewport.y],
                "originalParts":native_parts,"screenshot":contact_image}
        if not town_ok: failures.append("Scene, career or preview mismatch: " + job)
        results[job] = {"origin":career.get("originTownId"),"preview":preview_text,"creationPreview":creator_preview,"models":city_models,
            "mainHandItem":hand,"renderedNativeInstances":client.town.native_instances,
            "music":{"cue":music.cue,"nativePath":client.native_music.cues.get(area_cue,{}).get("nativePath"),
            "seconds":music.playbackSeconds,"playing":music.playing},"sceneIssues":client.town.scene_issues.duplicate(),
            "routeContact":contacts.has("route"),"residents":contacts,"screenshot":screenshot,"positionAtContact":[client.town_position.x,client.town_position.y,client.town_position.z]}
    if characters.size() == 3:
        for job in ["MRD","THM","CNJ"]:
            await client._show_characters()
            await client._choose_character(characters[job])
            var expected = results[job].origin
            var same_origin = client.town.origin_town_id == expected and client.state.character.career.originTownId == expected
            results[job]["reselectedCorrectTown"] = same_origin
            if not same_origin: failures.append("Wrong town on reselect: " + job)
            var stature=results[job].creationPreview.height
            stature["reselectedScale"]=client.actors[client.character_id].scale.y
            if absf(stature.reselectedScale-stature.cmpScale)>.0001 or absf(client.state.character.career.appearance.height-stature.normalizedInCareer)>.0001:
                failures.append("Height changed after selecting saved character "+job)
        var observers=await verify_multiplayer_height(client)
        results.THM["multiplayerHeight"]=observers
        if not observers.passed: failures.append("External owner's field/duty height mismatch: "+str(observers))
        await client._show_characters()
        await client._choose_character(characters.CNJ)
        await client._command("enter",{"routeId":"windcut.quarry","buildId":"cnj.foundation"})
        results.CNJ["underLevelQuarryEntryRejected"] = client.state.location == "town"
        if not results.CNJ.underLevelQuarryEntryRejected: failures.append("Lv1 entered locked quarry")
        await client._command("enter",{"buildId":"cnj.foundation"})
        var cast_seen = false
        var deadline = Time.get_ticks_msec()+12000
        while Time.get_ticks_msec() < deadline and client.state.location == "dungeon":
            await client._poll()
            for event in client.state.get("combat",{}).get("events",[]):
                if event.get("actorId") == client.character_id and event.get("abilityId") == "cnj.stone" and event.get("kind") == "damage":
                    cast_seen = true
            if cast_seen and client.spell_effects.evidence().visiblePhases.get("earth.impact",0)>0: break
            await client.get_tree().create_timer(0.15).timeout
        results.CNJ["dungeonStoneCast"] = cast_seen
        results.CNJ["earthImpact"] = client.spell_effects.evidence().visiblePhases.get("earth.impact",0)
        if not cast_seen or results.CNJ.earthImpact==0: failures.append("New CNJ did not land a visible Stone in the dungeon")
        await client._show_characters()
        await client._choose_character(characters.MRD)
        var capture_axe = func(element: String,phase: String,actor_id: String):
            if actor_id == client.character_id and element == "tomahawk": axe_phases[phase] = true
        client.spell_effects.phase_visible.connect(capture_axe)
        await client._command("enter",{"buildId":"mrd.foundation"})
        var pull = false
        var stance = false
        deadline = Time.get_ticks_msec()+12000
        while Time.get_ticks_msec()<deadline and client.state.location=="dungeon":
            await client._poll()
            var combat = client.state.get("combat",{})
            for actor in combat.get("actors",[]):
                if actor.id==client.character_id: stance = actor.get("tankStanceActive",false)
            for event in combat.get("events",[]):
                if event.actorId==client.character_id and event.get("abilityId")=="mrd.tomahawk" and event.kind=="damage":
                    pull = true
            if pull and stance and axe_phases.has("impact"): break
            await client.get_tree().create_timer(0.15).timeout
        results.MRD["rangedPullWithStance"] = pull and stance
        results.MRD["visibleTomahawkPhases"] = axe_phases.keys()
        client.spell_effects.phase_visible.disconnect(capture_axe)
        if not axe_phases.has("impact"): failures.append("Local MRD axe impact did not render")
        if not results.MRD.rangedPullWithStance: failures.append("MRD did not pull with the axe and active tank stance")
    var report = {"passed":failures.is_empty() and characters.size()==3,"failures":failures,"origins":results,"creationGuidePassed":guide.passed}
    var output = FileAccess.open(folder+"/town-origins.json",FileAccess.WRITE)
    output.store_string(JSON.stringify(report,"  "))
    output.close()
    print(JSON.stringify({"townOriginsPassed":report.passed,"failures":failures}))
    client.get_tree().quit(0 if report.passed else 7)

func verify_multiplayer_height(client: Node) -> Dictionary:
    var result={"passed":false}
    await client._show_characters()
    await client._choose_character(characters.THM)
    var session=await client.api.request("/api/session",{})
    var remote=preload("Authority.gd").new()
    client.add_child(remote)
    remote.base_url=client.api.base_url
    remote.token=session.token
    var observer=await remote.request("/api/characters",{"jobId":"THM","name":"雪見","requestId":remote.operation_id(),
        "appearance":{"height":.25,"modelRaceCode":"c0101","faceId":1,"hairId":1}})
    if not observer.has("career"): return result
    var id=str(observer.career.characterId)
    var command=func(kind,args):return await remote.request("/api/command",{"requestId":remote.operation_id(),"characterId":id,"kind":kind,"args":args})
    await client._command("field-enter",{"zoneId":140})
    await command.call("field-enter",{"zoneId":140})
    await client._poll()
    await client.get_tree().create_timer(.38).timeout
    var peer_state=await remote.request("/api/state?characterId="+id)
    var field_heights={}
    for person in peer_state.get("field",{}).get("people",[]): field_heights[person.id]=person.get("height",-1)
    result["observedAuthorityHeight"]=field_heights.get(characters.THM,-1)
    result["remoteFieldHeight"]=field_heights.get(id,-1)
    result["remoteFieldScale"]=client.actors[id].scale.y if client.actors.has(id) else -1
    await command.call("field-leave",{})
    await client._command("field-leave")
    await client._command("enter",{"buildId":"thm.foundation"})
    await command.call("party-join",{"partyId":client.state.partyId,"buildId":"thm.foundation"})
    await client._poll()
    await client.get_tree().create_timer(.45).timeout
    var members=client.state.get("members",[]).filter(func(member):return member.actorId==id)
    result["remotePartyHeight"]=members[0].get("appearance",{}).get("height",-1) if not members.is_empty() else -1
    result["remotePartyScale"]=client.actors[id].scale.y if client.actors.has(id) else -1
    result.passed=absf(result.observedAuthorityHeight-1.0)<.0001 and absf(result.remoteFieldHeight-.25)<.0001 and absf(result.remoteFieldScale-.98)<.0001 and absf(result.remotePartyHeight-.25)<.0001 and absf(result.remotePartyScale-.98)<.0001
    remote.queue_free()
    return result
