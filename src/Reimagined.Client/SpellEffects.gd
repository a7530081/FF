extends Node3D

signal phase_visible(element: String, phase: String, actor_id: String)

const Conjurer = preload("ConjurerSpell.gd")
const Marauder = preload("MarauderSkill.gd")
const Archer = preload("ArcherSkill.gd")
const TimelineVisual=preload("NativeTimelineVisual.gd")
const Presentation = preload("ActionPresentation.gd")
const Arrow = preload("ArcherArrow.gd")
const LeyRelease = preload("LeyLinesRelease.gd")
const LeyField = preload("LeyLinesField.gd")
const SourceAudio = preload("NativeEnemyAudio.gd")
const ActionLibrary = preload("NativeActionLibrary.gd")
const TICKS_PER_SECOND = 60.0
const MAX_EFFECTS = 72
const POISON_ATTACKS = ["acid-mist","tail-poison-circle","pod-poison-burst"]
const TEXTURE_FILES = {
    "glow": ["5dc061c1ff10-glow601_c.png", true],
    "fire": ["86e5b39f0953-fire_s001c_h.png", false],
    "ice": ["d7e3ea13746f-ice_s001a_h.png", false],
    "thunder": ["0aa592d9d698-elct004_c.png", false],
    "smoke": ["3081f1e2514c-smoke_s001c_h.png", false],
    "spark": ["ba442f48b120-kira_f02m.png", false],
}

var timeline_libraries: Dictionary = {}
var timeline_audio: Dictionary = {}
var textures: Dictionary = {}
var conjurer_sources: Dictionary = {}
var marauder_sources: Dictionary = {}
var archer_sources: Dictionary = {}
var polyglot_sources: Dictionary={}
var fire_sources: Dictionary={}
var fire_audio_manifest: String
var overpower_sources: Dictionary={}
var ballad_sources: Dictionary={}
var ballad_audio_manifest: String
var overpower_audio_manifest: String
var polyglot_audio_manifest: String
var archer_audio_manifest: String
var ley_sources: Dictionary = {}
var acid_sources: Dictionary = {}
var ley_fields: Dictionary = {}
var ley_audio_manifest=""
var weapon_audio_manifest = ""
var weapon_audio_test = false
var weapon_voices: Dictionary = {}
var weapon_audio_history: Array = []
var texture_evidence: Dictionary = {}
var missing_textures: Array[String] = []
var charges: Dictionary = {}
var effects: Array[Node3D] = []
var phase_counts: Dictionary = {}
var quad = QuadMesh.new()
var shard = CylinderMesh.new()
# Shared data-driven chain (Action -> TMB -> AVFX/SCD). See docs/skill-vfx-reference.md.
signal impact_landed(target_id: String, amount: int, action_id: int)
var generic_all := false
var charge_attempts: Dictionary = {}
var release_marks: Dictionary = {}     # cast instance -> {tick, frames, action}
var completed_casts: Dictionary = {}   # cast instances that completed (periodic damage instances never do)
var impact_ledger: Dictionary = {}     # damage event sequence -> withheld amount until the source impact frame
var defeat_shift: Dictionary = {}      # enemy id -> ticks its defeat is presented later
var ledger_seen := 0
var last_rows: Dictionary = {}
var target_stage_done: Dictionary = {}
var fly_texts: Array = []
var chain_log: Array = []
var dropped_effects: Dictionary = {}
var skipped_particles: Dictionary = {}
var hit_reactions: Dictionary = {}   # outcome|rig -> count; "clip-not-converted" is a recorded source gap
const HitReaction = preload("MonsterHitReaction.gd")
var anchor_fallbacks: Dictionary = {}
var prefetched_loadouts: Dictionary = {}
var enemy_actions_prefetched := false
var action_audio_manifest := ""

func configure(project_root: String) -> void:
    conjurer_sources = Conjurer.load_library(project_root,"conjurer")
    marauder_sources = Marauder.load_library(project_root,"marauder")
    archer_sources=Archer.load_library(project_root,"archer")
    for binding in Presentation.ACTIONS.values():
        var library: String=binding.library
        if timeline_libraries.has(library): continue
        timeline_libraries[library]=TimelineVisual.load_library(project_root,library)
        timeline_audio[library]=project_root.path_join("state/conversion-cache/vfx").path_join(library).path_join("audio-bindings.json")
    fire_sources=timeline_libraries.fire
    overpower_sources=timeline_libraries.overpower
    ballad_sources=timeline_libraries.ballad
    polyglot_sources=timeline_libraries.polyglot
    fire_audio_manifest=timeline_audio.fire
    overpower_audio_manifest=timeline_audio.overpower
    polyglot_audio_manifest=timeline_audio.polyglot
    ballad_audio_manifest=timeline_audio.ballad
    archer_audio_manifest=project_root+"/state/conversion-cache/vfx/archer/audio-bindings.json"
    ActionLibrary.configure(project_root)
    action_audio_manifest=project_root.path_join(ActionLibrary.FOLDER).path_join("audio-bindings.json")
    generic_all="--generic-actions" in OS.get_cmdline_user_args()
    Arrow.configure(project_root)
    ley_sources=LeyRelease.load_library(project_root,"ley-lines")
    acid_sources=preload("AcidMist.gd").load_library(project_root,"acid-mist")
    ley_audio_manifest=project_root+"/state/conversion-cache/vfx/ley-lines/audio-bindings.json"
    weapon_audio_manifest = project_root+"/state/conversion-cache/vfx/marauder/audio-bindings.json"
    var args = OS.get_cmdline_user_args()
    weapon_audio_test = "--integration" in args or "--full-run" in args or "--origins" in args or "--weapon-check" in args
    quad.size = Vector2.ONE
    shard.top_radius = 0.045
    shard.bottom_radius = 0.5
    shard.height = 1.0
    shard.radial_segments = 4
    shard.rings = 0
    for key in TEXTURE_FILES:
        var source: Array = TEXTURE_FILES[key]
        var path = project_root + "/state/conversion-cache/vfx/textures/" + str(source[0])
        var image = Image.load_from_file(path) if FileAccess.file_exists(path) else null
        if image == null or image.is_empty():
            missing_textures.append(source[0])
            continue
        textures[key] = {"texture": ImageTexture.create_from_image(image), "mask": source[1]}
        texture_evidence[key] = {"file":source[0], "sha256":FileAccess.get_sha256(path), "alphaMask":source[1]}
func sync_casts(snapshots: Array, actor_nodes: Dictionary, catalog: Dictionary, tick: int) -> void:
    var active: Dictionary = {}
    for actor in snapshots:
        var cast = actor.get("cast")
        if not cast is Dictionary or not actor_nodes.has(actor.id): continue
        var source_id=int(cast.get("sourceActionId",0))
        var shared: Dictionary=generic_action(source_id)
        if not shared.is_empty():
            var cast_key=str(cast.instanceId)
            active[cast_key]=true
            if not charges.has(cast_key) and not charge_attempts.has(cast_key):
                charge_attempts[cast_key]=true
                var caster: Node3D=actor_nodes[actor.id]
                var started=maxf(0.0,(tick-float(cast.startedAt))/TICKS_PER_SECOND)
                var charge_cue=_generic_visual(source_id,shared,"charge","charge",false,caster,caster.position,Vector3.UP*1.2,str(actor.id),started,{})
                if charge_cue!=null:
                    charge_cue.held=true
                    charges[cast_key]=charge_cue
                _log_stage("charge",source_id,cast_key,str(actor.id),"",tick,charge_cue)
                # The cast sound is named by the cast effect's own emitter (AVFX SdNm/SdNo).
                _weapon_sound("actions.charge."+str(actor.id),"%d.charge"%source_id,cast_key+":charge",caster.position,started,action_audio_manifest)
            continue
        if Presentation.ACTIONS.get(source_id,{}).get("charge",false):
            var key=str(cast.instanceId)
            active[key]=true
            if not charges.has(key):
                var owner: Node3D=actor_nodes[actor.id]
                var age=maxf(0.0,(tick-float(cast.startedAt))/TICKS_PER_SECOND)
                var cue=_timeline_visual(source_id,"charge","charge",false,owner,owner.position,Vector3.UP*1.2,str(actor.id),age)
                if cue!=null: charges[key]=cue
            continue
        var element = _element(catalog,str(cast.abilityId),source_id)
        if element.is_empty(): continue
        var id = str(cast.instanceId)
        var duration = (float(cast.completesAt) - float(cast.startedAt)) / TICKS_PER_SECOND
        if duration <= 0.0: continue
        active[id] = true
        var age = maxf(0.0,(tick - float(cast.startedAt)) / TICKS_PER_SECOND)
        if charges.has(id):
            charges[id].age = maxf(charges[id].age, age)
        else:
            var actor_node: Node3D = actor_nodes[actor.id]
            var cue = _spawn("charge", element, str(actor.id), actor_node.position,
                Vector3.ZERO, duration, minf(age, duration), actor_node)
            if cue != null: charges[id] = cue
    for id in charges.keys():
        if not active.has(id): _end_charge(id)
    for id in charge_attempts.keys():
        if not active.has(id): charge_attempts.erase(id)
    _prefetch_loadouts(snapshots,catalog)

func sync_fields(snapshots: Array,tick: int,height_at: Callable) -> void:
    var active={}
    for actor in snapshots:
        if not actor.get("leyLinesPosition") is Dictionary or actor.get("leyLinesStartedAt")==null or int(actor.leyLinesUntil)<=tick: continue
        var id=str(actor.id)
        active[id]=true
        if not ley_fields.has(id):
            var field=LeyField.new()
            if not field.configure(ley_sources):
                field.free()
                continue
            add_child(field)
            ley_fields[id]=field
        ley_fields[id].sync(actor,tick,height_at)
    for id in ley_fields.keys():
        if not active.has(id):
            ley_fields[id].hide()
            ley_fields[id].queue_free()
            ley_fields.erase(id)

func present_event(event: Dictionary, catalog: Dictionary, actor_nodes: Dictionary, tick: int, enemy_nodes: Dictionary={}) -> void:
    var kind = str(event.get("kind", ""))
    chain_actors=actor_nodes
    chain_enemies=enemy_nodes
    if kind=="enemy-hit" and int(event.get("amount",0))>0: _fly_text(event,actor_nodes,enemy_nodes)
    if kind in ["enemy-telegraph","enemy-hit","enemy-attack-resolved"] and event.get("abilityId")!="acid-mist":
        # Encounter attacks whose Action row is known use the same shared chain as player actions.
        var enemy_row=ActionLibrary.enemy_action(str(event.get("abilityId","")),str(event.get("presentationId","")) if event.get("presentationId")!=null else "")
        if enemy_row>0 and (generic_all or not Presentation.ACTIONS.has(enemy_row)):
            _present_generic(event,enemy_row,ActionLibrary.action(enemy_row),enemy_nodes,actor_nodes,tick)
            return
    if kind == "enemy-attack-resolved":
        _present_enemy(event,tick,enemy_nodes)
        return
    var source_id = int(event.get("sourceActionId",0))
    if kind in ["damage","healed"] and int(event.get("amount",0))>0 and not impact_ledger.has(int(event.get("sequence",-1))):
        _fly_text(event,actor_nodes,enemy_nodes)
    var shared: Dictionary=generic_action(source_id)
    if not shared.is_empty() and kind in ["cast-completed","utility-used","damage","healed"]:
        _present_generic(event,source_id,shared,actor_nodes,enemy_nodes,tick)
        return
    if Presentation.ACTIONS.has(source_id) and kind!="cast-cancelled":
        if Presentation.ACTIONS[source_id].has(kind):
            _present_timeline_action(event,source_id,actor_nodes,enemy_nodes,tick)
        return
    if kind in ["cast-completed","damage","utility-used"]:
        if Archer.ACTIONS.has(source_id):
            if kind!="damage": _present_archer(event,source_id,actor_nodes,enemy_nodes,tick)
            return
        if kind=="utility-used" and source_id==3573:
            _present_ley_lines(event,actor_nodes,tick)
            return
        var skill = Marauder.IDS.find_key(source_id)
        if skill != null:
            _present_marauder(str(skill),event,actor_nodes,tick)
            return
    if kind not in ["cast-completed", "damage", "healed", "cast-cancelled"]: return
    var id = str(event.get("instanceId", ""))
    if kind == "cast-cancelled":
        _end_charge(id)
        # An interrupted cast also silences its cast sound.
        var cast_voice=weapon_voices.get("actions.charge."+str(event.get("actorId","")))
        if cast_voice!=null: cast_voice.clear_pending()
        return
    var element = _element(catalog, str(event.get("abilityId", "")),source_id)
    if element.is_empty() or event.get("resolvesAt") == null: return
    var start_data = event.get("origin")
    var end_data = event.get("targetPosition")
    if not start_data is Dictionary or not end_data is Dictionary: return
    var age = maxf(0.0,(tick - float(event.tick)) / TICKS_PER_SECOND)
    var start = Vector3(start_data.x,1.26,start_data.z)
    var end = Vector3(end_data.x,1.18,end_data.z)
    if Conjurer.SOURCE_IDS.has(element):
        var actor_id = str(event.get("actorId",""))
        if kind == "cast-completed":
            _end_charge(id)
            if age < 0.42: _spawn("release",element,actor_id,start,end,0.42,age,actor_nodes.get(actor_id))
        elif kind == "healed" or (kind == "damage" and float(event.get("amount",0)) > 0):
            # Source TMB calls a distinct effect at the target. Healing follows
            # the receiving character even when it moves after the cast lands.
            var healing = kind == "healed"
            var duration = 1.4 if healing else 0.82
            if age < duration:
                var recipient = actor_nodes.get(str(event.get("targetId",""))) if healing else null
                _spawn("impact",element,actor_id,start,end,duration,age,recipient)
        return
func _timeline_visual(id: int,source_phase: String,phase: String,at_target: bool,actor: Node3D,pos: Vector3,
        offset: Vector3,actor_id: String,age: float) -> Node3D:
    var binding: Dictionary=Presentation.ACTIONS[id]
    var sources: Dictionary=timeline_libraries[binding.library]
    var action: Dictionary=sources.get("actions",{}).get(str(id),{})
    var calls: Array=action.get("visualCalls",{}).get(source_phase,[])
    if calls.is_empty() or effects.size()>=MAX_EFFECTS:return null
    var cue=TimelineVisual.new()
    cue.element=binding.element
    cue.phase=phase
    if not cue.prepare_calls(sources,calls,at_target,quad,binding.get("strict",false)) or age-cue.first_frame/30.0>=cue.lifetime:
        cue.free()
        return null
    cue.bind_actor(actor,sources)
    cue.anchor=offset
    cue.position=pos
    cue.age=age-cue.first_frame/30.0
    cue.visible=cue.age>=0
    cue.set_meta("actor_id",actor_id)
    cue.set_meta("timeline_phase",source_phase)
    add_child(cue)
    if cue.visible:cue.draw_frame()
    effects.append(cue)
    return cue

func _present_timeline_action(event: Dictionary,id: int,actors: Dictionary,enemies: Dictionary,tick: int) -> void:
    var caster=actors.get(event.actorId)
    if not is_instance_valid(caster):return
    var age=maxf(0.0,(tick-float(event.tick))/TICKS_PER_SECOND)
    if age>5:return
    var target=enemies.get(event.targetId)
    var hit=event.get("targetPosition")
    var point: Vector3=target.position if is_instance_valid(target) else Vector3(hit.x,caster.position.y,hit.z) if hit is Dictionary else caster.position
    var offset=Vector3.UP*.85
    if is_instance_valid(target):
        offset=Vector3.UP*float(target.get_meta("target_height",1.5))*.5
        var side: Vector3=caster.position-target.position
        side.y=0
        offset+=side.normalized()*float(target.get_meta("target_radius",.5))
    var owner=str(event.actorId)
    var instance=str(event.instanceId)
    var binding: Dictionary=Presentation.ACTIONS[id]
    if event.kind=="cast-completed": _end_charge(instance)
    if event.kind=="damage" and event.get("amount",0)<=0: return
    for stage in binding.get(event.kind,[]):
        var anchor=caster
        var position_in_world: Vector3=caster.position
        var attachment=Vector3.UP*1.2
        var voice=str(binding.library)+"."+owner
        if stage.anchor=="enemy":
            anchor=target
            position_in_world=point
            attachment=offset
            voice=str(binding.library)+".hit."+str(event.targetId)
        elif stage.anchor=="ally":
            anchor=actors.get(event.targetId)
            if not is_instance_valid(anchor): continue
            position_in_world=anchor.position
            voice=str(binding.library)+".ally."+str(event.targetId)
        if stage.has("voice"): voice=str(stage.voice)+"."+str(event.targetId)
        if stage.has("sound"):
            var manifest: String=timeline_audio[binding.library]
            _weapon_sound(voice,"%d.%s"%[id,stage.sound],instance,position_in_world,age,manifest)
        var cue=_timeline_visual(id,stage.source,stage.phase,stage.anchor!="caster",anchor,position_in_world,attachment,owner,age)
        if cue!=null and stage.get("flight",false):
            cue.flight_goal=target
            cue.flight_goal_point=point

func _present_archer(event: Dictionary,id: int,actor_nodes: Dictionary,enemy_nodes: Dictionary,tick: int) -> void:
    var age=maxf(0,(tick-float(event.tick))/TICKS_PER_SECOND)
    var caster=actor_nodes.get(event.actorId)
    if age>4 or not is_instance_valid(caster): return
    var target_node=enemy_nodes.get(event.targetId)
    var hit_offset=Vector3.UP*(float(target_node.get_meta("target_height",1.5))*.56 if is_instance_valid(target_node) else .85)
    if is_instance_valid(target_node):
        var incoming=caster.position-target_node.position
        incoming.y=0
        # The AVFX target binder is DamageCircle. Resolve the contact point
        # on the bow-facing side of the model's measured targeting cylinder.
        hit_offset+=incoming.normalized()*float(target_node.get_meta("target_radius",.5))
    var windows=caster.get_meta("native_asset_manifest",{}).get("nocked_arrow_windows",{}).get(str(id),[])
    var library=ballad_sources if id==110 else archer_sources
    var audio_manifest=ballad_audio_manifest if id==110 else archer_audio_manifest
    if id==110: windows=library.get("nockedArrowWindows",{}).get(str(id),[])
    for window in windows:
        var flight_age=age-float(window[0])/30.0
        var flight_duration=float(window[1])/30.0
        if library.get("arrowImpactFrame",{}).has(str(id)):
            flight_duration=float(library.arrowImpactFrame[str(id)]-window[0])/30.0
        var loc=event.get("targetPosition")
        if Arrow.mesh==null or not loc is Dictionary or flight_age>=flight_duration or effects.size()>=MAX_EFFECTS: continue
        var arrow=Arrow.new()
        arrow.lifetime=flight_duration
        arrow.age=flight_age
        arrow.element=Archer.ACTIONS[id]
        arrow.source=caster
        arrow.target=target_node
        arrow.target_offset=hit_offset
        arrow.start=caster.position+Vector3.UP*1.2
        arrow.end=Vector3(loc.x,caster.position.y,loc.z)+hit_offset
        arrow.set_meta("actor_id",str(event.actorId))
        arrow.visible=flight_age>=0
        add_child(arrow)
        if arrow.visible: arrow.draw_frame()
        effects.append(arrow)
    for target in [false,true]:
        if target and id==101: continue
        var actor=enemy_nodes.get(event.targetId) if target else caster
        var loc=event.get("targetPosition" if target else "origin")
        if not is_instance_valid(actor) and not loc is Dictionary: continue
        var pos: Vector3=actor.position if is_instance_valid(actor) else Vector3(loc.x,caster.position.y,loc.z)
        var offset=hit_offset if target else Vector3.UP*1.2
        var phase="impact" if target else "release"
        var sound_family="bloodletter" if id==110 else "archer"
        _weapon_sound("%s.%s.%s"%[sound_family,event.actorId,phase],"%d.%s"%[id,phase],str(event.instanceId)+phase,pos,age,audio_manifest)
        if effects.size()>=MAX_EFFECTS: continue
        var cue=Archer.new()
        if not cue.prepare(library,id,target,quad):
            cue.free()
            continue
        cue.age=age-cue.first_frame/30.0
        if cue.age>=cue.lifetime:
            cue.free()
            continue
        cue.bind_actor(actor,library)
        cue.anchor=offset
        cue.position=pos
        cue.visible=cue.age>=0
        cue.set_meta("actor_id",str(event.actorId))
        add_child(cue)
        cue.draw_frame()
        effects.append(cue)

func _present_marauder(skill: String, event: Dictionary, actor_nodes: Dictionary, tick: int) -> void:
    var origin = event.get("origin")
    if not origin is Dictionary or event.get("resolvesAt") == null: return
    var start = Vector3(origin.x,1.16,origin.z)
    var target = event.get("targetPosition")
    var end = Vector3(target.x,1.16,target.z) if target is Dictionary else start
    var kind = str(event.kind)
    var actor_id = str(event.actorId)
    var actor = actor_nodes.get(actor_id)
    var age = maxf(0.0,(tick-float(event.tick))/TICKS_PER_SECOND)
    var visual_phase = "release" if kind == "cast-completed" else "impact"
    var audio_phase = "impact" if kind == "damage" else "release"
    var listener_id = str(event.targetId) if kind == "damage" else actor_id
    _weapon_sound(listener_id, str(Marauder.IDS[skill])+"."+audio_phase, str(event.get("instanceId",""))+":"+audio_phase,
        end if kind == "damage" else start,age)
    var phases = ["windup","release"] if skill=="tomahawk" and visual_phase=="release" else [visual_phase]
    for phase in phases:
        var source = Marauder.lookup(marauder_sources,skill,phase)
        if source.is_empty(): continue
        var local_age = age-float(source.frame)/30.0
        var duration = 0.78 if phase=="impact" else 0.42
        if skill=="tomahawk" and phase=="release":
            var hit = Marauder.lookup(marauder_sources,skill,"impact")
            var target_frame = float(hit.get("frame",float(source.frame)+7))
            duration = maxf(0.1,(target_frame-float(source.frame))/30.0)
        if local_age >= duration: continue
        var follow = actor if kind == "utility-used" or phase != "impact" else null
        _spawn(phase,skill,actor_id,start,end,duration,local_age,follow)

func _present_ley_lines(event: Dictionary,actor_nodes: Dictionary,tick: int) -> void:
    var id=str(event.actorId)
    var caster=actor_nodes.get(id)
    if not is_instance_valid(caster): return
    var age=maxf(0,(tick-float(event.tick))/TICKS_PER_SECOND)
    if age>2.0: return
    _weapon_sound("ley-lines."+id,"3573.release",str(event.instanceId),caster.position,age,ley_audio_manifest)
    if effects.size()>=MAX_EFFECTS: return
    var cue=LeyRelease.new()
    if not cue.prepare(ley_sources,quad) or age>=cue.lifetime:
        cue.free()
        return
    cue.tracked_actor=caster
    cue.set_meta("actor_id",id)
    cue.age=age
    add_child(cue)
    cue.draw_frame()
    effects.append(cue)

# ---- Shared data-driven chain -------------------------------------------------------------------------

# Action rows presented from the shared library. Rows with an earlier typed binding keep it unless the
# client runs with --generic-actions (used to compare both paths) or the binding names the row "generic".
func generic_action(source_id: int) -> Dictionary:
    if source_id<=0 or not ActionLibrary.ready(): return {}
    if not generic_all:
        if Presentation.ACTIONS.has(source_id) and not Presentation.ACTIONS[source_id].get("generic",false): return {}
        # Moved to the shared chain after a rendered A/B (docs/skill-vfx-reference.md): Bloodletter 110 and Cure II 135.
        # Every other row of these presenters stays on its older presenter until it has its own A/B.
        if (Archer.ACTIONS.has(source_id) and source_id!=110) or source_id==3573 or Marauder.IDS.find_key(source_id)!=null: return {}
        if Conjurer.SOURCE_IDS.find_key(str(source_id))!=null and source_id!=135: return {}
    return ActionLibrary.action(source_id)

# Release take named by the Action's own timeline. When the packed player scene lacks that take, the weapon
# family's base release take is played instead and the substitution is recorded for the coverage report.
const FIRST_RELEASE_CLIPS = {141:"cast_release",142:"cast_release_blizzard",144:"cast_release_thunder"}
var clip_substitutions: Dictionary = {}
var release_takes: Dictionary = {}     # Action row -> release-library clip played (evidence)
func release_clip(source_id: int,node: Node3D) -> String:
    var action: Dictionary=ActionLibrary.action(source_id)
    if action.is_empty(): return str(FIRST_RELEASE_CLIPS.get(source_id,""))
    if not node.has_meta("animation_player_path"): return ""
    var player=node.get_node(node.get_meta("animation_player_path")) as AnimationPlayer
    for cue in action.get("motion",{}).get("release",[]):
        if int(cue.actorIndex)!=0: continue
        var clip=ActionLibrary.clip_for(str(cue.clip),player)
        if not clip.is_empty(): return clip
        clip=ActionLibrary.release_clip(source_id,str(cue.clip),player,node)
        if not clip.is_empty():
            release_takes[str(source_id)]=clip
            return clip
        if str(cue.clip).begins_with("cbbm_mgc_") and player.has_animation("cast_release") and player.has_animation("cast_loop"):
            clip_substitutions[str(cue.clip)]="cast_release"
            return "cast_release"
        clip_substitutions[str(cue.clip)]=""
    return ""

func _action_label(id: int) -> String:
    var owners: Dictionary=ActionLibrary.data.get("owners",{}).get(str(id),{})
    for row in owners.get("abilities",[]): return str(row.ability)
    for row in owners.get("enemyAttacks",[]): return str(row.attack)
    return "action.%d"%id

func _log_stage(stage: String,id: int,instance: String,actor_id: String,target_id: String,tick: int,cue: Node3D,extra: Dictionary={}) -> void:
    var row={"stage":stage,"action":id,"instance":instance,"actor":actor_id,"target":target_id,"snapshotTick":tick,
        "msec":Time.get_ticks_msec(),"rendered":cue!=null,"layers":cue.layers.size() if cue!=null else 0}
    if cue!=null:
        row.firstFrame=cue.first_frame
        row.buildUsec=int(cue.get_meta("build_usec",0))
        row.skipped=cue.skipped.size()
        if not cue.shape_counts.is_empty(): row.shapes=cue.shape_counts
        var paths={}
        for layer in cue.layers: paths[layer.path]=true
        row.effects=paths.keys()
    row.merge(extra)
    chain_log.append(row)
    if chain_log.size()>512: chain_log.pop_front()

func _generic_visual(id: int,action: Dictionary,source_phase: String,phase: String,at_target: bool,actor: Node3D,pos: Vector3,
        offset: Vector3,actor_id: String,age: float,options: Dictionary) -> Node3D:
    var calls: Array=action.get("visualCalls",{}).get(source_phase,[])
    if calls.is_empty(): return null
    var label=_action_label(id)
    if effects.size()>=MAX_EFFECTS:
        dropped_effects[label+"."+phase]=int(dropped_effects.get(label+"."+phase,0))+1
        return null
    var build_began=Time.get_ticks_usec()
    var cue=TimelineVisual.new()
    cue.element=label
    cue.phase=phase
    var merged=options.duplicate()
    merged.generic=true
    var usable=cue.prepare_calls(ActionLibrary.data,calls,at_target,quad,true,merged)
    for row in cue.skipped:
        var key="%s|%s|%s"%[str(row.path).get_file(),row.get("type",""),row.reason]
        skipped_particles[key]=int(skipped_particles.get(key,0))+1
    if not usable or (phase!="charge" and age-cue.first_frame/30.0>=cue.lifetime):
        cue.free()
        return null
    cue.bind_actor(actor,ActionLibrary.data)
    for row in cue.anchor_fallbacks:
        var key="%s|%s|%s|slot %s|held %s|points %s"%[str(row.path).get_file(),row.rig,row.bindId,row.slot,row.held,row.weaponPoints]
        anchor_fallbacks[key]=int(anchor_fallbacks.get(key,0))+1
    cue.anchor=offset
    cue.position=pos
    cue.age=age-cue.first_frame/30.0
    cue.visible=cue.age>=0
    cue.set_meta("actor_id",actor_id)
    cue.set_meta("timeline_phase",source_phase)
    cue.set_meta("action_id",id)
    add_child(cue)
    if cue.visible: cue.draw_frame()
    effects.append(cue)
    cue.set_meta("build_usec",Time.get_ticks_usec()-build_began)
    return cue

# Contact point on the caster-facing side of the recipient's measured targeting cylinder (AVFX DamageCircle).
func _contact_offset(target: Node3D,from: Vector3) -> Vector3:
    if not is_instance_valid(target): return Vector3.UP*.85
    var offset=Vector3.UP*float(target.get_meta("target_height",1.5))*.5
    var side: Vector3=from-target.position
    side.y=0
    if side.length_squared()>0.0001: offset+=side.normalized()*float(target.get_meta("target_radius",.5))
    return offset

# casters: nodes of the acting side; recipients: nodes of the other side (allies are looked up in both).
func _present_generic(event: Dictionary,id: int,action: Dictionary,casters: Dictionary,recipients: Dictionary,tick: int) -> void:
    var kind=str(event.kind)
    var owner=str(event.get("actorId",""))
    var caster: Node3D=casters.get(owner)
    var instance=str(event.get("instanceId",event.get("sequence","")))
    var age=maxf(0.0,(tick-float(event.tick))/TICKS_PER_SECOND)
    if age>5: return
    var target_id=str(event.get("targetId","")) if event.get("targetId")!=null else ""
    var target: Node3D=recipients.get(target_id,casters.get(target_id))
    var source_point: Vector3=caster.position if is_instance_valid(caster) else Vector3.ZERO
    if kind=="enemy-telegraph":
        if is_instance_valid(caster) and not charges.has(instance):
            var warn=_generic_visual(id,action,"charge","charge",false,caster,caster.position,Vector3.UP*1.2,owner,age,{})
            if warn!=null:
                warn.held=true
                charges[instance]=warn
            _log_stage("charge",id,instance,owner,target_id,tick,warn)
        return
    if kind in ["cast-completed","utility-used","enemy-attack-resolved"]:
        _end_charge(instance)
        if not is_instance_valid(caster): return
        var cue=_generic_visual(id,action,"release","release",false,caster,caster.position,Vector3.UP*1.2,owner,age,{})
        if cue!=null:
            cue.flight_goal=target
            var hit=event.get("targetPosition")
            cue.flight_goal_point=target.global_position if is_instance_valid(target) else Vector3(hit.x,caster.position.y,hit.z) if hit is Dictionary else caster.global_position
            cue.flight_goal_offset=_contact_offset(target,source_point)
        _weapon_sound("actions."+owner,"%d.release"%id,instance+":release",source_point,age,action_audio_manifest)
        _log_stage("release",id,instance,owner,target_id,tick,cue,{"impactFrame":int(action.get("impactFrame",0)),"impactSource":action.get("impactSource","")})
        if is_instance_valid(target): _generic_target(id,action,instance,owner,target_id,target,source_point,age,tick)
        return
    # damage / healed / enemy-hit: the recipient's own hit timeline, at the source hit offset.
    if not is_instance_valid(target) or int(event.get("amount",0))<=0: return
    # Periodic damage has no cast of its own: it shows its number only.
    if kind in ["damage","healed"] and not completed_casts.has(instance): return
    _generic_target(id,action,instance,owner,target_id,target,source_point,age,tick)
    var hit_cue=_generic_visual(id,action,"hit","hit",true,target,target.position,_contact_offset(target,source_point),owner,age,{"in_hit":true,"drop_duplicates":true})
    _weapon_sound("actions.hit."+target_id,"%d.hit"%id,instance+":hit:"+target_id,target.position,age,action_audio_manifest)
    if hit_cue!=null or not action.get("visualCalls",{}).get("hit",[]).is_empty():
        _log_stage("hit",id,instance,owner,target_id,tick,hit_cue)

# The release timeline's recipient-bound particles and recipient-track sounds, once per cast and recipient.
func _generic_target(id: int,action: Dictionary,instance: String,owner: String,target_id: String,target: Node3D,from: Vector3,age: float,tick: int) -> void:
    var key=instance+"|"+target_id
    if target_stage_done.has(key): return
    if target_stage_done.size()>256: target_stage_done.clear()
    target_stage_done[key]=true
    var cue=_generic_visual(id,action,"release","impact",true,target,target.position,_contact_offset(target,from),owner,age,{})
    _weapon_sound("actions.hit."+target_id,"%d.impact"%id,instance+":impact:"+target_id,target.position,age,action_audio_manifest)
    _log_stage("impact",id,instance,owner,target_id,tick,cue)

func _prefetch_loadouts(snapshots: Array,catalog: Dictionary) -> void:
    if not ActionLibrary.ready(): return
    for actor in snapshots:
        var loadout=actor.get("abilities",{})
        var signature="%s:%d"%[actor.id,loadout.size()]
        if prefetched_loadouts.has(signature): continue
        prefetched_loadouts[signature]=true
        var rows=[]
        for ability_id in loadout:
            for row in catalog.get(ability_id,{}).get("sourceActionIds",[]): rows.append(int(row))
        _prefetch(rows)
    if not enemy_actions_prefetched:
        enemy_actions_prefetched=true
        var rows=[]
        for attack in ActionLibrary.data.get("enemyAttacks",{}).values():
            if attack.get("sourceActionId")!=null: rows.append(int(attack.sourceActionId))
        _prefetch(rows)

func _prefetch(rows: Array) -> void:
    var wanted=[]
    var sounds=[]
    for row in rows:
        if generic_action(row).is_empty(): continue
        wanted.append(row)
        for stage in ["charge","release","impact","hit"]: sounds.append("%d.%s"%[row,stage])
    ActionLibrary.prefetch(wanted)
    SourceAudio.prewarm(action_audio_manifest,sounds)

# ---- Impact alignment (presentation only; the authority has already applied the damage) -----------------

# Reads new events once and returns the rows to draw: a damage amount whose release timeline defines a later
# impact frame is added back to the shown health until that frame, and the defeat that it causes is shown
# from that frame as well. Nothing here changes authoritative state.
func withhold(combat: Dictionary) -> Dictionary:
    var tick=int(combat.get("tick",0))
    var now=Time.get_ticks_msec()
    var events: Array=combat.get("events",[])
    if not events.is_empty() and int(events.back().sequence)<ledger_seen: ledger_seen=0
    # The authority emits the damage before the completion of the same cast: read the completions first.
    for event in events:
        if int(event.sequence)<=ledger_seen or not event.kind in ["cast-completed","utility-used"]: continue
        var completed: Dictionary=generic_action(int(event.get("sourceActionId",0)))
        if not completed.is_empty():
            completed_casts[str(event.instanceId)]=true
            if completed_casts.size()>256: completed_casts.erase(completed_casts.keys()[0])
        if int(completed.get("impactFrame",0))>0:
            release_marks[str(event.instanceId)]={"tick":int(event.tick),"frames":int(completed.impactFrame),"action":int(event.sourceActionId)}
            if release_marks.size()>128: release_marks.erase(release_marks.keys()[0])
    for event in events:
        var sequence=int(event.sequence)
        if sequence<=ledger_seen: continue
        ledger_seen=sequence
        if event.kind=="damage" and int(event.get("amount",0))>0:
            var mark: Dictionary=release_marks.get(str(event.get("instanceId","")),{})
            if mark.is_empty() or int(event.tick)-int(mark.tick)>2: continue
            var delay=float(mark.frames)/30.0-maxf(0.0,(tick-float(event.tick))/TICKS_PER_SECOND)
            if delay<=0.03: continue
            impact_ledger[sequence]={"target":str(event.targetId),"amount":int(event.amount),"due":now+roundi(delay*1000.0),
                "action":int(mark.action),"instance":str(event.instanceId),"actor":str(event.actorId),"event":event,
                "eventTick":int(event.tick),"frames":int(mark.frames),"createdMsec":now}
            defeat_shift[str(event.targetId)]=int(mark.frames)*2
    var pending={}
    for entry in impact_ledger.values(): pending[entry.target]=int(pending.get(entry.target,0))+int(entry.amount)
    var shown_enemies: Array=combat.get("enemies",[])
    var adjusted=not pending.is_empty()
    if adjusted:
        shown_enemies=[]
        var present={}
        for enemy in combat.get("enemies",[]):
            var id=str(enemy.id)
            present[id]=true
            if pending.has(id):
                var copy: Dictionary=enemy.duplicate()
                copy.health=mini(int(enemy.maxHealth),int(enemy.health)+int(pending[id]))
                shown_enemies.append(copy)
            else: shown_enemies.append(enemy)
        for id in pending:
            if present.has(id) or not last_rows.has(id): continue
            var ghost: Dictionary=last_rows[id].duplicate()
            ghost.health=maxi(1,int(pending[id]))
            ghost.telegraph=null
            shown_enemies.append(ghost)
    for enemy in combat.get("enemies",[]): last_rows[str(enemy.id)]=enemy
    if last_rows.size()>256: last_rows.clear()
    var shown_events: Array=events
    if not defeat_shift.is_empty():
        shown_events=[]
        for event in events:
            if event.kind=="enemy-defeated" and defeat_shift.has(str(event.get("targetId",""))):
                var later: Dictionary=event.duplicate()
                later.tick=int(event.tick)+int(defeat_shift[str(event.targetId)])
                shown_events.append(later)
            else: shown_events.append(event)
    var shown_combat: Dictionary=combat
    if adjusted:
        shown_combat=combat.duplicate()
        shown_combat.enemies=shown_enemies
    return {"enemies":shown_enemies,"events":shown_events,"combat":shown_combat}

func _release_impacts(actor_nodes: Dictionary,enemy_nodes: Dictionary) -> void:
    var now=Time.get_ticks_msec()
    for sequence in impact_ledger.keys():
        var entry: Dictionary=impact_ledger[sequence]
        if now<int(entry.due): continue
        impact_ledger.erase(sequence)
        _fly_text(entry.event,actor_nodes,enemy_nodes)
        chain_log.append({"stage":"impact-shown","action":entry.action,"instance":entry.instance,"actor":entry.actor,"target":entry.target,
            "amount":entry.amount,"msec":now,"heldMsec":now-int(entry.createdMsec),"eventTick":entry.eventTick,"impactFrame":entry.frames})
        impact_landed.emit(str(entry.target),int(entry.amount),int(entry.action))

# Damage and healing numbers. The number style is a project adaptation: the original flying-text font and
# layout (FlyText ULD) are not restored yet.
var fly_nodes: Dictionary = {}
func _fly_text(event: Dictionary,actor_nodes: Dictionary,enemy_nodes: Dictionary) -> void:
    var target_id=str(event.get("targetId",""))
    var target: Node3D=enemy_nodes.get(target_id,actor_nodes.get(target_id))
    # The struck monster's own additive damage clip starts when its damage is shown (the impact frame for
    # rows on the shared chain). Periodic damage plays none.
    if event.kind=="damage" and enemy_nodes.has(target_id) and is_instance_valid(target) and not ":dot:" in str(event.get("instanceId","")):
        var body=target.get_node_or_null("Visual")
        var outcome="%s|%s"%[HitReaction.react(body),str(body.get_meta("effect_rig","")) if body!=null else ""]
        hit_reactions[outcome]=int(hit_reactions.get(outcome,0))+1
    if not is_instance_valid(target) or fly_texts.size()>=24: return
    var label=Label3D.new()
    label.billboard=BaseMaterial3D.BILLBOARD_ENABLED
    label.no_depth_test=true
    label.fixed_size=false
    label.pixel_size=0.011
    label.font_size=44
    label.outline_size=10
    label.text=("+%d" if event.kind=="healed" else "%d")%int(event.amount)
    label.modulate=Color("9be8a4") if event.kind=="healed" else Color("fff3d6")
    label.outline_modulate=Color(0.12,0.07,0.03,0.9)
    label.position=target.position+Vector3(randf_range(-.25,.25),float(target.get_meta("target_height",1.9))+.35,0)
    label.set_meta("age",0.0)
    label.set_meta("target_id",target_id)
    label.set_meta("amount",int(event.amount))
    label.set_meta("instance",str(event.get("instanceId","")))
    add_child(label)
    fly_texts.append(label)

func _weapon_sound(receiver: String, source: String, instance: String, point: Vector3, age: float, manifest: String="") -> void:
    if manifest.is_empty(): manifest=weapon_audio_manifest
    if age > 2.0 or not FileAccess.file_exists(manifest): return
    if not weapon_voices.has(receiver):
        var audio = SourceAudio.new()
        add_child(audio)
        audio.configure(receiver,manifest,{"test_mode":weapon_audio_test,"bus":"OriginalWeaponEffects"})
        weapon_voices[receiver] = audio
    var voice = weapon_voices[receiver]
    voice.position = point
    voice.play_release(source,instance,age)

func _present_enemy(event: Dictionary,tick: int,enemy_nodes: Dictionary) -> void:
    var footprint = event.get("attackFootprint")
    if event.get("abilityId")!="acid-mist" or not footprint is Dictionary: return
    var age = maxf(0.0,(tick - float(event.tick)) / TICKS_PER_SECOND)
    if event.abilityId=="acid-mist":
        if effects.size()>=MAX_EFFECTS: return
        var native=preload("AcidMist.gd").new()
        if not native.prepare(acid_sources,quad) or age>=native.lifetime:
            native.free(); return
        var source=enemy_nodes.get(event.actorId)
        native.position=source.position if is_instance_valid(source) else Vector3(footprint.origin.x,0,footprint.origin.z)
        native.age=age
        native.set_meta("actor_id",str(event.actorId))
        native.set_meta("instance_id",str(event.instanceId))
        add_child(native)
        native.draw_frame()
        effects.append(native)
        return
func _element(catalog: Dictionary, id: String, source_action_id: int) -> String:
    var row: Dictionary=catalog.get(id,{})
    var action_id=str(source_action_id)
    if source_action_id<=0: return ""
    if not row.get("sourceActionIds",[]).any(func(entry): return int(entry)==source_action_id): return ""
    var school=Conjurer.SOURCE_IDS.find_key(action_id)
    return str(school) if school!=null else ""

func _spawn(phase: String, element: String, actor_id: String, start: Vector3, end: Vector3,
        duration: float, age: float, actor: Node3D = null) -> Node3D:
    if effects.size() >= MAX_EFFECTS: return null
    var cue
    if Conjurer.SOURCE_IDS.has(element) or Marauder.IDS.has(element):
        var weapon = Marauder.IDS.has(element)
        cue = Marauder.new() if weapon else Conjurer.new()
        if not cue.prepare(phase,element,start,end,duration,marauder_sources if weapon else conjurer_sources,quad):
            cue.free()
            return null
    else:
        return null
    cue.tracked_actor = actor
    cue.set_meta("actor_id",actor_id)
    cue.age = age
    cue.visible = age >= 0.0
    add_child(cue)
    if age >= 0.0: cue.draw_frame()
    effects.append(cue)
    return cue

func _end_charge(id: String) -> void:
    if not charges.has(id): return
    var cue: Node3D = charges[id]
    charges.erase(id)
    _count_idle_shapes(cue)
    effects.erase(cue)
    cue.hide()
    cue.queue_free()

var chain_actors: Dictionary = {}
var chain_enemies: Dictionary = {}
# A shape that was due but never had anything to draw is counted with the skipped particles.
func _count_idle_shapes(cue: Node) -> void:
    if not cue.has_method("idle_shapes"): return
    for row in cue.idle_shapes():
        var key="%s|%s|shape-never-drawn"%[str(row.path).get_file(),row.type]
        skipped_particles[key]=int(skipped_particles.get(key,0))+1

func _process(delta: float) -> void:
    ActionLibrary.poll()
    if not impact_ledger.is_empty(): _release_impacts(chain_actors,chain_enemies)
    for index in range(fly_texts.size()-1,-1,-1):
        var label: Label3D=fly_texts[index]
        var age: float=label.get_meta("age")+delta
        label.set_meta("age",age)
        label.position.y+=delta*0.9
        label.modulate.a=clampf((1.1-age)/0.35,0.0,1.0)
        label.outline_modulate.a=label.modulate.a*0.9
        if age>=1.1:
            fly_texts.remove_at(index)
            label.queue_free()
    for index in range(effects.size() - 1, -1, -1):
        var cue = effects[index]
        cue.age += delta
        if cue.phase != "charge" and cue.age >= cue.lifetime:
            _count_idle_shapes(cue)
            effects.remove_at(index)
            cue.hide()
            cue.queue_free()
            continue
        if cue.age < 0.0: continue
        cue.visible = true
        cue.draw_frame()
        if not cue.has_meta("phase_seen") and cue.age >= minf(0.08, cue.lifetime * 0.28):
            cue.set_meta("phase_seen",true)
            var key = "%s.%s" % [cue.element,cue.phase]
            phase_counts[key] = int(phase_counts.get(key,0)) + 1
            phase_visible.emit(cue.element,cue.phase,str(cue.get_meta("actor_id")))

func clear() -> void:
    for field in ley_fields.values():
        field.hide()
        field.queue_free()
    ley_fields.clear()
    for voice in weapon_voices.values():
        weapon_audio_history.append(voice.diagnostics())
        if weapon_audio_history.size()>48: weapon_audio_history.pop_front()
        voice.clear_pending()
        voice.queue_free()
    weapon_voices.clear()
    charges.clear()
    charge_attempts.clear()
    release_marks.clear()
    completed_casts.clear()
    impact_ledger.clear()
    defeat_shift.clear()
    last_rows.clear()
    target_stage_done.clear()
    ledger_seen=0
    for label in fly_texts: label.queue_free()
    fly_texts.clear()
    for cue in effects:
        cue.hide()
        cue.queue_free()
    effects.clear()

func evidence() -> Dictionary:
    var weapon_sounds = weapon_audio_history.duplicate()
    for voice in weapon_voices.values(): weapon_sounds.append(voice.diagnostics())
    return {"visiblePhases":phase_counts.duplicate(),"activeEffects":effects.size(),
        "actionLibrary":ActionLibrary.diagnostics(),"chain":chain_log.duplicate(true),"droppedEffects":dropped_effects.duplicate(),
        "skippedParticles":skipped_particles.duplicate(),"hitReactions":hit_reactions.duplicate(),"anchorFallbacks":anchor_fallbacks.duplicate(),"withheldImpacts":impact_ledger.size(),"clipSubstitutions":clip_substitutions.duplicate(),"releaseTakes":release_takes.duplicate(),
        "weaponAudio":weapon_sounds,"weaponSourceEffects":marauder_sources.get("effects",{}).size(),
        "conjurerSourceEffects":conjurer_sources.get("effects",{}).size(),
        "conjurerSourceTextures":conjurer_sources.get("textures",{}).size(),
        "existingTextures":texture_evidence.duplicate(),"missingTextures":missing_textures.duplicate()}
