extends Node3D

const EnemyAudio = preload("NativeEnemyAudio.gd")
signal target_requested(enemy_id: String)
var templates: Dictionary = {}
var entities: Dictionary = {}
var lookup: Dictionary = {}
var ground_height: Callable
var snapshot_y := false     # original-collision routes: draw the authority's feet height (snapshot y)
var buttons: Dictionary = {}
var target_list: VBoxContainer
var requested_target = ""
var bindings: Dictionary = {}
var dying: Dictionary = {}
var retired: Dictionary = {}
var animation_events: Array = []
var audio_manifest = ""
var audio_test = false
var audio_history: Array = []
var marks=preload("TargetMarks.gd").new()
var incoming_line=preload("IncomingTargetLine.gd").new()
var buffers: Dictionary = {}     # shared with Main.motion_buffers ("e:<id>" → SnapshotBuffer)
var render_tick := -1.0          # set by Main every frame before this node processes
var project_root := ""
var route_models: Dictionary = {}   # route id → model keys used anywhere in its encounter config
var pending_loads: Dictionary = {}  # model key → animated scene path requested on a loader thread
# Idle monsters of the seamless field (state.world.monsters not engaged), drawn with the same models, names and
# clips as engaged ones and merged into update_enemies, so engaging changes nothing on screen but the HUD.
# Rows: {id, name, position{x,y,z}, health, maxHealth, nativeModelPath, nativeMaterialVariant, modelScale,
# facing, listed:false (no target-list button), targetable:true}.
var extra_rows: Array = []
const WALK_STOP_HOLD_MS := 350    # walk clip stays this long after the drawn motion stops
const CLIP_MIN_HOLD_MS := 450     # minimum time on the walk or idle clip before the other may start
const PLACEHOLDER_MODELS := ["m0153","m0020"]
var placeholder_hidden: Dictionary = {}   # evidence: model id -> entities whose placeholder mesh was hidden
var clip_stats: Dictionary = {}   # id -> {moveStarts, idleStarts}: walk/idle clip starts by the motion logic (evidence)

func configure(project_root: String, list: VBoxContainer) -> void:
    target_list = list
    self.project_root = project_root
    add_child(marks)
    marks.configure(project_root)
    add_child(incoming_line)
    incoming_line.configure(project_root)
    get_viewport().physics_object_picking=true
    audio_manifest = project_root+"/state/conversion-cache/enemies/animated-effects/enemy-effects.json"
    audio_test = "--integration" in OS.get_cmdline_user_args() or "--full-run" in OS.get_cmdline_user_args()
    var path = project_root + "/state/conversion-cache/enemies/model-lookup.json"
    if FileAccess.file_exists(path):
        var data = JSON.parse_string(FileAccess.get_file_as_string(path))
        if data is Dictionary:
            lookup = data.get("models",data)
    for folder in ["job-trials","story-battles","field-hunts","totorak-gimmicks","sastasha"]:
        var trials = project_root.path_join("state/conversion-cache").path_join(folder).path_join("enemies.json")
        if FileAccess.file_exists(trials):
            var models = JSON.parse_string(FileAccess.get_file_as_string(trials))
            if models is Dictionary: lookup.merge(models,true)
    # Field monsters converted per territory (state/conversion-cache/territory-monsters/<bg>/enemies.json).
    var territory_monsters := project_root.path_join("state/conversion-cache/territory-monsters")
    if DirAccess.dir_exists_absolute(territory_monsters):
        for bg in DirAccess.get_directories_at(territory_monsters):
            var listed := territory_monsters.path_join(bg).path_join("enemies.json")
            if not FileAccess.file_exists(listed): continue
            var models = JSON.parse_string(FileAccess.get_file_as_string(listed))
            if models is Dictionary:
                for key in models:
                    if not lookup.has(key): lookup[key] = models[key]
    # Retries of a territory (enemies-*retry.json, e.g. w1f1's converted giants) replace the first conversion of the same model.
    if DirAccess.dir_exists_absolute(territory_monsters):
        for bg in DirAccess.get_directories_at(territory_monsters):
            for file in DirAccess.get_files_at(territory_monsters.path_join(bg)):
                if not (file.begins_with("enemies-") and file.ends_with("retry.json")): continue
                var retried = JSON.parse_string(FileAccess.get_file_as_string(territory_monsters.path_join(bg).path_join(file)))
                if retried is Dictionary:
                    for key in retried: lookup[key] = retried[key]
    lookup["chara/monster/m0001/obj/body/b0001/model/m0001b0001.mdl"] = {"model":project_root + "/state/conversion-cache/m0001/model.gltf"}

func update_enemies(snapshots: Array, selected: String, tick: int, recent_events: Array = [], compact_targets: bool = false) -> void:
    var live: Array = []
    var defeated: Dictionary = {}
    if not extra_rows.is_empty():
        var engaged: Dictionary = {}
        for enemy in snapshots: engaged[str(enemy.id)] = true
        snapshots = snapshots.duplicate()
        for row in extra_rows:
            if not engaged.has(str(row.id)): snapshots.append(row)
    for event in recent_events:
        if event.get("kind","") == "enemy-defeated" and tick-int(event.get("tick",0)) <= 120:
            defeated[str(event.get("targetId",""))] = maxf(0.0,(tick-int(event.tick))/60.0)
    for enemy in snapshots:
        var id = str(enemy.id)
        if enemy.health<=0 and not enemy.get("targetable",true): continue
        live.append(id)
        if not entities.has(id):
            var entity = Node3D.new()
            var native_path = str(enemy.get("nativeModelPath",""))
            var variant = int(enemy.get("nativeMaterialVariant",1))
            var model_key = native_path + ("@v%04d" % variant if variant != 1 else "")
            var visual = _model(model_key)
            if visual != null:
                visual.name = "Visual"
                if native_path.begins_with("chara/monster/") or native_path.begins_with("chara/demihuman/"):
                    visual.set_meta("effect_rig",native_path.get_slice("/",2))
                # Gap: the source meshes of m0153 (flat green cube) and m0020 (black cube) are placeholders; their look comes
                # from effects that are not bound yet. The mesh stays hidden, the name plate and targeting remain.
                for placeholder in PLACEHOLDER_MODELS:
                    if native_path.contains("/%s/" % placeholder):
                        visual.visible = false
                        placeholder_hidden[placeholder] = int(placeholder_hidden.get(placeholder,0))+1
                visual.scale = Vector3.ONE*float(enemy.get("modelScale",1.0))*float(lookup.get(model_key,{}).get("presentationScale",1.0))
                entity.add_child(visual)
            bindings[id] = lookup.get(model_key,{}).get("animations",{})
            var label = Label3D.new()
            label.name = "Nameplate"
            label.position.y = 2.6
            preload("NamePlate.gd").style(label)    # screen-constant size, fades with distance (_process)
            entity.add_child(label)
            add_child(entity)
            entities[id] = entity
            _bind_target(id,entity)
            var audio_player = EnemyAudio.new()
            audio_player.name = "NativeAudio"
            entity.add_child(audio_player)
            audio_player.configure(id,audio_manifest,{"test_mode":audio_test})
            _play_enemy(id,str(bindings[id].get("idle","")))
            var button = Button.new()
            button.custom_minimum_size.y = 36
            button.pressed.connect(func(): target_requested.emit(id))
            target_list.add_child(button)
            buttons[id] = button
        var entity = entities[id]
        if not entity.has_meta("placed"):
            # First sight only; afterwards _process draws the interpolated position every frame.
            var y = float(enemy.position.get("y",0.0)) if snapshot_y else ground_height.call(enemy.position.x,enemy.position.z) if ground_height.is_valid() else 0.0
            entity.position=Vector3(enemy.position.x,y,enemy.position.z)
            if enemy.has("facing"): entity.rotation.y = float(enemy.facing)
            entity.set_meta("placed",true)
        entity.set_meta("can_walk",not enemy.get("telegraph") is Dictionary and enemy.health>0)
        if enemy.health <= 0 and not dying.has(id):
            _begin_death(id,float(defeated.get(id,0.0)))
        entity.visible = enemy.health > 0 or Time.get_ticks_msec() < dying.get(id,0)
        var targetable: bool=enemy.get("targetable",true)
        entity.get_node("Pick").input_ray_pickable=targetable and enemy.health>0
        var warning = enemy.get("telegraph")
        if warning is Dictionary:
            var direction = warning.get("direction",{})
            if direction.has("x") and direction.has("z"):
                entity.rotation.y = atan2(float(direction.x),float(direction.z))
        var extra = ""
        if enemy.get("stunnedUntil",0) > tick:
            extra += " 昏厥"
        if enemy.get("vulnerableUntil",0) > tick:
            extra += " 易傷"
        entity.get_node("Nameplate").text = "%s\n%d / %d%s" % [enemy.name,enemy.health,enemy.maxHealth,extra] if targetable else str(enemy.name)
        entity.get_node("Nameplate").modulate = Color("ffd582") if id == selected else Color.WHITE
        buttons[id].text = ("▶ " if id == selected else "") + str(enemy.name) + "   %d%%" % (100*enemy.health/maxf(1,enemy.maxHealth)) + extra
        buttons[id].visible = targetable and enemy.health > 0 and bool(enemy.get("listed",true))
        entity.get_node("Nameplate").visible = not compact_targets or id==selected
    for id in entities.keys():
        if id not in live:
            if defeated.has(id) and not dying.has(id): _begin_death(id,float(defeated[id]))
            if dying.has(id) and Time.get_ticks_msec() < dying[id]:
                retired[id] = true
                entities[id].get_node("Nameplate").visible = false
                buttons[id].visible = false
            else: _remove_entity(id)

func present_event(event: Dictionary, snapshot_tick: int = -1) -> void:
    var id = str(event.get("actorId",""))
    if not entities.has(id) or dying.has(id): return
    var presentation_id = event.get("presentationId")
    var attack_id = str(event.get("abilityId","")) if presentation_id == null else str(presentation_id)
    var attack: Dictionary = bindings.get(id,{}).get("attacks",{}).get(attack_id,{})
    if event.kind == "enemy-telegraph":
        _play_enemy(id,str(attack.get("anticipation","")))
    elif event.kind == "enemy-attack-resolved":
        var elapsed = maxf(0.0,(snapshot_tick-int(event.get("tick",snapshot_tick)))/60.0) if snapshot_tick >= 0 else 0.0
        _play_enemy(id,str(attack.get("release",bindings[id].get("defaultRelease",""))),elapsed)
        entities[id].get_node("NativeAudio").play_release(attack_id,str(event.get("instanceId",event.get("sequence",""))),elapsed)

func _begin_death(id: String, elapsed: float = 0.0) -> void:
    entities[id].get_node("NativeAudio").clear_pending()
    var duration = _play_enemy(id,str(bindings.get(id,{}).get("death","")),elapsed)
    dying[id] = Time.get_ticks_msec()+roundi(duration*1000)

func _remove_entity(id: String) -> void:
    audio_history.append(entities[id].get_node("NativeAudio").diagnostics())
    if audio_history.size() > 64: audio_history.pop_front()
    entities[id].queue_free()
    buttons[id].queue_free()
    entities.erase(id)
    buttons.erase(id)
    bindings.erase(id)
    dying.erase(id)
    retired.erase(id)

func reset_run() -> void:
    marks.clear()
    incoming_line.reset()
    for id in entities.keys(): _remove_entity(id)

func _bind_target(id: String, entity: Node3D) -> void:
    var bounds=AABB()
    var initialized=false
    for node in entity.find_children("*","MeshInstance3D",true,false):
        if node.mesh==null: continue
        var box: AABB=(entity.global_transform.affine_inverse()*node.global_transform)*node.get_aabb()
        bounds=bounds.merge(box) if initialized else box
        initialized=true
    var height=clampf(bounds.end.y,.65,5.5)
    var radius=clampf(maxf(bounds.size.x,bounds.size.z)*.45,.48,3.5)
    entity.set_meta("target_height",height)
    entity.set_meta("target_radius",radius)
    var hitbox=Area3D.new()
    hitbox.name="Pick"
    var collision=CollisionShape3D.new()
    var cylinder=CylinderShape3D.new()
    cylinder.height=height
    cylinder.radius=radius
    collision.shape=cylinder
    collision.position.y=height*.5
    hitbox.add_child(collision)
    entity.add_child(hitbox)
    hitbox.input_event.connect(func(_camera,event,_position,_normal,_shape):
        if event is InputEventMouseButton and event.pressed and event.button_index==MOUSE_BUTTON_LEFT:
            target_requested.emit(id))

func presentation_evidence() -> Dictionary:
    var audio = audio_history.duplicate(true)
    for entity in entities.values(): audio.append(entity.get_node("NativeAudio").diagnostics())
    var played = 0
    for entry in audio: played += int(entry.get("played_sounds",0))
    return {"animationEvents":animation_events.duplicate(true),"enemyAudio":audio,"playedOriginalSounds":played,
        "nativeVfxAccepted":false,"nativeMixingAccepted":false}

func _play_enemy(id: String,clip: String, elapsed: float = 0.0) -> float:
    if clip.is_empty() or not entities.has(id): return 0.0
    var visual = entities[id].get_node_or_null("Visual")
    if visual == null or not visual.has_meta("animation_player_path"): return 0.0
    var player = visual.get_node(visual.get_meta("animation_player_path")) as AnimationPlayer
    if not player.has_animation(clip): return 0.0
    var duration = player.get_animation(clip).length
    if elapsed >= duration: return 0.0
    player.play(clip,0.12)
    if elapsed > 0.0: player.seek(elapsed,true)
    if clip != bindings.get(id,{}).get("idle",""):
        animation_events.append({"enemyId":id,"clip":clip,"clipSeconds":duration,"elapsedSeconds":elapsed,"atMsec":Time.get_ticks_msec()})
        if animation_events.size() > 256: animation_events.pop_front()
    return duration-elapsed

func _process(delta: float) -> void:
    for id in entities.keys():
        if retired.has(id) and Time.get_ticks_msec() >= dying.get(id,0):
            _remove_entity(id)
            continue
        if dying.has(id): continue
        var entity: Node3D=entities[id]
        preload("NamePlate.gd").fade(entity.get_node("Nameplate"),get_viewport().get_camera_3d())
        # Drawn at the shared playback tick between buffered authority snapshots (Main._ingest_motion).
        var walking := false
        var buffer = buffers.get("e:"+id)
        if buffer != null and not buffer.is_empty() and render_tick >= 0.0:
            var at: Vector3 = buffer.sample(render_tick)
            var y = at.y if snapshot_y else ground_height.call(at.x,at.z) if ground_height.is_valid() else 0.0
            entity.position=Vector3(at.x,y,at.z)
            walking = buffer.moving and entity.get_meta("can_walk",true)
            if walking and not is_nan(buffer.yaw): entity.rotation.y=lerp_angle(entity.rotation.y,buffer.yaw,1-exp(-delta*12))
        var visual = entity.get_node_or_null("Visual")
        if visual == null or not visual.has_meta("animation_player_path"): continue
        var player = visual.get_node(visual.get_meta("animation_player_path")) as AnimationPlayer
        # Walk/idle follow the drawn motion; attack, telegraph and death clips are never interrupted.
        var movement=str(bindings.get(id,{}).get("move",""))
        var idle=str(bindings.get(id,{}).get("idle",""))
        if movement!="" and player.has_animation(movement):
            # The walk and idle loops must loop, or every clip end restarts them (counted as a new start).
            if not entity.has_meta("loops_set"):
                entity.set_meta("loops_set",true)
                for loop_clip in [movement,idle]:
                    if player.has_animation(loop_clip): player.get_animation(loop_clip).loop_mode=Animation.LOOP_LINEAR
            # Hysteresis on the drawn motion: stopping shows idle only after WALK_STOP_HOLD_MS without motion, and
            # either clip is held at least CLIP_MIN_HOLD_MS, so a chaser that alternates move and stop does not
            # restart the walk clip every few frames.
            var now_ms := Time.get_ticks_msec()
            var shown_walk: bool = entity.get_meta("walk_shown",false)
            if walking: entity.set_meta("walk_last",now_ms)
            var want_walk: bool = walking or (shown_walk and now_ms-int(entity.get_meta("walk_last",0)) < WALK_STOP_HOLD_MS)
            if want_walk != shown_walk and now_ms-int(entity.get_meta("walk_switch",-100000)) >= CLIP_MIN_HOLD_MS:
                entity.set_meta("walk_shown",want_walk)
                entity.set_meta("walk_switch",now_ms)
                shown_walk = want_walk
            var next=movement if shown_walk else idle
            if (not player.is_playing() or player.current_animation in [movement,idle]) and player.current_animation!=next:
                var stats: Dictionary = clip_stats.get(id,{"moveStarts":0,"idleStarts":0})
                stats["moveStarts" if next==movement else "idleStarts"]+=1
                clip_stats[id]=stats
                _play_enemy(id,next)
        if not player.is_playing(): _play_enemy(id,idle)

# Index of every enemy model referenced by each route's encounter configuration (stages, adds, phase and
# cast spawns), read once from the same config files the authority loads.
func _index_routes() -> void:
    if not route_models.is_empty() or project_root.is_empty(): return
    var files: Array = []
    for name in DirAccess.get_files_at(project_root.path_join("config/dungeons")):
        if name.ends_with(".json"): files.append(project_root.path_join("config/dungeons").path_join(name))
    for path in ["config/job-trials.json","config/story/battle-routes.json","config/travel/field-hunts.json"]:
        files.append(project_root.path_join(path))
    for path in files:
        if not FileAccess.file_exists(path): continue
        var data = JSON.parse_string(FileAccess.get_file_as_string(path))
        for route in (data if data is Array else [data]):
            if not route is Dictionary or not route.get("dungeon") is Dictionary: continue
            var keys: Dictionary = {}
            _collect_models(route.get("stages",[]),keys)
            route_models[str(route.dungeon.get("id",""))] = keys.keys()

static func model_key(native_path: String, variant: int) -> String:
    return native_path + ("@v%04d" % variant if variant != 1 else "")

func _collect_models(node, keys: Dictionary) -> void:
    if node is Dictionary:
        var path = node.get("nativeModelPath")
        if path is String and not path.is_empty():
            keys[model_key(path,int(node.get("nativeMaterialVariant",1)))] = true
        for value in node.values(): _collect_models(value,keys)
    elif node is Array:
        for value in node: _collect_models(value,keys)

# Start background loads of every model a route can show. Animated scenes use the threaded resource loader;
# glTF-only entries cannot, so they are built now on the main thread (scene load) rather than mid-fight.
func preload_routes(route_ids: Array) -> void:
    _index_routes()
    for route_id in route_ids:
        for key in route_models.get(str(route_id),[]):
            if templates.has(key) or pending_loads.has(key) or not lookup.has(key): continue
            var entry = lookup[key]
            var animated_path = str(entry.get("animatedScene","")) if entry is Dictionary else ""
            if not animated_path.is_empty() and FileAccess.file_exists(animated_path):
                if ResourceLoader.load_threaded_request(animated_path) == OK: pending_loads[key] = animated_path
            else:
                var probe = _model(key)
                if probe != null: probe.free()

# Background loads of the given model keys (the field world preloads every converted monster of its territory).
func preload_keys(keys: Array) -> void:
    for key in keys:
        if templates.has(key) or pending_loads.has(key) or not lookup.has(key): continue
        var entry = lookup[key]
        var animated_path = str(entry.get("animatedScene","")) if entry is Dictionary else ""
        if not animated_path.is_empty() and FileAccess.file_exists(animated_path):
            if ResourceLoader.load_threaded_request(animated_path) == OK: pending_loads[key] = animated_path

func _model(native_path: String) -> Node3D:
    if native_path.is_empty() or not lookup.has(native_path):
        return null
    if not templates.has(native_path) and pending_loads.has(native_path):
        var path: String = pending_loads[native_path]
        pending_loads.erase(native_path)
        # Normally finished long ago; if still loading this waits for that one load only.
        var loaded = ResourceLoader.load_threaded_get(path)
        if loaded is PackedScene: templates[native_path] = loaded
    if not templates.has(native_path):
        var entry = lookup[native_path]
        var animated_path = str(entry.get("animatedScene","")) if entry is Dictionary else ""
        if not animated_path.is_empty() and FileAccess.file_exists(animated_path):
            templates[native_path] = load(animated_path)
            return templates[native_path].instantiate()
        var path = entry.get("model",entry.get("gltf","")) if entry is Dictionary else str(entry)
        var document = GLTFDocument.new()
        var data = GLTFState.new()
        if not FileAccess.file_exists(path) or document.append_from_file(path,data) != OK:
            return null
        templates[native_path] = document.generate_scene(data)
    return templates[native_path].instantiate() if templates[native_path] is PackedScene else templates[native_path].duplicate()

func _exit_tree() -> void:
    for model in templates.values():
        if model is Node: model.free()
