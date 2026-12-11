extends SceneTree

# Rendered check of the shared spell chain in the ordinary client (Main.tscn) against a live authority.
# Each spell is cast from its hotbar button; the check observes the stages the game itself produced.
# Driven by tests/client/check_spell_chain.py.

const Click = preload("res://ClientTestInput.gd")
const Library = preload("res://NativeActionLibrary.gd")
const TOLERANCE_MS = 100.0   # three native frames at 30 fps

var client: Node
var config: Dictionary
var report := {"casts":[],"failures":[]}

func _initialize() -> void: call_deferred("verify")

var sent_commands: Array = []
func _sent(path: String, body) -> void:
    if path == "/api/command" and body is Dictionary and str(body.get("kind","")) == "ability": sent_commands.append(body)

func verify() -> void:
    config = JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    client = load("res://Main.tscn").instantiate()
    root.add_child(client)
    await process_frame
    client.automated_check = true
    client.api.base_url = config.url
    client.api.dispatched.connect(_sent)
    report.serverBuild = config.get("serverBuild","")
    client.api.token = config.token
    client.catalog = await client.api.request("/api/catalog")
    client.adventure = await client.api.request("/api/adventure")
    for ability in client.catalog.abilities: client.abilities[ability.id] = ability
    await client._choose_character(config.id)
    report.device = RenderingServer.get_video_adapter_name()
    report.headless = DisplayServer.get_name() == "headless"
    var began := Time.get_ticks_msec()
    while Time.get_ticks_msec()-began < int(config.get("entryWaitMs",90000)):
        var combat = client.state.get("combat")
        if client.page == "dungeon" and combat is Dictionary and Library.ready() and Library.pending_textures() == 0 \
                and client.encounter_view.entities.has(config.target) and Time.get_ticks_msec()-began > 2500: break
        await process_frame
    report.libraryReadyMs = Time.get_ticks_msec()-began
    report.entryState = {"lastError":str(client.api.last_error),"status":str(client.status.text),"page":str(client.page),"stateKeys":client.state.keys(),"hasTarget":client.encounter_view.entities.has(config.target),"target":config.target,"entities":client.encounter_view.entities.keys().slice(0,8)}
    report.libraryAtStart = Library.diagnostics()
    if not Library.ready():
        report.failures.append("shared action library not ready")
        await finish()
        return
    await client._command("target",{"targetId":config.target})
    current_target = str(config.target)
    if float(config.get("approach",0.0)) > 0.0: await approach(float(config.approach))
    if config.get("afterKill",false): await after_kill()
    for camera in config.passes:
        for spell in config.spells:
            if spell.get("prelude",false):
                # Sets up a prerequisite (element state, proc); observed but not asserted.
                var kept: int = report.failures.size()
                var setup: Dictionary = await cast(spell,camera,false)
                setup.prelude = true
                report.failures.resize(kept)
                report.casts.append(setup)
                continue
            if float(config.get("preWait",0.0)) > 0.0 and not pre_waited:
                # Gauge that fills only while an enemy holds enmity (PLD oath): let the preludes engage, then wait.
                pre_waited = true
                var waited := Time.get_ticks_msec()
                while Time.get_ticks_msec()-waited < int(float(config.preWait)*1000.0): await process_frame
            report.casts.append(await cast(spell,camera,true))
    if config.get("cancel",true): await cancel_case()
    for n in int(config.get("perfCasts",0)):
        for spell in config.spells:
            report.casts.append(await cast(spell,"default",false))
    await finish()

func finish() -> void:
    report.spellEffects = client.spell_effects.evidence()
    report.passed = report.failures.is_empty()
    var folder: String = config.evidence
    DirAccess.make_dir_recursive_absolute(folder)
    FileAccess.open(folder.path_join("report.json"),FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    var brief = []
    for row in report.casts: brief.append({"spell":row.ability,"camera":row.camera,"ok":row.failures.is_empty(),"failures":row.failures,"timing":row.get("timing",{})})
    print("Spell chain ",JSON.stringify({"passed":report.passed,"failures":report.failures,"casts":brief}))
    client.set_process(false)
    client.spell_effects.clear()
    client.encounter_view.reset_run()
    client.native_music.select_cue("","")
    client.queue_free()
    await process_frame
    quit(0 if report.passed else 1)

var current_target := ""
var pre_waited := false

func _xz(point) -> Vector2:
    return Vector2(float(point.x),float(point.z))

# Walks the caster toward the target with the authority's own move command (world-space input) until it is in range.
func approach(range_m: float) -> void:
    var start := -1.0
    var began := Time.get_ticks_msec()
    while Time.get_ticks_msec()-began < 20000:
        var me := _actor()
        var enemy := _enemy(config.target)
        if me.is_empty() or enemy.is_empty(): break
        var gap: Vector2 = _xz(enemy.position)-_xz(me.position)
        if start < 0.0: start = gap.length()
        if gap.length() <= range_m: break
        var dir := gap.normalized()
        await client._command("move",{"x":dir.x,"z":dir.y})
        for i in 5: await process_frame
    await client._command("move",{"x":0.0,"z":0.0})
    for i in 40: await process_frame     # let the predicted position settle
    report.approach = {"startMeters":snappedf(start,0.01),"rangeMeters":range_m,"endMeters":snappedf((_xz(_enemy(config.target).position)-_xz(_actor().position)).length(),0.01) if not _enemy(config.target).is_empty() and not _actor().is_empty() else -1.0}

# Lets the run's own party (auto-cast on) clear every enemy, then hands the caster back to manual control.
func after_kill() -> void:
    var began := Time.get_ticks_msec()
    while Time.get_ticks_msec()-began < 90000:
        await process_frame
        var alive := 0
        for enemy in client.state.get("combat",{}).get("enemies",[]):
            if int(enemy.health) > 0: alive += 1
        if alive == 0: break
    await client._command("autocast",{"enabled":false})
    for i in 30: await process_frame
    var left := []
    for enemy in client.state.get("combat",{}).get("enemies",[]): left.append("%s:%s"%[enemy.id,enemy.health])
    report.afterKill = {"waitedMs":Time.get_ticks_msec()-began,"enemiesLeft":left,"page":str(client.page)}
    # Finding (k11-us3, SPELL_TRACE): once the run is cleared the intermission panel sits over the hotbar and takes the click,
    # so no ability command leaves the client. The check lets clicks through that panel and records that it was in the way.
    for panel in client.find_children("IntermissionPanel","Control",true,false):
        if panel.visible and panel.mouse_filter == Control.MOUSE_FILTER_STOP:
            report.afterKill.intermissionPanelBlockedHotbar = {"path":str(panel.get_path()),"rect":str(panel.get_global_rect())}
            panel.mouse_filter = Control.MOUSE_FILTER_IGNORE

func _enemy(id: String) -> Dictionary:
    for enemy in client.state.combat.enemies:
        if enemy.id == id: return enemy
    return {}

func _actor() -> Dictionary:
    for actor in client.state.combat.actors:
        if actor.id == config.id: return actor
    return {}

func _trace(text: String) -> void:
    if OS.get_environment("SPELL_TRACE").is_empty(): return
    var file := FileAccess.open(OS.get_environment("SPELL_TRACE"),FileAccess.READ_WRITE if FileAccess.file_exists(OS.get_environment("SPELL_TRACE")) else FileAccess.WRITE)
    file.seek_end()
    file.store_line("%d %s"%[Time.get_ticks_msec(),text])
    file.close()

func _median(values: Array) -> float:
    if values.is_empty(): return 0.0
    var sorted := values.duplicate()
    sorted.sort()
    return sorted[sorted.size()/2]

func cast(spell: Dictionary, camera: String, capture: bool) -> Dictionary:
    var effects = client.spell_effects
    var row := {"ability":spell.ability,"action":int(spell.action),"camera":camera,"captured":capture,"failures":[],"stages":{}}
    var target: String = str(spell.get("target",config.target))
    _trace("cast begin %s target %s afterKill %s"%[spell.ability,target,str(config.get("afterKill",false))])
    if target != current_target:
        current_target = target
        await client._command("target",{"targetId":target})
    if float(config.get("approach",0.0)) > 0.0 and not _enemy(target).is_empty() and not _actor().is_empty()             and (_xz(_enemy(target).position)-_xz(_actor().position)).length() > float(config.approach)+0.3:
        await approach(float(config.approach))
    # Zoom the capture camera on the caster so the motion can be read (the follow camera yields to user input).
    if float(config.get("zoom",1.0)) != 1.0:
        client.orbit.zoom_target = float(config.zoom)
        client.orbit.last_user_input_ms = Time.get_ticks_msec()
    client.orbit.yaw_delta = 1.15 if camera == "orbit" else 0.0
    client.orbit.pitch_delta = -0.12 if camera == "orbit" else 0.0
    # Wait until nothing from an earlier cast is left and the button can be pressed.
    var wait_until := Time.get_ticks_msec()+14000
    var button: Button = null
    var idle_frames: Array = []
    var last_usec := Time.get_ticks_usec()
    while Time.get_ticks_msec() < wait_until:
        await process_frame
        var now_usec := Time.get_ticks_usec()
        idle_frames.append((now_usec-last_usec)/1000.0)
        last_usec = now_usec
        button = client.job_hud.manual_buttons.get(spell.ability)
        var me := _actor()
        if me.is_empty() or int(me.health) <= 0:
            row.failures.append("caster is down")
            report.failures.append("%s/%s: caster is down"%[spell.ability,camera])
            return row
        if not config.get("afterKill",false) and not config.get("noTargetCheck",false) and (_enemy(target).is_empty() or int(_enemy(target).health) <= 0):
            var seen_enemies := []
            for e in client.state.combat.get("enemies",[]): seen_enemies.append("%s:%s/%s"%[e.get("id"),e.get("health"),e.get("maxHealth")])
            row.targetState = {"wanted":target,"entry":_enemy(target),"enemies":seen_enemies,"tick":int(client.state.combat.tick),"actors":client.state.combat.actors.map(func(a): return "%s:%s hp %s"%[a.get("id"),a.get("jobId"),a.get("health")])}
            row.failures.append("target is gone")
            report.failures.append("%s/%s: target is gone"%[spell.ability,camera])
            return row
        if is_instance_valid(button) and not button.disabled and me.get("cast") == null and int(me.get("nextCastAt",0)) <= int(client.state.combat.tick) \
                and effects.effects.is_empty() and effects.impact_ledger.is_empty() and idle_frames.size() > 45: break
    _trace("cast wait done: button valid %s disabled %s"%[str(is_instance_valid(button)),str(is_instance_valid(button) and button.disabled)])
    if not is_instance_valid(button) or button.disabled:
        var me_state := _actor()
        row.buttonState = {"buttonExists":is_instance_valid(button),"disabled":is_instance_valid(button) and button.disabled,"inUnsupportedAbilities":(me_state.get("unsupportedAbilities",[]) as Array).has(spell.ability),
            "category":str(client.abilities.get(spell.ability,{}).get("category","")),"minPermanentLevel":client.abilities.get(spell.ability,{}).get("minPermanentLevel"),"actorLevel":me_state.get("level"),
            "knownByActor":str(me_state.get("abilities",me_state.get("knownAbilities","?"))).contains(spell.ability)}
        row.failures.append("hotbar button unavailable")
        report.failures.append("%s/%s: hotbar button unavailable"%[spell.ability,camera])
        return row
    row.idleFrameMs = {"median":_median(idle_frames.slice(-40)),"max":idle_frames.slice(-40).max()}
    var log_from: int = effects.chain_log.size()
    var hp_before := int(_enemy(target).get("health",0))   # the target is gone from the list after an --after-kill clear
    var hud_before: String = client.target_hud.hp_value.text
    var voices_before := {}
    for name in effects.weapon_voices: voices_before[name] = effects.weapon_voices[name].diagnostics().played_sounds
    var folder: String = str(config.evidence).path_join("%s-%s"%[str(spell.ability).replace(".","-"),camera])
    if capture and not report.headless: DirAccess.make_dir_recursive_absolute(folder)
    # Support spells that need an ally: the lone caster targets itself, as a player would with the party list.
    if client.abilities.get(spell.ability,{}).get("gameplay",{}).get("requiresAllyTarget",false): client.party_target = str(config.id)
    # Client-side gates of Main._use_hotbar, sampled at the click.
    row.gates = {"weaponReady":client.job_hud.weapon_ready,"manualPending":client.manual_request_pending,"autoPending":client.auto_request_pending,
        "autoEnabled":client._auto_enabled(),"argsEmpty":client._manual_ability_args(spell.ability).is_empty()}
    sent_commands.clear()
    if float(config.get("approach",0.0)) > 0.0 and not _enemy(target).is_empty() and not _actor().is_empty():
        # Face the target: a short step toward it with the authority's own move command, then stop.
        var toward: Vector2 = (_xz(_enemy(target).position)-_xz(_actor().position)).normalized()
        for i in 3:
            await client._command("move",{"x":toward.x*0.2,"z":toward.y*0.2})
            await process_frame
        await client._command("move",{"x":0.0,"z":0.0})
        for i in 10: await process_frame
    row.clicked = await Click.click(client,button)
    var hovered = client.get_viewport().gui_get_hovered_control()
    row.hoveredAtClick = str(hovered.get_path()) if hovered != null else ""
    _trace("clicked %s; control under the pointer: %s; button rect %s visible %s"%[str(row.clicked),row.hoveredAtClick,str(button.get_global_rect()),str(button.is_visible_in_tree())])
    for overlay in client.find_children("*","Control",true,false):
        if overlay.visible and overlay.mouse_filter == Control.MOUSE_FILTER_STOP and overlay.get_global_rect().has_point(button.get_global_rect().get_center()) and not overlay.is_ancestor_of(button) and overlay != button:
            _trace("  covering control: %s %s"%[str(overlay.get_path()),str(overlay.get_global_rect())])
    var saw_cast := false
    last_usec = Time.get_ticks_usec()
    var click_msec := Time.get_ticks_msec()
    var samples: Array = []
    var frames: Array = []
    var frame_ms: Array = []
    var stage_frame_ms := {}
    var seen_log := log_from
    var instance := ""
    var release_msec := -1
    var impact_shown_msec := -1
    var hud_changed_msec := -1
    var authority_changed_msec := -1
    var fly_msec := -1
    var typed_seen := false
    var flight := {"min":1.0,"max":0.0}
    var charge_follow := 0.0
    var impact_follow := 0.0
    var done_since := -1
    var limit := Time.get_ticks_msec()+11000
    var frame_index := 0
    last_usec = Time.get_ticks_usec()
    while Time.get_ticks_msec() < limit:
        await process_frame
        var now := Time.get_ticks_msec()
        var now_usec := Time.get_ticks_usec()
        var this_frame := (now_usec-last_usec)/1000.0
        last_usec = now_usec
        frame_ms.append(this_frame)
        var combat: Dictionary = client.state.combat
        var stage := ""
        if not row.has("commandLeftClient") and now-click_msec >= 500:
            row.commandLeftClient = sent_commands.any(func(body): return str(body.get("args",{}).get("abilityId","")) == str(spell.ability))
            row.statusAfterClick = client.status.text
        if _actor().get("cast") != null: saw_cast = true
        while seen_log < effects.chain_log.size():
            var entry: Dictionary = effects.chain_log[seen_log]
            seen_log += 1
            if int(entry.action) != int(spell.action) or str(entry.actor) != str(config.id): continue
            if instance.is_empty() and entry.stage in ["charge","release","impact"] and not ":dot:" in str(entry.instance): instance = str(entry.instance)
            if str(entry.instance) != instance: continue
            if not row.stages.has(entry.stage): row.stages[entry.stage] = entry
            stage = entry.stage
            stage_frame_ms[entry.stage] = this_frame
            if entry.stage == "release": release_msec = int(entry.msec)
            if entry.stage == "impact-shown": impact_shown_msec = int(entry.msec)
        var enemy := _enemy(target)
        if authority_changed_msec < 0 and not enemy.is_empty() and int(enemy.health) < hp_before: authority_changed_msec = now
        if hud_changed_msec < 0 and client.target_hud.hp_value.text != hud_before: hud_changed_msec = now
        if fly_msec < 0:
            for label in effects.fly_texts:
                # A typed presenter writes no chain log, so its number has no instance to match: the first number on the target counts.
                if str(label.get_meta("target_id")) == target and ((not instance.is_empty() and str(label.get_meta("instance")) == instance) or (typed_seen and instance.is_empty())):
                    fly_msec = now
                    row.amount = int(label.get_meta("amount"))
        var caster_node: Node3D = client.actors.get(config.id)
        var target_node: Node3D = client.encounter_view.entities.get(target)
        var cues: Array = []
        for cue in effects.effects:
            # Typed presenters also add nodes with no particle layers (the archer's arrow): they are not sampled here.
            if cue.get("layers") == null: continue
            # Rows still on an older typed presenter carry no action id: the caster's own cues are sampled instead.
            var typed: bool = not cue.has_meta("action_id") and str(cue.get_meta("actor_id","")) == str(config.id)
            if typed: typed_seen = true
            if int(cue.get_meta("action_id",0)) != int(spell.action) and not typed: continue
            # A row on an older typed presenter writes no chain log. Its first cue on the caster counts as the release,
            # but only for a row the shared chain does not present (otherwise another action's cue could be mistaken for it).
            if typed and not row.stages.has("release") and effects.generic_action(int(spell.action)).is_empty():
                row.stages["release"] = {"stage":"release","action":int(spell.action),"typedPresenter":true,"rendered":true,"layers":cue.layers.size(),"snapshotTick":int(combat.tick),"msec":now}
                release_msec = now
            var visible_layers := 0
            var cue_reach := 0.0
            var cue_widest := ""
            for layer in cue.layers:
                if layer.node.visible:
                    visible_layers += 1
                    var reach: float = layer.node.scale.x*(layer.node.mesh.get_aabb().size.length()*0.5 if layer.node.mesh != null else 0.5)
                    if reach > cue_reach:
                        cue_reach = reach
                        cue_widest = "%s#%d type %d scale %.2f"%[str(layer.get("path","")).get_file(),int(layer.get("particle_index",-1)),int(layer.particle.get("type",-1)),layer.node.scale.x]
                if cue.phase == "release" and layer.has("flight_keys") and layer.node.visible and is_instance_valid(target_node):
                    var start: Vector3 = caster_node.global_position+Vector3.UP*1.2
                    if layer.has("weapon_node") and is_instance_valid(layer.weapon_node): start = layer.weapon_node.to_global(layer.offset)
                    var path: Vector3 = cue.flight_goal_point-start
                    if path.length_squared() > 0.01:
                        var progress: float = (layer.node.global_position-start).dot(path)/path.length_squared()
                        flight.min = minf(flight.min,progress)
                        flight.max = maxf(flight.max,progress)
            if cue.phase in ["charge","release"] and is_instance_valid(caster_node):
                charge_follow = maxf(charge_follow,Vector2(cue.global_position.x-caster_node.global_position.x,cue.global_position.z-caster_node.global_position.z).length())
            # An area spell shows one impact per recipient; each must stay on its own recipient.
            if cue.phase in ["impact","hit"] and is_instance_valid(cue.tracked_actor):
                impact_follow = maxf(impact_follow,Vector2(cue.global_position.x-cue.tracked_actor.global_position.x,cue.global_position.z-cue.tracked_actor.global_position.z).length())
            cues.append({"typedPresenter":typed,"phase":cue.phase,"age":snappedf(cue.age,0.001),"layers":cue.layers.size(),"visible":visible_layers,"reachMeters":snappedf(cue_reach,0.01),"widest":cue_widest})
        samples.append({"ms":now-click_msec,"renderTick":snappedf(client.render_tick,0.01),"snapshotTick":int(combat.tick),
            "authorityHp":int(enemy.get("health",-1)),"hud":client.target_hud.hp_value.text,"cues":cues,"flyTexts":effects.fly_texts.size(),"frameMs":snappedf(this_frame,0.01)})
        var active := not cues.is_empty()
        if capture and not report.headless and (active or not effects.fly_texts.is_empty()) and frame_index%2 == 0 and frames.size() < 150:
            await RenderingServer.frame_post_draw
            var image: Image = root.get_texture().get_image()
            image.resize(960,600,Image.INTERPOLATE_BILINEAR)
            var file := "f%03d.jpg"%frames.size()
            image.save_jpg(folder.path_join(file),0.86)
            var phases := {}
            for cue in cues:
                if cue.visible > 0: phases[cue.phase] = true
            frames.append({"file":file,"sinceClickMs":now-click_msec,"sinceReleaseMs":now-release_msec if release_msec >= 0 else -1.0,
                "renderTick":snappedf(client.render_tick,0.01),"snapshotTick":int(combat.tick),"stage":"+".join(phases.keys()),
                "hud":client.target_hud.hp_value.text,"flyTexts":effects.fly_texts.size()})
            last_usec = Time.get_ticks_usec()
        frame_index += 1
        var chain_done: bool = release_msec >= 0 and not active and effects.impact_ledger.is_empty() and effects.fly_texts.is_empty()
        if chain_done and now-release_msec > 600:
            if done_since < 0: done_since = now
            if now-done_since > 250: break
        else: done_since = -1
    row.instance = instance
    row.samples = samples.size()
    if capture and not report.headless:
        FileAccess.open(folder.path_join("frames.json"),FileAccess.WRITE).store_string(JSON.stringify(frames,"  "))
        FileAccess.open(folder.path_join("samples.json"),FileAccess.WRITE).store_string(JSON.stringify(samples))
        row.frames = frames.size()
        row.frameFolder = folder
    # ---- assertions ----------------------------------------------------------------------------------
    var action: Dictionary = Library.action(int(spell.action))
    var ability: Dictionary = client.abilities.get(spell.ability,{})
    # A cast-time action can be made instant by a job state; the cast stage is required when a cast was observed.
    var has_cast := float(ability.get("gameplay",{}).get("castSeconds",0)) > 0 and (saw_cast or release_msec < 0)
    row.castObserved = saw_cast
    if not row.clicked: row.failures.append("click was not delivered")
    if has_cast and not row.stages.get("charge",{}).get("rendered",false): row.failures.append("cast effect did not render")
    if not row.stages.get("release",{}).get("rendered",false): row.failures.append("release effect did not render")
    # Impact, number and withheld health apply to actions that damaged the selected target.
    var damaging: bool = row.has("amount") or (authority_changed_msec >= 0 and release_msec >= 0 and authority_changed_msec >= release_msec-60)
    row.damagedTarget = damaging
    var typed_release: bool = row.stages.get("release",{}).get("typedPresenter",false)
    row.typedPresenter = typed_release
    # The target effect lives in the action's hit timeline (stage "hit") or in an impact stage. An action whose hit timeline
    # carries no effect (GLA 21: normal_hit, release-timeline effects only) has no target effect to expect.
    var hit_calls = action.get("visualCalls",{}).get("hit",[])
    var target_effect_expected: bool = hit_calls is Array and not hit_calls.is_empty()
    row.targetEffectExpected = target_effect_expected
    var target_effect_rendered: bool = row.stages.get("impact",{}).get("rendered",false) or row.stages.get("hit",{}).get("rendered",false)
    if damaging and not typed_release and target_effect_expected and not target_effect_rendered: row.failures.append("target impact effect did not render")
    var expected_ms := float(action.get("impactFrame",0))*1000.0/30.0
    row.timing = {"impactFrame":int(action.get("impactFrame",0)),"impactSource":action.get("impactSource",""),"expectedMs":snappedf(expected_ms,0.1)}
    if release_msec >= 0:
        # The release event may be a tick or two old when its snapshot arrives; the chain compensates by age.
        var release_tick := int(row.stages.release.snapshotTick)
        row.timing.releaseSnapshotTick = release_tick
        row.timing.authorityHpAfterReleaseMs = authority_changed_msec-release_msec if authority_changed_msec >= 0 else null
        row.timing.hudHpAfterReleaseMs = hud_changed_msec-release_msec if hud_changed_msec >= 0 else null
        row.timing.numberAfterReleaseMs = fly_msec-release_msec if fly_msec >= 0 else null
        row.timing.impactShownAfterReleaseMs = impact_shown_msec-release_msec if impact_shown_msec >= 0 else null
        if not damaging: pass
        elif fly_msec < 0: row.failures.append("no damage number appeared")
        elif typed_release: pass     # the older presenter has its own timing; only the number is required
        elif absf(float(fly_msec-release_msec)-expected_ms) > TOLERANCE_MS: row.failures.append("damage number %d ms after release, expected %.0f"%[fly_msec-release_msec,expected_ms])
        # Between release and impact the HUD must show the authority's health plus this cast's own amount.
        var held_from := -1
        var held_to := -1
        for sample in samples:
            var shown := int(str(sample.hud).get_slice(" / ",0))
            if sample.ms+click_msec >= release_msec-40 and row.has("amount") or held_from >= 0:
                if shown-int(sample.authorityHp) == int(row.get("amount",-999999)):
                    if held_from < 0: held_from = sample.ms+click_msec
                    held_to = sample.ms+click_msec
        row.timing.hudWithheldMs = held_to-held_from if held_from >= 0 else null
        row.timing.hudWithheldUntilAfterReleaseMs = held_to-release_msec if held_from >= 0 else null
        if expected_ms > 40.0 and damaging and not typed_release:
            if held_from < 0: row.failures.append("HP display did not wait for the impact")
            elif absf(float(held_to-release_msec)-expected_ms) > TOLERANCE_MS: row.failures.append("HP display dropped %d ms after release, expected %.0f"%[held_to-release_msec,expected_ms])
    else:
        # Ask the authority directly with the same command to learn why nothing was released.
        var args: Dictionary = client._manual_ability_args(spell.ability)
        var me_now := _actor()
        row.actorState = {}
        for field in ["level","mana","health","element","elementStacks","astralFire","umbralIce","polyglot","umbralHearts","enochian","resources","statuses","cast","nextCastAt","jobId"]:
            if me_now.has(field): row.actorState[field] = me_now[field]
        row.statusText = client.status.text
        if args.is_empty(): row.probe = {"clientGate":"needs an ally target and none is selected"}
        else:
            var reply = await client.api.request("/api/command",{"requestId":client.api.operation_id(),"characterId":client.character_id,"kind":"ability","args":args})
            row.probe = {"accepted":reply.get("accepted"),"reason":reply.get("reason"),"detail":reply.get("detail")} if reply is Dictionary else {"error":client.api.last_error}
        row.failures.append("not exercised: no release for this click; probe %s"%JSON.stringify(row.probe))
    if not action.get("flightArrivals",[]).is_empty():
        row.flight = flight
        if flight.min > 0.35 or flight.max < 0.9: row.failures.append("projectile did not travel caster to target (%.2f..%.2f)"%[flight.min,flight.max])
    row.follow = {"casterMeters":snappedf(charge_follow,0.001),"targetMeters":snappedf(impact_follow,0.001)}
    row.casterEffectOffsetMeters = snappedf(charge_follow,0.01)
    # A melee swing is drawn in front of the caster by design (weapon-relative); with --approach the offset is recorded, not failed.
    if charge_follow > 0.05 and float(config.get("approach",0.0)) <= 0.0: row.failures.append("caster effect left the caster by %.2f m"%charge_follow)
    if impact_follow > 0.05: row.failures.append("impact effect left the target by %.2f m"%impact_follow)
    var sounds := {}
    for name in effects.weapon_voices:
        if not str(name).begins_with("actions."): continue
        var diag: Dictionary = effects.weapon_voices[name].diagnostics()
        for played in diag.history:
            if str(played.get("release_id","")).begins_with(instance+":"):
                var phase_key := str(played.release_id).trim_prefix(instance+":").get_slice(":",0)
                if not sounds.has(phase_key): sounds[phase_key] = []
                sounds[phase_key].append({"scd":played.native_path,"entry":played.get("source_index",-1),"nativeFrame":played.native_frame,"voice":name})
        for missed in diag.skip_history:
            if str(missed.get("release_id","")).begins_with(instance+":"): row.failures.append("sound skipped: %s %s"%[missed.reason,missed.get("native_path","")])
    row.sounds = sounds
    var typed_row: bool = row.stages.get("release",{}).get("typedPresenter",false)
    if typed_row:
        # An older presenter plays its sounds on its own voices; count them instead of asserting the shared chain's voices.
        var typed_sounds := {}
        for name in effects.weapon_voices:
            var played_now: int = effects.weapon_voices[name].diagnostics().played_sounds-int(voices_before.get(name,0))
            if played_now > 0: typed_sounds[str(name)] = played_now
        row.typedVoicesPlayed = typed_sounds
        if typed_sounds.is_empty(): row.failures.append("older presenter played no sound")
    var audio: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(effects.action_audio_manifest)).bindings
    for key in ["charge","release","impact","hit"]:
        var bound: Array = audio.get("%d.%s"%[int(spell.action),key],{}).get("release",{}).get("events",[])
        if key == "charge" and not row.stages.has("charge"): continue   # instant action: no cast stage
        if not typed_row and not bound.is_empty() and not sounds.has(key): row.failures.append("source %s sound did not play"%key)
    if not effects.effects.is_empty() or not effects.impact_ledger.is_empty():
        # A source effect may legitimately outlast the observation; it fails only past its own source length.
        row.alive = []
        var overdue: bool = not effects.impact_ledger.is_empty()
        for cue in effects.effects:
            # Typed presenter nodes (ConjurerSpell for Umbral Soul, found in k11-us4) have none of these properties: they are read with get().
            if cue.get("lifetime") == null:
                row.alive.append({"typedNode":str(cue.get_script().resource_path) if cue.get_script() != null else str(cue)})
                continue
            row.alive.append({"element":cue.element,"phase":cue.phase,"age":cue.age,"lifetime":cue.lifetime,"held":cue.held})
            if cue.held or cue.age > cue.lifetime+0.25: overdue = true
        if overdue: row.failures.append("effects outlived their source length")
    var busy := frame_ms.slice(1)
    row.frameMs = {"median":snappedf(_median(busy),0.01),"max":snappedf(busy.max() if not busy.is_empty() else 0.0,0.01),"atStage":stage_frame_ms,"count":busy.size()}
    for failure in row.failures: report.failures.append("%s/%s: %s"%[spell.ability,camera,failure])
    return row

# A cast that ends without completing must remove its effect and produce no release or impact.
# The authority is not asked to cancel here: the snapshot the client receives is edited so the cast
# disappears and a cast-cancelled event with the same instance arrives, which is what any interruption sends.
func cancel_case() -> void:
    var effects = client.spell_effects
    var spell: Dictionary = {}
    for candidate in config.spells:
        if float(client.abilities.get(candidate.ability,{}).get("gameplay",{}).get("castSeconds",0)) > 0: spell = candidate
    if spell.is_empty(): return
    var row := {"ability":spell.ability,"case":"cancel-on-interrupt","synthetic":"cast-cancelled event injected into the received snapshot","failures":[]}
    var limit := Time.get_ticks_msec()+12000
    var button: Button = null
    while Time.get_ticks_msec() < limit:
        await process_frame
        button = client.job_hud.manual_buttons.get(spell.ability)
        var me := _actor()
        if is_instance_valid(button) and not button.disabled and me.get("cast") == null and int(me.get("nextCastAt",0)) <= int(client.state.combat.tick) and effects.effects.is_empty(): break
    var log_from: int = effects.chain_log.size()
    await Click.click(client,button)
    var instance := ""
    limit = Time.get_ticks_msec()+3000
    while Time.get_ticks_msec() < limit and instance.is_empty():
        await process_frame
        var cast = _actor().get("cast")
        if cast is Dictionary and effects.charges.has(str(cast.instanceId)): instance = str(cast.instanceId)
    if instance.is_empty():
        row.failures.append("cast effect never started")
    else:
        for n in 12: await process_frame
        row.chargeAliveBefore = effects.charges.has(instance)
        # Stop taking authority state, then hand the client the same snapshot without the cast.
        client.stream.state_received.disconnect(client._on_stream_state)
        client.polling = true
        var edited: Dictionary = client.state.duplicate(true)
        for actor in edited.combat.actors:
            if actor.id == config.id: actor.cast = null
        var last_sequence := 0
        for event in edited.combat.events: last_sequence = maxi(last_sequence,int(event.sequence))
        edited.combat.events.append({"sequence":last_sequence+1,"tick":int(edited.combat.tick),"kind":"cast-cancelled","actorId":config.id,
            "targetId":config.target,"abilityId":spell.ability,"amount":0,"sourceActionId":int(spell.action),"instanceId":instance,"detail":"check"})
        client.state = edited
        client._refresh()
        for n in 8: await process_frame
        row.chargeAliveAfter = effects.charges.has(instance)
        var leftovers := 0
        for cue in effects.effects:
            if int(cue.get_meta("action_id",0)) == int(spell.action): leftovers += 1
        row.effectsAfter = leftovers
        var produced := []
        for index in range(log_from,effects.chain_log.size()):
            if str(effects.chain_log[index].instance) == instance: produced.append(effects.chain_log[index].stage)
        row.stagesProduced = produced
        if not row.chargeAliveBefore: row.failures.append("cast effect was not alive before the interruption")
        if row.chargeAliveAfter or leftovers > 0: row.failures.append("cast effect survived the interruption")
        if "release" in produced or "impact" in produced: row.failures.append("an interrupted cast produced a release")
        client.stream.state_received.connect(client._on_stream_state)
        client.polling = false
    report.cancel = row
    for failure in row.failures: report.failures.append("cancel: "+failure)
