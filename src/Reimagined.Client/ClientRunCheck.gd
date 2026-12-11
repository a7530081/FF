extends RefCounted

const ReceiptCheck=preload("SettlementReceiptCheck.gd")

var spell_captures: Dictionary = {}
var local_spell_phases: Dictionary = {}
var town_evidence: Dictionary = {}
var town_screenshots: Array = []
var quarry_districts: Dictionary = {}
var quarry_screenshots: Array = []
var intermission_checks: Dictionary = {}
var quarry_choice = "trial" if "--final-trial" in OS.get_cmdline_user_args() else "safe"

func prepare_town(client: Node) -> void:
    if client.town == null or not client.state.has("character"):
        client.get_tree().quit(4)
        return
    await client.get_tree().create_timer(0.26).timeout
    await _capture(client,"town-entry",town_screenshots)
    town_evidence["reusedProps"] = client.town.props_loaded.duplicate()
    town_evidence["reusedSurfaceTextures"] = client.town.surfaces_loaded.duplicate()
    town_evidence["reachedQuest"] = await _visit(client,"quest")
    await _capture(client,"town-quest",town_screenshots)
    await client._command("quest-accept",{"questId":"trail-survey"})
    town_evidence["questAccepted"] = "quest.accepted.trail-survey" in client.state.character.career.get("unlockFlags",[])
    town_evidence["reachedRoute"] = await _visit(client,"route")
    await _capture(client,"town-route",town_screenshots)
    await client._command("enter",{"buildId":"thm.foundation"})

# Exercises the real client command path with an isolated character.
func execute(client: Node) -> void:
    if not client.state.get("character",{}).get("run") is Dictionary:
        printerr("Could not enter practice route after street interaction")
        client.get_tree().quit(4)
        return
    var capture_spell = _capture_spell.bind(client)
    client.spell_effects.phase_visible.connect(capture_spell)
    var began = Time.get_ticks_msec()
    var initial = client.state.character.run.duplicate(true)
    var stages: Array = []
    var choices = 0
    var events: Dictionary = {}
    var screenshots: Array = []
    var check_error = ""
    var last_offer = ""
    var last_move = Vector2.ZERO
    while Time.get_ticks_msec()-began < 180000:
        await client._poll()
        var run = client.state.character.get("run")
        if not run is Dictionary:
            check_error = "Run disappeared before settlement"
            break
        await _observe_choice(client,run,"trial",screenshots)
        var combat = client.state.get("combat")
        if combat is Dictionary:
            if combat.encounterId not in stages:
                stages.append(combat.encounterId)
                await _capture(client,"run-stage-%d" % stages.size(),screenshots)
            for event in combat.get("events",[]): events[str(event.sequence)] = event
            var movement = _avoid(combat,client.character_id)
            if movement != Vector2.ZERO or last_move != Vector2.ZERO:
                await client._command("move",{"x":movement.x,"z":movement.y})
            last_move = movement
        var offer = run.get("offers")
        if offer is Dictionary and offer.id != last_offer and not offer.get("options",[]).is_empty():
            await _capture(client,"run-choice-%d" % choices,screenshots)
            last_offer = offer.id
            var option = offer.options[0]
            for candidate in offer.options:
                if candidate.abilityId == "thm.fire":
                    option = candidate
                    break
            var args = {"offerId":offer.id,"abilityId":option.abilityId}
            if option.get("replacementRequired",false): args.replacementAbilityId = option.replaceableAbilityIds[0]
            await client._command("select",args)
            choices += 1
        if str(run.get("phase","")).to_lower() == "completed": break
        if str(run.get("phase","")).to_lower() == "failed":
            check_error = "Party failed encounter"
            break
        await client.get_tree().create_timer(0.25).timeout
    var final_run = client.state.character.get("run",{}).duplicate(true)
    var cleared = str(final_run.get("phase","")).to_lower() == "completed"
    var settlement = {}
    var receipt_view = {}
    var next_run = {}
    var unlocked_sample = {}
    if cleared:
        receipt_view = await ReceiptCheck.collect(client)
        if not receipt_view.passed:
            check_error = "Town settlement panel did not match the authority: "+str(receipt_view)
        settlement = client.state.get("lastSettlement",{})
        await _capture(client,"run-settlement",screenshots)
        var loot: Dictionary = settlement.get("loot",{})
        town_evidence["obtainedGearAndProof"] = loot.get("field.nightwatch-band",0) == 1 and loot.get("proof.shed-chitin",0) == 1
        town_evidence["returnedToQuest"] = await _visit(client,"quest")
        await client._command("quest-turn-in",{"questId":"trail-survey"})
        await client._command("quest-turn-in",{"questId":"trail-survey"})
        var career = client.state.character.career
        town_evidence["oneTimeTurnIn"] = "quest.trail-survey" in career.unlockFlags and "field.trail-boots" in career.ownedEquipment and not career.questItems.has("proof.shed-chitin")
        town_evidence["reachedGear"] = await _visit(client,"gear")
        await client._command("equip",{"slot":"accessory","itemId":"field.nightwatch-band"})
        await client._command("equip",{"slot":"boots","itemId":"field.trail-boots"})
        await _capture(client,"town-equipped",town_screenshots)
        town_evidence["returnedToRoute"] = await _visit(client,"route")
        var entry = {"buildId":"thm.foundation"}
        if "--quarry" in OS.get_cmdline_user_args(): entry["routeId"] = "windcut.quarry"
        await client._command("enter",entry)
        receipt_view["hiddenOnNextEntry"] = not client.settlement_receipt.visible
        next_run = client.state.character.get("run",{}).duplicate(true)
        for actor in client.state.get("combat",{}).get("actors",[]):
            if actor.id == client.character_id: town_evidence["equippedHealth"] = int(actor.maxHealth)
        unlocked_sample = await _sample_unlocked_elements(client)
    elif check_error.is_empty(): check_error = "Timed out after 180 seconds"
    var success = cleared and receipt_view.get("passed",false) and receipt_view.get("hiddenOnNextEntry",false) and settlement.get("cleared",false) and int(next_run.get("level",0)) == 1 and next_run.get("id","") != initial.id
    var trial_check: Dictionary = intermission_checks.get(initial.id,{})
    var trial_ok = trial_check.has("clicked") and (trial_check.has("succeeded") or trial_check.has("failed"))
    success = success and trial_ok and next_run.get("intermission") == null
    if not trial_ok and check_error.is_empty(): check_error = "Intermission trial was not selected and resolved in the client"
    var audio = client.native_music.evidence()
    var enemy_presentation = client.encounter_view.presentation_evidence()
    var spells = client.spell_effects.evidence()
    spells["localPhases"] = local_spell_phases
    spells["screenshots"] = spell_captures
    spells["unlockedSample"] = unlocked_sample
    var spell_success = spells.missingTextures.is_empty()
    for phase in ["charge", "release", "impact"]:
        var key = "ice." + phase
        spell_success = spell_success and local_spell_phases.has(key)
        if DisplayServer.get_name() != "headless":
            spell_success = spell_success and not str(spell_captures.get(key, "")).is_empty()
    success = success and spell_success
    if not spell_success and check_error.is_empty(): check_error = "Local spell phases or texture capture missing"
    var audio_success = audio.mixedFrames > 0 and audio.mixedPeak > 0.0 and audio.issues.is_empty()
    var observed_cues: Array = []
    for transition in audio.transitions: observed_cues.append(transition.cue)
    audio_success = audio_success and "battle" in observed_cues and "victory" in observed_cues and "town.uldah" in observed_cues
    success = success and audio_success
    if not audio_success and check_error.is_empty(): check_error = "Original music mixer or state routing check failed"
    success = success and enemy_presentation.playedOriginalSounds > 0
    if enemy_presentation.playedOriginalSounds == 0 and check_error.is_empty(): check_error = "No original enemy release sound played"
    var town_ok = int(town_evidence.get("equippedHealth",0)) == 1105
    for key in ["reachedQuest","questAccepted","reachedRoute","obtainedGearAndProof","returnedToQuest","oneTimeTurnIn","reachedGear","returnedToRoute"]:
        town_ok = town_ok and town_evidence.get(key,false)
    success = success and town_ok
    if not town_ok and check_error.is_empty(): check_error = "Town, quest, loot or equipped health verification failed"
    town_evidence["passed"] = town_ok
    town_evidence["screenshots"] = town_screenshots
    var result = {"scope":"Actual Godot client / normal HTTP commands / automated choices and avoidance; no human acceptance","passed":success,"error":check_error,"durationSeconds":(Time.get_ticks_msec()-began)/1000.0,"stages":stages,"choices":choices,"finalRun":final_run,"settlement":settlement,"nextRun":next_run,"events":events.values(),"screenshots":screenshots,"audio":audio,"enemyPresentation":enemy_presentation,"environment":client.source_environment_report,"spellEffects":spells,"town":town_evidence,"sourceRenderFidelityAccepted":false}
    result["intermissionChecks"] = intermission_checks
    result["settlementReceipt"] = receipt_view
    if "--quarry" in OS.get_cmdline_user_args():
        var quarry_result = await _finish_quarry(client)
        result["quarry"] = quarry_result
        success = success and quarry_result.passed
        result["passed"] = success
        if not quarry_result.passed:
            check_error = "Quarry district, clear or reward failed"
            result["error"] = check_error
    var file = FileAccess.open(client.project_root+"/evidence/client/full-run.json",FileAccess.WRITE)
    file.store_string(JSON.stringify(result,"  "))
    client.spell_effects.phase_visible.disconnect(capture_spell)
    print(JSON.stringify({"fullRunPassed":success,"stages":stages,"choices":choices,"error":check_error}))
    client.get_tree().quit(0 if success else 6)

func _observe_choice(client: Node,run: Dictionary,option: String,images: Array) -> void:
    var choice = run.get("intermission")
    if not choice is Dictionary: return
    var seen: Dictionary = intermission_checks.get_or_add(run.id,{"route":run.dungeonId,
        "finalBonusCareerXp":choice.get("finalBonusCareerXp",0)})
    var stage = str(choice.status)
    if seen.has(stage): return
    if stage == "pending":
        var button = client.intermission.find_child("ChooseSafe" if option == "safe" else "ChooseTrial",true,false) as Button
        if button == null or not button.is_visible_in_tree() or button.disabled: return
        await _capture(client,"intermission-"+run.dungeonId+"-"+option+"-offer",images)
        seen["clicked"] = option
        button.pressed.emit()
    else:
        var result = client.intermission.find_child("IntermissionResult",true,false) as Label
        if result == null or not result.is_visible_in_tree(): return
        seen[stage] = result.text
        await _capture(client,"intermission-"+run.dungeonId+"-"+option+"-"+stage,images)
        return
    seen[stage] = choice.nextEncounterId

func _sample_unlocked_elements(client: Node) -> Dictionary:
    var acquired: Array[String] = []
    var last_offer = ""
    var deadline = Time.get_ticks_msec() + 35000
    var waited = false
    while Time.get_ticks_msec() < deadline:
        await client._poll()
        await _observe_quarry(client)
        var run = client.state.character.get("run")
        if not run is Dictionary: break
        await _observe_choice(client,run,quarry_choice,quarry_screenshots)
        var offer = run.get("offers")
        if offer is Dictionary and not offer.get("options",[]).is_empty() and offer.id != last_offer:
            last_offer = offer.id
            var pick = offer.options[0]
            var preferred = false
            for option in offer.options:
                if str(option.abilityId) in ["thm.fire","thm.thunder"] and str(option.abilityId) not in acquired:
                    pick = option
                    preferred = true
                    break
            if not preferred and acquired.size() < 2 and run.rerollsRemaining > 0 and offer.get("hasRerollAlternatives",true) and not waited:
                await client._command("reroll",{"offerId":offer.id})
                waited = true
                continue
            waited = false
            var args = {"offerId":offer.id,"abilityId":pick.abilityId}
            if pick.get("replacementRequired",false): args.replacementAbilityId = pick.replaceableAbilityIds[0]
            await client._command("select",args)
            if str(pick.abilityId) in ["thm.fire","thm.thunder"] and client.state.character.run.abilities.has(pick.abilityId):
                if str(pick.abilityId) not in acquired: acquired.append(str(pick.abilityId))
        if local_spell_phases.has("fire.impact") and local_spell_phases.has("thunder.impact"): break
        if str(run.get("phase","")).to_lower() in ["completed","failed"]: break
        await client.get_tree().create_timer(0.2).timeout
    return {"acquired":acquired,"fireImpact":local_spell_phases.has("fire.impact"),
        "thunderImpact":local_spell_phases.has("thunder.impact"),"thunderWasInstant":not local_spell_phases.has("thunder.charge")}

func _observe_quarry(client: Node) -> void:
    if not "--quarry" in OS.get_cmdline_user_args() or client.scene_key != "windcut-quarry": return
    var district: String = client.scene_map.current_district
    if district.is_empty() or quarry_districts.has(district) or client.scene_map.scenery == null: return
    quarry_districts[district] = client.scene_map.scenery.loaded_instances
    await _capture(client,"quarry-"+district,quarry_screenshots)

func _finish_quarry(client: Node) -> Dictionary:
    var deadline = Time.get_ticks_msec()+100000
    var settlement: Dictionary = {}
    while Time.get_ticks_msec() < deadline:
        await client._poll()
        var run = client.state.character.get("run")
        if not run is Dictionary or run.dungeonId != "windcut.quarry": break
        await _observe_choice(client,run,quarry_choice,quarry_screenshots)
        await _observe_quarry(client)
        var phase = str(run.phase).to_lower()
        if phase == "completed":
            await client._command("settle")
            settlement = client.state.get("lastSettlement",{})
            break
        if phase == "failed": break
        var offer = run.get("offers")
        if offer is Dictionary and not offer.options.is_empty():
            var option = offer.options[0]
            var args = {"offerId":offer.id,"abilityId":option.abilityId}
            if option.get("replacementRequired",false): args.replacementAbilityId = option.replaceableAbilityIds[0]
            await client._command("select",args)
        var combat = client.state.get("combat")
        if combat is Dictionary:
            var movement = _avoid(combat,client.character_id)
            await client._command("move",{"x":movement.x,"z":movement.y})
        await client.get_tree().create_timer(0.20).timeout
    var passed = quarry_districts.get("forecourt",0)>0 and quarry_districts.get("ridge",0)>0
    # This acceptance run takes a THM into the quarry.
    var loot: Dictionary = settlement.get("loot",{})
    passed = passed and settlement.get("cleared",false) and loot.get("item.3787",0)==1
    passed = passed and not loot.has("item.3786") and not loot.has("field.ironridge-band") and not loot.has("field.quarry-guardcoat")
    var decision: Dictionary = intermission_checks.get(settlement.get("runId",""),{})
    passed = passed and decision.get("clicked") == quarry_choice
    if quarry_choice == "safe":
        passed = passed and decision.has("safe") and settlement.get("intermissionCareerExperience",0)==0
    else:
        passed = passed and decision.has("succeeded") and int(decision.get("finalBonusCareerXp",0))>0
        passed = passed and decision.get("finalBonusCareerXp")==settlement.get("intermissionCareerExperience")
    return {"passed":passed,"nativeInstancesByDistrict":quarry_districts,"settlement":settlement,"screenshots":quarry_screenshots}

func _visit(client: Node,id: String) -> bool:
    var destination: Vector3 = client.town.station_position(id)
    var waypoints: PackedVector2Array = [Vector2(destination.x,destination.z)]
    if client.town.origin_town_id == "gridania":
        # The measured walkways flank the central aetheryte. Visit its outside edge before crossing.
        var target_side = -4.6 if destination.x < 0 else 3.4
        var start_side = -4.6 if client.town_position.x < 0 else (3.4 if client.town_position.x > 0 else 0.0)
        var crossing = 4.8 if client.town_position.z > -3.0 else -5.5
        waypoints = []
        if start_side != 0.0 and start_side != target_side:
            waypoints.append(Vector2(start_side,crossing))
        if start_side != target_side:
            waypoints.append(Vector2(target_side,crossing))
        waypoints.append(Vector2(target_side,destination.z))
        waypoints.append(Vector2(destination.x,destination.z))
    if client.town.has_method("path_to"):
        # Full-territory Ul'dah: the server's station points are not all reachable in a straight line;
        # follow a flood path on the original collision to within the 2.5 m interaction range.
        waypoints = []
        for p in client.town.path_to(client.town_position,destination,2.0):
            waypoints.append(Vector2(p.x,p.z))
        if waypoints.is_empty(): return false
    var step = 0
    var timed = client.town.has_method("path_to")
    var end = Time.get_ticks_msec()+30000
    var frame = 0
    while (frame < 220 or timed) and Time.get_ticks_msec() < end:
        frame += 1
        if client.town.nearest_station(client.town_position) == id:
            client._move_in_town(Vector2.ZERO,0.05)
            return client._open_town_station()
        var at = Vector2(client.town_position.x,client.town_position.z)
        if step+1 < waypoints.size() and at.distance_to(waypoints[step]) < 0.16: step += 1
        var travel = waypoints[step] - at
        if timed:
            # Real-time walking against the authority (town-move at its speed).
            var dt = clampf(client.get_process_delta_time(),0.001,0.1)
            client._move_in_town(travel.normalized()*minf(1.0,travel.length()/(4.5*dt)),dt)
        else:
            client._move_in_town(travel.normalized(),minf(0.05,travel.length()/4.0))
        await client.get_tree().process_frame
    return false

func _capture_spell(element: String, phase: String, actor_id: String, client: Node) -> void:
    if actor_id != client.character_id: return
    # [spell-chain] The shared chain labels a cue by ability id; this check's keys use the element name.
    element = {"thm.blizzard":"ice","thm.fire":"fire","thm.thunder":"thunder"}.get(element,element)
    var key = "%s.%s" % [element,phase]
    local_spell_phases[key] = int(local_spell_phases.get(key,0)) + 1
    if DisplayServer.get_name() == "headless" or spell_captures.has(key) or client.upgrades.visible: return
    spell_captures[key] = ""
    await RenderingServer.frame_post_draw
    var path = client.project_root+"/evidence/client/spell-"+element+"-"+phase+".png"
    if client.get_viewport().get_texture().get_image().save_png(path) == OK:
        spell_captures[key] = path

func _capture(client: Node,name: String,files: Array) -> void:
    if DisplayServer.get_name() == "headless": return
    await RenderingServer.frame_post_draw
    var path = client.project_root+"/evidence/client/"+name+".png"
    if client.get_viewport().get_texture().get_image().save_png(path) == OK: files.append(path)

func _avoid(combat: Dictionary,id: String) -> Vector2:
    var self_actor = {}
    for actor in combat.get("actors",[]):
        if actor.id == id: self_actor = actor
    if self_actor.is_empty(): return Vector2.ZERO
    var point = Vector2(self_actor.position.x,self_actor.position.z)
    for enemy in combat.get("enemies",[]):
        var warning = enemy.get("telegraph")
        if not warning is Dictionary: continue
        var origin = Vector2(warning.origin.x,warning.origin.z)
        var offset = point-origin
        var distance = offset.length()
        var direction = Vector2(warning.direction.x,warning.direction.z)
        var side = Vector2(direction.y,-direction.x)
        var danger = distance < warning.radius+0.7
        if warning.shape == "line":
            danger = offset.dot(direction) > -0.5 and offset.dot(direction) < warning.radius+0.5 and absf(offset.dot(side)) < maxf(0.5,warning.innerRadius)+0.7
        elif warning.shape == "cone": danger = danger and offset.normalized().dot(direction) > cos(deg_to_rad(warning.angleDegrees/2+10))
        elif warning.shape == "donut": danger = danger and distance > warning.innerRadius-0.7
        if danger:
            if warning.shape in ["line","cone"]: return side
            if warning.shape == "donut": return -offset.normalized()
            return offset.normalized() if distance > 0.01 else Vector2.RIGHT
    for area in combat.get("areas",[]) if combat.get("areas") is Array else []:
        var offset = point-Vector2(area.origin.x,area.origin.z)
        if offset.length() < area.radius+0.8: return offset.normalized() if offset.length() > 0.01 else Vector2.RIGHT
    return Vector2.ZERO
