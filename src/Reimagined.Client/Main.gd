extends Node3D

const Authority = preload("Authority.gd")
const QuestText = preload("QuestText.gd")
const NativeScene = preload("NativeScene.gd")
const EncounterView = preload("EncounterView.gd")
const Presentation = preload("AbilityPresentation.gd")
const UpgradePanel = preload("UpgradePanel.gd")
const IntermissionPanel = preload("IntermissionPanel.gd")
const StoryJournal = preload("StoryJournal.gd")
const StoryCutscene = preload("StoryCutscene.gd")
const JobHud = preload("JobHud.gd")
const ActionMotion = preload("NativeActionMotion.gd")
const FootJumpMotion = preload("FootJumpMotion.gd")
const NativeJump = preload("NativeJump.gd")
const NativeJobGauge = preload("NativeJobGauge.gd")
const NativeMusic = preload("NativeMusic.gd")
const NativeEnvironment = preload("NativeEnvironment.gd")
const SpellEffects = preload("SpellEffects.gd")
const SafeTown = preload("SafeTown.gd")
const TerritoryTown = preload("TerritoryTown.gd")
const CareerDisplay = preload("CareerPresentation.gd")
const TownMenu = preload("TownMenu.gd")
const Wardrobe = preload("NativeWardrobe.gd")
const Colors=preload("PlayerColors.gd")
const Shapes=preload("NativeAppearance.gd")
const Identities=preload("CreationIdentities.gd")
const QuarryScene = preload("QuarryScene.gd")
const TrialField = preload("TrialField.gd")
const Style = preload("BattleUiStyle.gd")
const QuestGuide = preload("QuestGuide.gd")
const LimitBreakHud = preload("LimitBreakHud.gd")
var api = Authority.new()
var project_root = ""
var character_id = ""
var state: Dictionary = {}
var catalog: Dictionary = {}
var adventure: Dictionary = {}
var abilities: Dictionary = {}
var actor_scene: PackedScene
var starter_scenes: Dictionary = {}
var wardrobe = Wardrobe.new()
var outfit_wardrobe=Wardrobe.new()
var profession_outfits: Dictionary={}
var preview_job: String=""
var preview_outfit_enabled:=false
var actors: Dictionary = {}
var jump_key_down:=false
var last_cast: Dictionary = {}
var camera = Camera3D.new()
var canvas = CanvasLayer.new()
var panel = VBoxContainer.new()
var header = Label.new()
var status = Label.new()
var hud = Label.new()
var presentation = Presentation.new()
var upgrades = UpgradePanel.new()
var intermission = IntermissionPanel.new()
var journal = StoryJournal.new()
var story_scene = StoryCutscene.new()
var ui_root: Control
var job_hud = JobHud.new()
var native_gauge = NativeJobGauge.new()
var native_music = NativeMusic.new()
var view_environment: WorldEnvironment
var preview_environment: Environment
var creation_environment = preload("CreationEnvironment.gd").new()
var town_environment: Environment
var dungeon_environment: Environment
var preview_light: DirectionalLight3D
var source_environment_report: Dictionary = {}
var spell_effects = SpellEffects.new()
var town: Node3D
var town_position = SafeTown.SPAWN
var town_station = ""
var town_gate_requested := false
var town_route_id = ""
var town_panel_signature = ""
var town_hint: Label
var backdrop = PanelContainer.new()
var settle_button: Button
var creation_guide=preload("CreationJobGuide.gd").new()
var appearance_panel=preload("AppearancePanel.gd").new()
var preview_appearance=Colors.DEFAULT.duplicate()
var preview_turning:=false
var preview_orbiting:=false
var preview_yaw:=.31
var preview_pitch:=.076
var preview_distance:=2.65
var preview_closeup:=false
var stature_ranges: Dictionary={}
var preview_height:=.5
var settlement_receipt=preload("SettlementReceipt.gd").new()
var duty_completion=preload("DutyCompletion.gd").new()
var leave_request_pending:=false
var auto_button: Button
var auto_request_pending := false
var manual_request_pending := false
var tactics_menu=preload("CombatTactics.gd").new()
var page = ""
var polling = false
var move_in_flight = false
var move_latest = null
var elapsed = 0.0
var scene_map: Node3D
var scene_key = ""
var field_world
var map_center = Vector3.ZERO
# Toto-Rak on the original f1r1 territory (route view `collision` binding): streamed scene + the client port
# of the authority's movement rule, used for display heights. Empty/null on every other route.
var dungeon_binding: Dictionary = {}
var dungeon_stream = null
var field_lights = null          # TerritoryLights node of the streamed field / duty pack (null: no sidecar for this bg)
var dungeon_collision = null
var own_server_y := 0.0
# Shared loading cover for streamed territories (field world, territory-bound duties; the town has its own
# instance inside TerritoryTown). Movement input is held while it is up.
var scene_cover = preload("LoadingCover.gd").new()
var world_mounts = preload("WorldMounts.gd").new()   # mounts of the seamless field (rider on the mount's seat)
var npcs = preload("TerritoryNpcs.gd").new()                 # standing original NPCs of the territory (manifest + streaming)
var guide = QuestGuide.new()                                   # main-scenario tracker, journal and world marker (state.quests)
var limit_hud = LimitBreakHud.new()                            # limit-break gauge near the party list (state.combat.limitBreak)
var scene_window = preload("SceneWindow.gd").new()           # dialogue / choice / fade windows of the scene interpreter
var scene_interpreter = preload("SceneInterpreter.gd").new() # plays data/story/scenes/<questId>.json
# Server contract adapter: (instance_id: int) -> {"quest": Dictionary, "scene": int, "rewards": Dictionary} or {}. Unset until the
# authority publishes the talk command (docs/client-v31.md); the rendered check sets a local hook that plays a given quest scene.
var talk_hook: Callable = Callable()
var scene_report: Dictionary = {}     # evidence: the last scene's report
const TALK_RANGE := 4.0
var camera_assist = preload("FightCameraAssist.gd").new()   # eases the orbit camera to the fight target (field)
var dungeon_bg := ""            # bgName of the streamed territory scene in scene_map ("" = legacy scene)
var world_music_entered := false   # territory music entered for the current field arrival (re-armed per arrival)
var warnings_root = Node3D.new()
var resolved_warnings_root = Node3D.new()
var tactical: VBoxContainer
var tactical_signature = ""
var party_target := ""
var encounter_view = EncounterView.new()
var target_list = VBoxContainer.new()
var target_hud=preload("TargetHud.gd").new()
var party_list=preload("PartyList.gd").new()
var selected_target = ""
var automated_check = false
const ServerClock = preload("ServerClock.gd")
const SnapshotBuffer = preload("SnapshotBuffer.gd")
const LocalPredictor = preload("LocalPredictor.gd")
const TOWN_LOOK := Vector3(0,0.82,-1.65)
var clock = ServerClock.new()                  # authority tick ↔ local time, playback clock
var predictor = LocalPredictor.new()           # locally controlled character
var town_driven_frame := -10                     # last frame a check drove _move_in_town (authority town)
var motion_buffers: Dictionary = {}            # "a:"/"e:"/"p:" keys → SnapshotBuffer of remote entities
var motion_scope := ""
var local_mode := ""
var perf_sections := {}       # milliseconds per named section this frame, read and cleared by PerfProbe
var combat_tick_seen := -1      # last combat.tick seen and the server tick at which it last advanced
var combat_tick_moved := 0
var local_speed := 4.5
var render_tick := -1.0
var held_intent := Vector3.ZERO
var commanded_intent := Vector3.ZERO
var commanded_at := -1000.0
var sent_move := Vector3.ZERO
var sent_kind := ""
var move_keepalive := 0.0
var orbit = preload("OrbitCamera.gd").new()
var stream = preload("StateStream.gd").new()
var warning_nodes: Dictionary = {}             # geometry key → cached warning mesh
var event_seen = 0
var combat_scope = ""
var event_log = Label.new()
var notices: Array[String] = []
var observed_loot: Dictionary = {}

func _ready() -> void:
    project_root = ProjectSettings.globalize_path("res://../..").simplify_path()
    var identity_config=JSON.parse_string(FileAccess.get_file_as_string(project_root+"/config/characters/appearance.json"))
    for identity in identity_config.get("identities",[]):
        if identity.has("heightMin") and identity.has("heightMax"):
            stature_ranges[Vector2i(identity.tribeId,identity.gender)]=Vector2(identity.heightMin,identity.heightMax)
    wardrobe.configure(project_root)
    outfit_wardrobe.configure(project_root,"creation/job-outfits")
    var outfits_path=project_root.path_join("config/characters/job-preview-outfits.json")
    if FileAccess.file_exists(outfits_path):
        for outfit in JSON.parse_string(FileAccess.get_file_as_string(outfits_path)).outfits:
            var parts={}
            for source_slot in outfit.parts:
                var slot={"mainHand":"weapon","offHand":"offhand"}.get(source_slot,source_slot)
                parts[slot]="preview.%s.%s"%[str(outfit.job).to_lower(),slot]
            profession_outfits[outfit.job]=parts
    Colors.configure(project_root)
    Identities.configure(project_root)
    var flags = OS.get_cmdline_user_args()
    automated_check = "--integration" in flags or "--full-run" in flags or "--origins" in flags or "--archer" in flags or "--identities" in flags
    add_child(api)
    add_child(orbit)
    add_child(stream)
    stream.configure(api)
    stream.state_received.connect(_on_stream_state)
    api.dispatched.connect(_on_dispatched)
    add_child(native_music)
    native_music.configure(project_root,automated_check)
    add_child(spell_effects)
    spell_effects.configure(project_root)
    presentation.configure(project_root)
    presentation.catalog=abilities
    _setup_view()
    add_child(warnings_root)
    add_child(resolved_warnings_root)
    _setup_ui()
    add_child(encounter_view)
    encounter_view.configure(project_root,target_list)
    encounter_view.buffers = motion_buffers
    encounter_view.target_requested.connect(func(id): target_hud.popup.hide(); _command("target",{"targetId":id}))
    add_child(scene_cover)
    world_mounts.host = self
    var scene_path = project_root + "/state/conversion-cache/c0101/player-starter.scn"
    if not FileAccess.file_exists(scene_path):
        scene_path = project_root + "/state/conversion-cache/c0101/player.scn"
    if FileAccess.file_exists(scene_path):
        actor_scene = load(scene_path)
        _actor("preview").position = Vector3.ZERO
    var job_scenes = {"starter.cnj.cane":"player-conjurer.scn","starter.mrd.axe":"player-marauder.scn","item.1889":"player-archer.scn","item.1601":"player-gladiator.scn"}
    for weapon in job_scenes:
        var path = project_root + "/state/conversion-cache/c0101/" + str(job_scenes[weapon])
        if FileAccess.file_exists(path): starter_scenes[weapon] = load(path)
    _show_connect()
    if "--smoke" in OS.get_cmdline_user_args():
        print(JSON.stringify({"clientReady":true,"nativeActor":actor_scene != null}))
        get_tree().quit(0 if actor_scene != null else 3)
    elif automated_check:
        call_deferred("_integration")

func _setup_view() -> void:
    var environment = WorldEnvironment.new()
    var settings = Environment.new()
    settings.background_mode = Environment.BG_COLOR
    settings.background_color = Color("111b2b")
    settings.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    settings.ambient_light_color = Color("bacce2")
    settings.ambient_light_energy = 0.8
    environment.environment = settings
    view_environment = environment
    preview_environment = settings
    add_child(environment)
    add_child(creation_environment)
    creation_environment.hide()
    var light = DirectionalLight3D.new()
    light.rotation_degrees = Vector3(-35,-35,0)
    light.light_energy = 1.8
    preview_light = light
    add_child(light)
    add_child(camera)
    camera.position = Vector3(5,3.5,7)
    camera.look_at(Vector3(0,1,0))

func _setup_ui() -> void:
    add_child(canvas)
    var root = Control.new()
    root.theme=Style.collection_theme()
    ui_root = root
    root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    root.mouse_filter = Control.MOUSE_FILTER_IGNORE
    canvas.add_child(root)
    backdrop.position = Vector2(36,32)
    backdrop.custom_minimum_size = Vector2(316,0)
    backdrop.add_theme_stylebox_override("panel",Style.window_frame())
    root.add_child(backdrop)
    var content = VBoxContainer.new()
    content.add_theme_constant_override("separation",14)
    backdrop.add_child(content)
    header.text = "FFXIV  REIMAGINED"
    header.add_theme_font_size_override("font_size",24)
    header.modulate = Color("e9d7ab")
    content.add_child(header)
    var title_rule=Style.title_rule()
    content.add_child(title_rule)
    header.visibility_changed.connect(func(): title_rule.visible=header.visible)
    content.add_child(panel)
    status.custom_minimum_size.x = 340
    status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    status.modulate = Color("d4b982")
    content.add_child(status)
    hud.anchor_left=.5
    hud.anchor_right=.5
    hud.offset_left=-355
    hud.offset_right=355
    hud.offset_top=86
    hud.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
    hud.add_theme_font_size_override("font_size",16)
    hud.add_theme_color_override("font_outline_color",Color("141820"))
    hud.add_theme_constant_override("outline_size",4)
    root.add_child(hud)
    upgrades.presentation = presentation
    upgrades.catalog = abilities
    upgrades.command_requested.connect(func(kind,args): _command(kind,args))
    upgrades.auto_pick_toggled.connect(func(enabled): _command("auto-pick",{"enabled":enabled}))
    intermission.presentation = presentation
    intermission.choice_requested.connect(_choose_intermission)
    job_hud.presentation = presentation
    job_hud.catalog = abilities
    job_hud.recast_frames = job_hud.SkillRecast.load_frames(project_root)
    job_hud.configure_hotbar(project_root)
    root.add_child(job_hud)
    root.add_child(upgrades)
    root.add_child(intermission)
    root.add_child(settlement_receipt)
    root.add_child(duty_completion)
    duty_completion.configure(project_root)
    duty_completion.leave_confirmed.connect(_confirm_duty_leave)
    root.add_child(creation_guide)
    root.add_child(appearance_panel)
    appearance_panel.closed.connect(func(): _set_creation_closeup(false))
    appearance_panel.view_angle_requested.connect(func(angle: float):
        if is_instance_valid(actors.get("preview")):
            preview_yaw=actors.preview.rotation.y+angle
            _frame_creation_model())
    appearance_panel.changed.connect(func(value):
        preview_appearance=value
        if actors.has("preview"):
            var preview=_actor("preview",actors.preview.get_meta("display_weapon",""))
            _frame_creation_weapon(preview)
            _frame_creation_model())
    auto_button=job_hud.auto_button
    auto_button.pressed.connect(_toggle_auto)
    job_hud.skill_pressed.connect(_use_hotbar)
    tactics_menu.hud=job_hud
    tactics_menu.anchor_button=job_hud.tactics_button
    root.add_child(tactics_menu)
    tactical=tactics_menu.actions
    job_hud.tactics_button.pressed.connect(tactics_menu.toggle)
    tactics_menu.policy_chosen.connect(_choose_burst_policy)
    tactics_menu.auto_pick.toggled.connect(func(enabled): _command("auto-pick",{"enabled":enabled}))
    job_hud.visibility_changed.connect(func():
        if not job_hud.visible: tactics_menu.hide())
    root.add_child(native_gauge)
    native_gauge.configure(project_root)
    target_hud.configure(project_root,target_list)
    target_hud.cycle_requested.connect(_next_horde_target)
    target_hud.focus_requested.connect(_select_focus_target)
    target_hud.focus_current_requested.connect(func(): _set_focus_target(false))
    root.add_child(target_hud)
    party_list.configure(project_root)
    party_list.member_chosen.connect(_choose_party_member)
    root.add_child(party_list)
    tactics_menu.hide_solo.toggled.connect(func(enabled):
        party_list.set_hide_solo(enabled)
        _sync_party_list())
    event_log.position = Vector2(36,490)
    event_log.add_theme_color_override("font_color",Color("f3e2ba"))
    event_log.add_theme_color_override("font_outline_color",Color("172028"))
    event_log.add_theme_constant_override("outline_size",5)
    root.add_child(event_log)
    town_hint = Style.label("",17,Style.GOLD)
    town_hint.position = Vector2(36,824)
    town_hint.add_theme_color_override("font_shadow_color",Color.BLACK)
    town_hint.add_theme_constant_override("shadow_offset_x",2)
    town_hint.add_theme_constant_override("shadow_offset_y",2)
    town_hint.hide()
    root.add_child(town_hint)
    var music_controls = HBoxContainer.new()
    music_controls.position = Vector2(1100,850)
    root.add_child(music_controls)
    var music_label = Label.new()
    music_label.text = "音樂"
    music_controls.add_child(music_label)
    var music_volume = HSlider.new()
    music_volume.custom_minimum_size.x = 210
    music_volume.max_value = 1.0
    music_volume.step = 0.01
    music_volume.value = native_music.volume
    music_volume.value_changed.connect(native_music.set_volume)
    music_controls.add_child(music_volume)
    root.add_child(journal)
    journal.configure(project_root)
    journal.command_requested.connect(_story_command)
    journal.replay_requested.connect(_play_story)
    canvas.add_child(story_scene)
    story_scene.configure(project_root)
    story_scene.finished.connect(_end_story)
    add_child(npcs)
    npcs.name = "TerritoryNpcs"
    root.add_child(guide)
    guide.camera = camera
    guide.native_to_world = _native_to_world
    guide.goto_requested.connect(_guide_goto)
    guide.travel_requested.connect(_guide_travel)
    guide.legacy_requested.connect(func(): journal.open_job(0))
    root.add_child(limit_hud)
    limit_hud.command_requested.connect(func(kind,args): _command(kind,args))
    canvas.add_child(scene_window)
    scene_window.configure(project_root)
    add_child(scene_interpreter)
    scene_interpreter.configure(project_root,scene_window)

# First journal line of the quest (TC text from the quest data) for the JournalAccept / JournalResult body.
func _quest_description(quest: Dictionary) -> String:
    var journal: Array = quest.get("text",{}).get("journal",[]) if quest.get("text") is Dictionary else []
    return QuestText.fill_entry(journal[0]) if not journal.is_empty() and journal[0] is Dictionary else ""

func _clear_panel(next_page: String) -> void:
    if next_page in ["characters","create"]:
        native_music.select_cue("system.character","")
    creation_environment.visible = next_page == "create"
    if creation_environment.visible:
        creation_environment.configure(project_root)
    creation_guide.hide()
    appearance_panel.hide()
    preview_turning=false
    preview_orbiting=false
    if page!=next_page: target_hud.clear_focus()
    page = next_page
    target_hud.hide()
    party_list.hide()
    backdrop.show()
    header.visible=next_page!="dungeon"
    status.show()
    tactics_menu.hide()
    for child in panel.get_children():
        panel.remove_child(child)
        child.queue_free()
    backdrop.reset_size()

func _label(text: String, parent: Node = panel) -> Label:
    var result = Label.new()
    result.text = text
    result.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    result.custom_minimum_size.x = 282
    parent.add_child(result)
    return result

func _button(text: String, action: Callable, parent: Node = panel) -> Button:
    var result = Style.button(text,Style.GOLD)
    result.pressed.connect(action)
    parent.add_child(result)
    return result

func _show_connect() -> void:
    _clear_panel("connect")
    _label("永久角色 · 局內構築 · 自動施法")
    _button("進入遊戲", _connect_authority)

func _connect_authority() -> void:
    status.text = "連線中…"
    var save_path = project_root + "/state/client-session.json"
    var saved = {}
    if FileAccess.file_exists(save_path):
        var parsed = JSON.parse_string(FileAccess.get_file_as_string(save_path))
        if parsed is Dictionary:
            saved = parsed
    var reply = await api.request("/api/session", {"resumeToken":saved.get("token",null)})
    if reply.is_empty():
        status.text = api.last_error
        return
    api.token = reply.get("token", "")
    var file = FileAccess.open(save_path,FileAccess.WRITE)
    if file != null:
        file.store_string(JSON.stringify({"token":api.token}))
    catalog = await api.request("/api/catalog")
    adventure = await api.request("/api/adventure")
    for ability in catalog.get("abilities",[]):
        abilities[ability.id] = ability
    await _show_characters()

func _show_characters() -> void:
    settlement_receipt.hide()
    character_id = ""
    state = {}
    _refresh_offers(null)
    journal.reset_character()
    if town != null: town.hide()
    town_hint.hide()
    _set_dungeon_environment(false)
    _clear_panel("characters")
    header.text = "冒險者"
    for id in actors.keys(): _remove_actor(id)
    if actor_scene != null: _actor("preview")
    camera.position = Vector3(5,3.5,7)
    camera.look_at(Vector3(0,1,0))
    var reply = await api.request("/api/characters")
    if not api.last_error.is_empty():
        status.text = api.last_error
        return
    _label("選擇冒險者")
    for career in reply.get("characters",[]):
        var id = str(career.characterId)
        var job = CareerDisplay.job(catalog,career.selectedJobId)
        var origin = CareerDisplay.town_name(CareerDisplay.origin(career))
        _button("%s　·　%s\n%s" % [career.displayName,job.get("name",career.selectedJobId),origin],_choose_character.bind(id))
    _button("建立角色",_show_create)
    status.text = ""

func _show_create() -> void:
    _clear_panel("create")
    creation_guide.configure(project_root,catalog.get("jobs",[]))
    preview_distance=2.65
    preview_closeup=false
    preview_yaw=.31
    preview_pitch=.076
    preview_height=.5
    preview_outfit_enabled=false
    preview_job=""
    preview_appearance=Colors.DEFAULT.duplicate()
    _frame_creation_model()
    header.text = "建立冒險者"
    var name_input = LineEdit.new()
    name_input.name = "CharacterName"
    name_input.placeholder_text = "角色名稱"
    name_input.max_length = 32
    panel.add_child(name_input)
    _label("初始職業")
    var jobs = OptionButton.new()
    jobs.name = "StarterJob"
    jobs.custom_minimum_size.y = 40
    for job in catalog.get("jobs",[]):
        var origin = job.get("startingTownId")
        if not origin is String or origin.is_empty(): continue
        jobs.add_item(str(job.name))
        jobs.set_item_metadata(jobs.item_count-1,job.id)
        jobs.set_item_icon(jobs.item_count-1,creation_guide.icon(job.id))
    var playable_count=jobs.item_count
    for entry in creation_guide.rows.values():
        if entry.group!="starter" or creation_guide.available.has(entry.id): continue
        jobs.add_item("%s　尚未開放"%entry.name)
        jobs.set_item_metadata(jobs.item_count-1,entry.id)
        jobs.set_item_icon(jobs.item_count-1,creation_guide.icon(entry.id))
        jobs.set_item_disabled(jobs.item_count-1,true)
    jobs.add_theme_constant_override("icon_max_width",28)
    panel.add_child(jobs)
    var city_preview:=TextureRect.new()
    city_preview.name="OriginDistrict"
    city_preview.custom_minimum_size=Vector2(270,90)
    city_preview.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    city_preview.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_COVERED
    city_preview.mouse_filter=Control.MOUSE_FILTER_IGNORE
    panel.add_child(city_preview)
    var city_images: Dictionary={}
    var origin_label = _label("")
    origin_label.name = "OriginPreview"
    origin_label.modulate = Style.GOLD
    var role_label=_label("")
    role_label.name="CareerPath"
    role_label.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
    role_label.custom_minimum_size.x=270
    var starting_spells = HBoxContainer.new()
    starting_spells.name = "StartingSpells"
    starting_spells.add_theme_constant_override("separation",8)
    panel.add_child(starting_spells)
    var height_label=_label("身高　50")
    var height:=HSlider.new()
    height.name="CharacterHeight"
    height.min_value=0
    height.max_value=100
    height.step=1
    height.value=50
    height.value_changed.connect(func(value):
        preview_height=value/100.0
        height_label.text="身高　%d"%int(value)
        if actors.has("preview"): _set_actor_height(actors.preview,preview_height))
    panel.add_child(height)
    var looks=_button("調整外觀",func():
        creation_guide.hide()
        _set_creation_closeup(true)
        appearance_panel.open(preview_appearance))
    looks.name="CustomizeAppearance"
    var preview_controls:=HBoxContainer.new()
    panel.add_child(preview_controls)
    var pose=_button("預覽動作",func():
        var model=actors.get("preview")
        if is_instance_valid(model):
            var player=model.get_node(model.get_meta("animation_player_path"))
            _play(model,"idle" if player.current_animation=="move_forward" else "move_forward"),preview_controls)
    pose.size_flags_horizontal=Control.SIZE_EXPAND_FILL
    pose.name="PreviewPose"
    pose.tooltip_text="左鍵拖曳旋轉鏡頭，右鍵拖曳轉動角色，滾輪縮放。"
    var framing=_button("臉部近看",func(): _set_creation_closeup(not preview_closeup),preview_controls)
    framing.name="PreviewFraming"
    framing.size_flags_horizontal=Control.SIZE_EXPAND_FILL
    var outfit_button=Button.new()
    outfit_button.name="PreviewOutfit"
    outfit_button.text="特職試穿"
    outfit_button.tooltip_text="預覽目前職業的特職裝備"
    outfit_button.toggle_mode=true
    outfit_button.size_flags_horizontal=Control.SIZE_EXPAND_FILL
    preview_controls.add_child(outfit_button)
    outfit_button.toggled.connect(func(enabled: bool):
        preview_outfit_enabled=enabled
        if actors.has("preview"):
            var actor=_actor("preview",actors.preview.get_meta("display_weapon",""))
            _frame_creation_weapon(actor))
    var select_job = func(index: int):
        if index<0 or index>=playable_count: return
        var job = CareerDisplay.job(catalog,str(jobs.get_item_metadata(index)))
        preview_job=job.id
        var preview=_actor("preview",job.starterEquipmentId)
        _frame_creation_weapon(preview)
        preview.rotation.y=0
        origin_label.text = "出生城鎮　" + CareerDisplay.town_name(job.startingTownId)
        if not city_images.has(job.startingTownId):
            var file=project_root.path_join("state/conversion-cache/towns/%s/district-preview.png"%job.startingTownId)
            if FileAccess.file_exists(file):
                city_images[job.startingTownId]=ImageTexture.create_from_image(Image.load_from_file(file))
        city_preview.texture=city_images.get(job.startingTownId)
        city_preview.visible=city_preview.texture!=null
        var entry: Dictionary=creation_guide.rows.get(job.id,{})
        role_label.text="%s　→　%s"%[entry.get("role",""),creation_guide.profession_names(entry.get("advancesTo",[]))] if not entry.is_empty() else ""
        for child in starting_spells.get_children():
            starting_spells.remove_child(child)
            child.queue_free()
        for build in catalog.get("builds",[]):
            if job.id not in build.get("jobIds",[]): continue
            for id in build.get("startingAbilityIds",[]):
                if not abilities.has(id): continue
                var ability = abilities[id]
                var name = str(ability.get("name",id))
                var icon = Style.icon(presentation.icon(id),32,presentation.color(ability),name.left(1))
                icon.tooltip_text = presentation.describe(ability,0)
                starting_spells.add_child(icon)
                starting_spells.add_child(Style.label(name,16))
            break
    jobs.item_selected.connect(select_job)
    var guide_button=_button("職業圖鑑",func():
        if appearance_panel.visible:
            appearance_panel.hide()
            _set_creation_closeup(false)
        if creation_guide.visible: creation_guide.hide()
        else: creation_guide.open_job(str(jobs.get_item_metadata(jobs.selected))) )
    guide_button.name="JobGuideToggle"
    for connection in creation_guide.starter_selected.get_connections():
        creation_guide.starter_selected.disconnect(connection.callable)
    creation_guide.starter_selected.connect(func(id):
        for i in playable_count:
            if jobs.get_item_metadata(i)==id:
                jobs.select(i)
                select_job.call(i)
                creation_guide.hide()
                break)
    var submit = _button("建立並進入",func(): _create_character(name_input.text.strip_edges(),str(jobs.get_selected_metadata())))
    submit.name = "CreateCharacter"
    submit.disabled = true
    name_input.text_changed.connect(func(value): submit.disabled=playable_count==0 or value.strip_edges().is_empty())
    if playable_count > 0:
        jobs.select(0)
        select_job.call(0)
    else:
        origin_label.text = "尚未取得可建立的職業"
    _button("返回",_show_characters)

func _create_character(display_name: String, job_id: String = "THM") -> void:
    if display_name.is_empty():
        status.text = "請輸入角色名稱"
        return
    var submit = panel.get_node_or_null("CreateCharacter")
    if submit != null: submit.disabled = true
    var appearance=preview_appearance.duplicate()
    appearance.height=preview_height
    var reply = await api.request("/api/characters",{"requestId":api.operation_id(),"name":display_name,"jobId":job_id,"appearance":appearance})
    if reply.has("career"):
        await _choose_character(reply.career.characterId)
    else:
        if is_instance_valid(submit): submit.disabled = false
        status.text = api.last_error

func _choose_character(id: String) -> void:
    duty_completion.reset()
    settlement_receipt.hide()
    journal.reset_character()
    character_id = id
    town_panel_signature = ""
    town_position = SafeTown.SPAWN
    town_station = ""
    town_route_id = ""
    _remove_actor("preview")
    stream.follow(id)
    var reply = await api.request("/api/state?characterId=" + id.uri_encode())
    if reply.has("character"):
        _apply_state(reply)
    elif character_id == id:
        status.text = api.last_error

func _command(kind: String,args: Dictionary = {}) -> void:
    var reply = await api.request("/api/command",{"requestId":api.operation_id(),"characterId":character_id,"kind":kind,"args":args})
    if reply.has("state"):
        _apply_state(reply.state)
        if kind=="jump" and not reply.get("accepted",false):
            if reply.reason=="bound": status.text="束縛中無法跳躍。"
            return
        status.text = "" if reply.get("accepted",false) else Authority.reason_text(str(reply.get("reason","操作未接受")))
    elif not api.last_error.is_empty():
        status.text = api.last_error

# The intent of a move command counts from the moment its request leaves, not from when it was queued behind
# an earlier move on the same lane (automated checks and the perf probe issue unawaited moves).
func _on_dispatched(path: String,body) -> void:
    if path != "/api/command" or not body is Dictionary or str(body.get("kind","")) not in ["move","field-move"]: return
    var args: Dictionary = body.get("args",{})
    var kind := str(body.kind)
    commanded_intent = Vector3(float(args.get("x",0)),float(args.get("y",0)),float(args.get("z",0))).limit_length(1.0) if kind=="move" else Vector3(clampf(float(args.get("x",0)),-1,1),clampf(float(args.get("y",0)),-1,1),clampf(float(args.get("z",0)),-1,1))
    commanded_at = _seconds()

# Real-time movement sender: at most one move request is in flight. While it is pending only the latest
# input is remembered; when the reply (or failure/timeout) arrives that latest input is sent.
# The round trip tells the predictor how long the authority needs before held input shows in its motion.
func _send_move(kind: String,args: Dictionary) -> void:
    move_latest = {"kind":kind,"args":args}
    if move_in_flight: return
    move_in_flight = true
    while move_latest != null:
        var next: Dictionary = move_latest
        move_latest = null
        var sent_at := _seconds()
        await _command(next.kind,next.args)
        predictor.input_delay = lerpf(predictor.input_delay,clampf(_seconds()-sent_at,0.0,1.0),0.2)
    move_in_flight = false

func _leave_duty(field:bool)->void:
    if leave_request_pending or page!="dungeon" or not state.character.run is Dictionary:return
    var run=state.character.run
    if not run.phase in ["completed","failed"]:return
    if field:await _confirm_duty_leave(run.id,character_id)
    else:duty_completion.ask(run.id,character_id)

func _confirm_duty_leave(run_id:String,owner:String)->void:
    var run=state.get("character",{}).get("run")
    if leave_request_pending or character_id!=owner or page!="dungeon" or not run is Dictionary or run.id!=run_id or not run.phase in ["completed","failed"]:return
    leave_request_pending=true
    await _command("settle",{"runId":run_id})
    leave_request_pending=false

func _poll() -> void:
    if polling or character_id.is_empty():
        return
    polling = true
    var reply = await api.request("/api/state?characterId=" + character_id.uri_encode())
    polling = false
    if reply.has("character"):
        _apply_state(reply)
    elif not api.last_error.is_empty():
        status.text = api.last_error

func _apply_state(incoming: Dictionary) -> void:
    if incoming.character.career.characterId != character_id: return
    if state.has("character") and incoming.character.career.characterId == state.character.career.characterId:
        var old_revision = int(state.character.get("revision",0))
        var new_revision = int(incoming.character.get("revision",0))
        if new_revision < old_revision or (new_revision == old_revision and int(incoming.get("serverTick",0)) < int(state.get("serverTick",0))):
            return
    QuestText.player_name = str(incoming.character.career.get("displayName",""))   # the player-name macro of quest text (QuestText.gd)
    var previous_run=state.get("character",{}).get("run")
    var next_run=incoming.character.get("run")
    var receipt=incoming.get("lastSettlement")
    var is_ordinary=next_run is Dictionary and adventure.get("routes",[]).any(func(r): return r.routeId==next_run.dungeonId)
    duty_completion.observe(previous_run,next_run,is_ordinary)
    if next_run is Dictionary:
        settlement_receipt.hide()
    elif previous_run is Dictionary and receipt is Dictionary and receipt.runId==previous_run.id and receipt.characterId==character_id:
        settlement_receipt.present(receipt,adventure,catalog,_route_info(receipt.dungeonId),presentation,abilities)
    state = incoming
    _ingest_motion(incoming)
    # Leaving the full-territory town hands music back to the legacy field/duty selection.
    if native_music.territory_mode and _mode(incoming)!="town" and not incoming.get("world") is Dictionary:
        native_music.leave_territory()
    var music_began := Time.get_ticks_usec()
    native_music.update_state(state)
    _timed("music",music_began)
    var refresh_began := Time.get_ticks_usec()
    _refresh()
    _timed("refresh",refresh_began)

# Where the own character is drawn (feet): the mount's while riding in the field world, otherwise the actor's.
func _own_draw_position() -> Vector3:
    return world_mounts.drawn_position(character_id)

func _refresh() -> void:
    var career = state.character.career
    if not _in_world() and not world_mounts.mounts.is_empty(): world_mounts.clear()
    job_hud.job_catalog=catalog
    journal.sync_data(adventure,catalog,state,story_scene.entries)
    var in_story_page: bool = page=="town" or _in_world() or _mode(state)=="town"
    guide.visible = in_story_page and not story_scene.playing
    if in_story_page:
        guide.sync(state.get("quests"))
        _cancel_stale_interaction()
    else:
        guide.sync(null)
    var run = state.character.get("run")
    var location = _mode(state)
    if location!="field" and field_world!=null:
        var next_route=str(run.get("dungeonId","")) if run is Dictionary else ""
        var field_route=next_route.begins_with("field-hunt.") or next_route.begins_with("field-horde.")
        if field_route and next_route.get_slice(".",1)==str(int(field_world.zone.id)):
            field_world.set_combat_mode(true)
        else:
            field_world.clear_riders()
            field_world.queue_free()
            field_world=null
    if location=="field" and state.get("field") is Dictionary:
        if field_world==null or field_world.in_combat:
            _clear_panel("field")
            journal.hide()
            if town!=null: town.hide()
            if scene_map!=null: scene_map.hide()
            for node in [town_hint,encounter_view,target_list,job_hud,native_gauge,upgrades,intermission]: node.hide()
            spell_effects.clear()
            event_log.text=""
            hud.text=""
            var zones=adventure.get("fields",[]).filter(func(z):return int(z.id)==int(state.field.zoneId))
            if zones.is_empty(): return
            if field_world==null:
                _set_dungeon_environment(false)
                field_world=preload("FieldExploration.gd").new()
                add_child(field_world)
                field_world.build(self,zones[0])
            else:
                field_world.set_combat_mode(false)
        var field_began := Time.get_ticks_usec()
        field_world.refresh(state.field,career)
        _timed("fieldRefresh",field_began)
        if not target_hud.focus_id.is_empty():
            target_hud.refresh_focus(_field_target_row(target_hud.focus_id),0)
        job_hud.update_field(career,bool(state.field.get("autoBattle",true)))
        _sync_party_list()
        return
    if location == "town":
        var origin = CareerDisplay.origin(career)
        if page != "town" or town == null or town.origin_town_id != origin: _enter_town(origin)
        _refresh_town_menu(career)
    elif page != "dungeon" or _world_territory_swapped():
        # A field-to-field change (territory-go, an exit) keeps page "dungeon": the streamed scene of the old bg must be replaced
        # (cl-6: s1f1 -> w1f3 left the La Noscea terrain streaming under a party standing at Eastern Thanalan coordinates).
        if page == "dungeon":
            for actor_node in actors.values():
                if actor_node.has_meta("combat_placed"): actor_node.remove_meta("combat_placed")
            field_lights = null
        journal.hide()
        _clear_panel("dungeon")
        if town != null: town.hide()
        town_hint.hide()
        town_panel_signature = ""
        var route = _world_route() if _in_world() else _route_info(str(run.get("dungeonId",""))) if run is Dictionary else {}
        var load_began := Time.get_ticks_usec()
        _load_dungeon(route)
        _timed("loadDungeon",load_began)
        var route_content = route.get("content")
        header.text = str(route_content.get("routeName","副本")) if route_content is Dictionary else "副本"
        if str(route.get("sceneKey","")) == "job-trial": header.text = "職業試煉"
        if str(route.get("sceneKey","")) == "field-horde": header.text = "野外怪潮"
        tactical_signature = ""
        var field_encounter = str(route.get("sceneKey","")) in ["field-hunt","field-horde"]
        if _in_world():
            settle_button = _button("返回%s" % _leave_destination_name(),_leave_world)
        else:
            settle_button = _button("結算並返回" if field_encounter else "退出任務",_leave_duty.bind(field_encounter))
        settle_button.name="SettleRun"
    if _in_world():
        _refresh_world_ui()
    elif location == "dungeon" and is_instance_valid(settle_button):
        settle_button.visible = run is Dictionary and str(run.get("phase","")).to_lower() in ["completed","failed"]
        backdrop.visible=settle_button.visible or not status.text.is_empty()
        status.visible=not status.text.is_empty()
    else: status.show()
    hud.text = ""
    if run is Dictionary:
        hud.text = "局內 Lv.%d    EXP %d" % [run.get("level",1),run.get("experience",0)]
    var combat = state.get("combat")
    if combat is Dictionary:
        var route = _route_info(str(run.get("dungeonId","")))
        if _is_sastasha(route):
            _load_sastasha(_sastasha_room(route,combat))
        for stage in route.get("stages",[]):
            if stage.id == combat.encounterId:
                hud.text = str(stage.name) + "    " + hud.text
                if route.get("sceneKey")=="field-horde":
                    var enemies=combat.get("enemies",[])
                    var remaining=enemies.filter(func(e): return e.health>0).size()
                    hud.text="第 %d / %d 波　　剩餘 %d / %d　　局內 Lv.%d" % [route.stages.find(stage)+1,route.stages.size(),remaining,enemies.size(),run.get("level",1)]
                break
        var began := Time.get_ticks_usec()
        _refresh_combat(combat)
        _timed("refreshCombat",began)
        if _in_world(): world_mounts.sync(state.world)
    else:
        spell_effects.clear()
        for id in actors.keys():
            if id != character_id and not (location=="town" and str(id).begins_with("town:")):
                _remove_actor(id)
        var weapon = str(career.get("equipment",{}).get("weapon",""))
        var player=_actor(character_id,weapon)
        FootJumpMotion.sync(player,state.get("townJump") if location=="town" else null)
        if location=="town" and town != null and town.has_method("apply_territory") and page=="town":
            # A server transfer (130 <-> 131) or a changed station point; the scene follows territoryId.
            if town.apply_territory(state.get("territory")):
                town_position = town.spawn_position()
                orbit.place(camera,town_position,town.camera_offset(false),TOWN_LOOK)
                town_station = ""
                _enter_town_music()
        FootJumpMotion.place(player,town_position if location=="town" else Vector3.ZERO,false)
        if scene_map != null:
            scene_map.visible = false
        encounter_view.visible = false
        job_hud.visible = false
        native_gauge.visible = false
        target_hud.hide()
        target_list.visible = false
        if player.has_meta("combat_placed"): player.remove_meta("combat_placed")
        warning_nodes.clear()
        for child in warnings_root.get_children():
            child.queue_free()
        for child in resolved_warnings_root.get_children():
            child.queue_free()
    var offers_began := Time.get_ticks_usec()
    _refresh_offers(run)
    _timed("offers",offers_began)
    var party_began := Time.get_ticks_usec()
    _sync_party_list()
    _timed("partyList",party_began)

func _timed(section: String,began: int) -> void:
    perf_sections[section] = float(perf_sections.get(section,0.0))+(Time.get_ticks_usec()-began)/1000.0

func _sync_party_list() -> void:
    if page not in ["field","town","dungeon"] or not state.has("character"): return
    var run=state.character.get("run")
    var shareable=run is Dictionary and run.get("phase")=="active" and adventure.get("routes",[]).any(func(route):return route.routeId==run.dungeonId)
    tactics_menu.set_party_code(str(state.partyId) if shareable and state.get("partyId") else "")
    var cover=backdrop.get_global_rect() if backdrop.visible else Rect2()
    party_list.update_list(state.character.career,state.get("members",[]),state.get("combat"),cover)
    tactics_menu.hide_solo.set_pressed_no_signal(party_list.hide_solo)
    var below: Vector2 = party_list.position+Vector2(0,party_list.size.y+8) if party_list.visible else party_list.position
    limit_hud.update_from(state.get("combat"),state.character.career,character_id,abilities,below)

func _choose_party_member(id:String) -> void:
    if state.get("combat") is Dictionary:
        var living=state.combat.actors.any(func(a):return a.id==id and a.health>0)
        if not living: return
        party_target=id if id!=character_id else ""
        for actor in state.combat.actors:
            if actor.id==character_id:_refresh_tactical(actor)
    party_list.focus_id=id
    _sync_party_list()

func _enter_town(origin: String) -> void:
    # A streamed field or duty territory is released on returning to town (meshes; textures stay cached).
    if scene_map != null and not dungeon_bg.is_empty():
        remove_child(scene_map)
        scene_map.queue_free()
        scene_map = null
        dungeon_stream = null
        dungeon_collision = null
        dungeon_bg = ""
        dungeon_binding = {}
        scene_key = ""
    scene_cover.finish("left")
    world_music_entered = false
    encounter_view.extra_rows = []
    if town != null and town.origin_town_id != origin:
        remove_child(town)
        town.queue_free()
        town = null
    if town == null:
        # Ul'dah is the full original territory (130/131 streamed, PCB collision); the other starting cities
        # keep the cropped SafeTown district until their territories are built.
        TerritoryTown.load_served(project_root)
        var served_here := int(state.territory.get("territoryId",0)) if state.get("territory") is Dictionary else 0
        var use_territory := (origin == "uldah" and TerritoryTown.available(project_root)) or (served_here != 0 and TerritoryTown.can_show(project_root,served_here))
        town = TerritoryTown.new() if use_territory else SafeTown.new()
        add_child(town)
        if use_territory: town.build(project_root,origin,served_here if served_here != 0 else 130)
        else: town.build(project_root,origin)
    _set_dungeon_environment(false)
    if town.has_method("apply_territory"): town.apply_territory(state.get("territory"))
    town.reset_arrival()
    town_gate_requested=false
    town_position = town.spawn_position()
    town_station = ""
    orbit.occlusion = town.camera_occlusion if town.has_method("camera_occlusion") else func(_look: Vector3, eye: Vector3) -> Vector3: return eye
    _enter_town_music()
    if town_environment == null:
        town_environment = preview_environment.duplicate(true)
        var sky = Sky.new()
        var sky_material = ProceduralSkyMaterial.new()
        sky_material.sky_top_color = Color("557d9a")
        sky_material.sky_horizon_color = Color("c0c6b3")
        sky_material.ground_horizon_color = Color("b1b6a2")
        sky_material.ground_bottom_color = Color("62705f")
        sky.sky_material = sky_material
        town_environment.sky = sky
        town_environment.background_mode = Environment.BG_SKY
        town_environment.ambient_light_color = Color("bcc5cf")
        town_environment.ambient_light_energy = 0.42
    NativeEnvironment.configure_town_fog(town_environment,origin,project_root+"/config/towns/daylight.json")
    view_environment.environment = town_environment
    preview_light.light_energy = 0.94
    if town is TerritoryTown: preload("TerritoryLights.gd").apply_environment(town_environment,preview_light,project_root+"/config/towns/daylight.json","uldah",false)   # sun energy from the ENVB noon record
    if town is TerritoryTown: preload("WorldClock.gd").attach_town(town,town_environment,preview_light,project_root)   # Eorzea time look of w1t1/w1t2 (docs "Time of day"); F6/F7/F8 debug keys
    preview_light.shadow_enabled = true
    town.show()
    town_hint.show()
    event_log.text = ""
    orbit.place(camera,town_position,town.camera_offset(false),TOWN_LOOK)

# Position-driven territory music (NativeMusic.enter_territory / update_listener; docs/territory-music.md)
# for the full-territory town; the cropped towns keep the legacy town cue.
func _enter_town_music() -> void:
    if town != null and town.has_method("update") and not town.current().is_empty():
        if not native_music.enter_territory(str(town.current().bg),int(town.current_id)): return
        native_music.update_listener(town_position+town.origin,false)
    elif native_music.territory_mode:
        native_music.leave_territory()

func _refresh_town_menu(career: Dictionary) -> void:
    # Each job's last route is preselected (career.routeByJob), unless the player already chose another one here.
    if town_route_id.is_empty():
        var last_route := str(career.get("routeByJob",{}).get(str(career.get("selectedJobId","")),""))
        if not last_route.is_empty() and adventure.get("routes",[]).any(func(r): return str(r.routeId)==last_route): town_route_id=last_route
    var signature = JSON.stringify([career,town_station,town_route_id,state.get("mainScenario"),town.current_id if town != null and "current_id" in town else 0,guide.visible])
    if page == "town" and signature == town_panel_signature: return
    town_panel_signature = signature
    var previous_gear={}
    if page=="town" and town_station=="gear":
        for section in panel.find_children("*","VBoxContainer",true,false):
            if section.get_script()==preload("GearRoom.gd"):
                previous_gear={"category":section.category.selected,"slot":section.slot_filter.get_selected_metadata(),
                    "item":section.selection.get_selected_metadata() if section.selection.selected>=0 else null}
                break
    _clear_panel("town")
    # The place the character stands in (the served territory's TC PlaceName), not the birth city.
    var city = CareerDisplay.town_name(CareerDisplay.origin(career))
    if town != null and town.has_method("territory_name") and _town_authority():
        var here_name: String = town.territory_name()
        if not here_name.is_empty(): city = here_name
    header.text = city
    if not town_station.is_empty():
        var title = town.station_title(town_station) if town.has_method("station_title") else str(town.residents.get(town_station,{}).get("title",""))
        header.text = town.resident_name(town_station)
        if not title.is_empty(): header.text += " · " + title
    town.show_station_labels(town_station)
    var menu = TownMenu.new()
    menu.presentation=presentation
    menu.hide_legacy_hint = state.get("quests") is Dictionary
    panel.add_child(menu)
    menu.command_requested.connect(func(kind,args): _command(kind,args))
    menu.route_requested.connect(_select_town_route)
    menu.party_code_edited.connect(func(): status.text="")
    menu.back_requested.connect(func():
        town_station = ""
        _refresh_town_menu(state.character.career))
    menu.build(adventure,career,catalog,town_station,town_route_id,town.resident_name("quest"),town.resident_name("route"))
    if menu.build_choice!=null:
        _load_town_builds(menu.build_choice,town_route_id)
    if not previous_gear.is_empty():
        for section in menu.get_children():
            if section.get_script()==preload("GearRoom.gd"): section.restore_selection(previous_gear)
    if town_station=="route" and 65781 in journal.completed:
        for zone in adventure.get("fields",[]):
            var local=str(zone.cityId)==CareerDisplay.origin(career)
            if not local:
                _button("前往%s" % zone.name,_command.bind("field-enter",{"zoneId":int(zone.id)})).name="FieldGate"+str(int(zone.id))
    if not town_station.is_empty() and town_station!="aetheryte" and town_station!="aethernet":
        var npc = int(town.server_stations.get(town_station,{}).get("npcId",0)) if "server_stations" in town else 0
        if npc==0: npc = int(town.residents.get(town_station,{}).get("baseId",0))
        var match_id = journal.station_quest(npc)
        if match_id:
            var speak = _button("交談 · "+("職業任務" if match_id<0 else "主線任務"),journal.open_station.bind(npc,match_id))
            speak.name="TalkQuestContact"
    if town_station == "gear":
        for promotion in catalog.get("jobQuests",[]):
            if promotion.kind!="promotion" or promotion.baseJobId!=career.selectedJobId or promotion.targetJobId in career.get("unlockedJobs",[]): continue
            if CareerDisplay.level(career,catalog,career.selectedJobId)>=int(promotion.requiredLevel):
                _button("查看職業任務 · "+str(promotion.name),journal.open_job.bind(int(promotion.questId)))
        for job_id in career.get("unlockedJobs",[]):
            if job_id != career.selectedJobId:
                var next_job = CareerDisplay.job(catalog,job_id)
                _button("切換" + str(next_job.get("name",job_id)),_command.bind("job-select",{"jobId":job_id}))
    if town_station.is_empty():
        var tracked = guide.tracker_text()
        if not tracked.is_empty() and not guide.visible: _label(tracked)   # the tracker (top right) shows it; once is enough
        var open = _button("任務日誌　J",guide.toggle_window)
        open.name="OpenJournal"
        _button("更換角色",_show_characters)

func _story_command(kind: String,args: Dictionary,cut_id: int) -> void:
    if page!="town": return
    if kind=="enter":
        await _command(kind,args)
        return
    var acting_character=character_id
    var reply=await api.request("/api/command",{"requestId":api.operation_id(),"characterId":acting_character,"kind":kind,"args":args})
    if character_id!=acting_character: return
    if reply.has("state"): _apply_state(reply.state)
    var messages={"main-scenario-npc":"請先前往指定對象。","job-quest-not-ready":"尚未完成職業任務目標。"}
    if not reply.get("accepted",false):
        var reason=str(reply.get("reason",api.last_error))
        status.text=str(messages.get(reason,reason))
        return
    status.text=""
    if cut_id: _play_story(cut_id)

func _play_story(cut_id: int) -> void:
    if page!="town": return
    if story_scene.begin(cut_id,town,camera):
        ui_root.hide()
        for marker in town.markers.values(): marker.hide()
    else: status.text="這段過場尚無可播放的本地演出。"

func _end_story(_skipped: bool) -> void:
    ui_root.show()
    if is_instance_valid(town): town.show_station_labels(town_station)

func _load_town_builds(choice: Node,route_id: String) -> void:
    var reply=await api.request("/api/build-previews?characterId="+character_id.uri_encode()+"&routeId="+route_id.uri_encode())
    if is_instance_valid(choice) and choice.is_inside_tree():choice.set_previews(reply)

func _select_town_route(route_id: String) -> void:
    town_route_id = route_id
    _refresh_town_menu(state.character.career)

func _open_town_station() -> bool:
    var id: String = town.nearest_station(town_position)
    if id.is_empty(): return false
    town_station = id
    town.greet(id)
    _refresh_town_menu(state.character.career)
    if id in ["aetheryte","aethernet"]: _open_aethernet_menu()
    return true

# Town aethernet (state.territory.aethernet: crystal 9 and shards 33/34): a SelectString window listing the other points; the
# choice is the authority's `town-aethernet {aetheryteId}`, a refusal is one line in the status label (Authority.reason_text).
var aethernet_menu_open := false
var aethernet_log: Array = []          # evidence: {ms, from, to, accepted, reason}
func _open_aethernet_menu() -> void:
    if aethernet_menu_open or scene_interpreter.running or town==null or not town.has_method("aethernet_here"): return
    if not _travel_state().get("aetherytes",[]).is_empty():       # attuned aetherytes elsewhere: one list with the fee shown
        await _open_teleport_menu(true)
        return
    var here: int = town.aethernet_here()
    var targets: Array = town.aethernet_targets(here)
    if targets.is_empty():
        status.text = "這裡沒有可前往的其他乙太之光。"
        return
    var names: Array = targets.map(func(p): return str(p.name))
    names.append("取消")
    aethernet_menu_open = true
    var index: int = await scene_window.ask("","乙太之光網路\n要前往哪裡？",names,names.size()-1,"select",{},names.size()-1)
    aethernet_menu_open = false
    if index >= targets.size() or page!="town": return
    var target_id := int(targets[index].id)
    var reply = await api.request("/api/command",{"requestId":api.operation_id(),"characterId":character_id,"kind":"town-aethernet","args":{"aetheryteId":target_id}})
    var accepted := bool(reply.get("accepted",false))
    aethernet_log.append({"ms":Time.get_ticks_msec(),"from":here,"to":target_id,"accepted":accepted,"reason":str(reply.get("reason",api.last_reason)),"message":api.last_error})
    if reply.has("state"): _apply_state(reply.state)
    status.text = "" if accepted else Authority.reason_text(str(reply.get("reason",api.last_error if not api.last_error.is_empty() else "乙太之光網路沒有回應")))

func _input(event: InputEvent) -> void:
    # While a quest scene plays its window takes Space, Tab, A and clicks (SceneWindow._unhandled_input).
    if scene_interpreter.running and (event is InputEventKey or event is InputEventMouseButton): return
    if page=="create" and is_instance_valid(actors.get("preview")):
        if event is InputEventMouseButton:
            var over_menu=backdrop.get_global_rect().has_point(event.position) or (creation_guide.visible and creation_guide.get_global_rect().has_point(event.position)) or (appearance_panel.visible and appearance_panel.get_global_rect().has_point(event.position))
            if event.button_index==MOUSE_BUTTON_LEFT:
                preview_orbiting=event.pressed and not over_menu
            elif event.button_index==MOUSE_BUTTON_RIGHT:
                preview_turning=event.pressed and not over_menu
            elif event.pressed and not over_menu and event.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
                var amount:=.08 if preview_closeup else .30
                preview_distance=clampf(preview_distance+(-amount if event.button_index==MOUSE_BUTTON_WHEEL_UP else amount),.38 if preview_closeup else 2.2,1.4 if preview_closeup else 5.0)
                _frame_creation_model()
        elif event is InputEventMouseMotion and preview_turning:
            actors.preview.rotate_y(event.relative.x*.012)
        elif event is InputEventMouseMotion and preview_orbiting:
            preview_yaw-=event.relative.x*.009
            preview_pitch=clampf(preview_pitch+event.relative.y*.007,-.35,1.0)
            _frame_creation_model()
    if event is InputEventKey and event.physical_keycode==KEY_SPACE:
        if not event.pressed:
            jump_key_down=false
            return
        if event.echo or jump_key_down: return
        jump_key_down=true
        if page in ["town","field","dungeon"] and not story_scene.playing and not journal.visible and not upgrades.blocks_play() and not intermission.visible:
            if get_viewport().gui_get_focus_owner() is LineEdit: return
            if page=="town" and not town_station.is_empty(): return
            if page=="field" and (field_world==null or field_world.travel_open or field_world.engaging): return
            if page=="dungeon" and (tactics_menu.visible or target_hud.popup.visible): return
            if page=="dungeon" and state.character.get("run",{}).get("phase")!="active": return
            if not actors.has(character_id): return
            if page=="field":
                var people=state.field.people.filter(func(p):return p.id==character_id)
                if people.is_empty() or people[0].driver!=null or float(people[0].altitude)>0: return
                var vehicle=field_world.vehicles.get(character_id)
                if vehicle!=null and FootJumpMotion.airborne(vehicle) and not state.field.flightUnlocked: return
            if FootJumpMotion.airborne(actors[character_id]): return
            var args={"automaticTakeoff":field_world.automatic_takeoff} if page=="field" else {}
            _command("jump",args)
            get_viewport().set_input_as_handled()
            return
    if page in ["dungeon","field"] and event is InputEventKey and event.pressed and not event.echo:
        if (event.physical_keycode==KEY_F and event.shift_pressed) or event.physical_keycode==KEY_F10:
            get_viewport().set_input_as_handled()
            if story_scene.playing or journal.visible or tactics_menu.visible or upgrades.blocks_play() or (intermission.visible and intermission.choice_status=="pending"): return
            if get_viewport().gui_get_focus_owner() is LineEdit: return
            if page=="field" and (field_world==null or field_world.travel_open or field_world.engaging): return
            if event.physical_keycode==KEY_F10: _select_focus_target()
            else: _set_focus_target(true)
            return
    if page=="dungeon" and event is InputEventKey and event.pressed and not event.echo and event.physical_keycode==KEY_TAB:
        if tactics_menu.visible or target_hud.popup.visible or upgrades.blocks_play(): return
        _cycle_combat_target(-1 if event.shift_pressed else 1)
        get_viewport().set_input_as_handled()

# Native world position of the own character (town: town_position + origin; field: drawn position + map_center).
func _own_native_position() -> Vector3:
    if page=="town" and town!=null and "origin" in town: return town_position+town.origin
    if _in_world(): return _own_draw_position()+map_center
    return Vector3.ZERO

# Opens the manifest of the territory the player stands in and streams its NPCs around the player.
func _update_npcs() -> void:
    var bg := ""
    var offset := Vector3.ZERO
    var here := Vector3.ZERO
    var listed = null                      # the authority's npcs of this territory (null: none sent)
    if page=="town" and town!=null and "current_id" in town and _town_authority() and not bool(town.get("loading")) and actors.has(character_id):
        bg = TerritoryTown.bg_for(int(town.current_id))
        offset = town.origin
        here = town_position+town.origin
        listed = state.territory.get("npcs") if state.get("territory") is Dictionary else null
    elif page=="dungeon" and _in_world() and not scene_cover.active and actors.has(character_id):
        bg = str(state.world.get("bgName",""))
        offset = map_center
        here = _own_draw_position()+map_center
        listed = state.world.get("npcs")
    if bg != npcs.bg or (not bg.is_empty() and npcs.manifest_due()):
        if bg.is_empty(): npcs.close()
        else: npcs.open(project_root,bg)       # no manifest: the authority's placements are shown as name plates only (reopened when the file appears)
    if not bg.is_empty():
        npcs.set_origin(offset)
        npcs.set_server_list(listed)
        npcs.update(here)
        if page=="town" and town!=null and town.has_method("adopt_original_npcs"):
            if not town.npc_lookup.is_valid(): town.npc_lookup = npcs.node_for
            town.adopt_original_npcs()

func _talk_nearest() -> void:
    var id: int = npcs.nearest(_own_native_position(),TALK_RANGE)
    if id != 0: talk_to(id)

var interaction_busy := false
var interaction_applied: Array = []          # evidence: `applied` of the last scene-result
var cancelled_tokens: Dictionary = {}
var toast_label: Label
var toast_serial := 0

# One-line notice at the top centre (quest accepted, reward, refusal); fades after `seconds`.
func toast(text: String,seconds: float = 5.0) -> void:
    if text.is_empty(): return
    if toast_label == null:
        toast_label = Style.label("",18,Style.GOLD)
        toast_label.name = "Toast"
        toast_label.set_anchors_preset(Control.PRESET_CENTER_TOP)
        toast_label.anchor_left = .5
        toast_label.anchor_right = .5
        toast_label.offset_left = -420
        toast_label.offset_right = 420
        toast_label.offset_top = 128
        toast_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
        toast_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
        toast_label.add_theme_color_override("font_outline_color",Color("141820"))
        toast_label.add_theme_constant_override("outline_size",6)
        toast_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
        ui_root.add_child(toast_label)
    toast_serial += 1
    var mine := toast_serial
    toast_label.text = text
    toast_label.show()
    await get_tree().create_timer(seconds).timeout
    if mine == toast_serial and is_instance_valid(toast_label): toast_label.hide()

func talk_to(instance_id: int) -> void:
    if scene_interpreter.running or aethernet_menu_open or interaction_busy or scene_cover.active: return
    if page=="town" and town!=null and bool(town.get("loading")): return
    interaction_busy = true
    var interaction: Dictionary = await _interact(instance_id)
    if interaction.is_empty():
        status.text = interaction_message
        toast(interaction_message)
        interaction_busy = false
        return
    await _play_interaction(interaction,instance_id)
    interaction_busy = false

# ---------------------------------------------------------------- NPC interaction (the one place that talks to the authority)
# Server contract (docs/server-v31.md "NPC interaction and quest scenes", implemented):
#   npc-interact {instanceId}  -> result.interaction {token, npc, kind, questId, todoIndex, script, scenes, play, basis, expects, station}
#   scene-result {token, results: [{scene, callId, value}], skipped}  (sent once after the scenes ran or were skipped)
#   cancel-interaction {token}  (the scene could not be shown)
# `_interact` returns the interaction dictionary or {} with `interaction_message` set. `talk_hook` is a parse-test hook that only a
# rendered check may set (automated_check); play never uses it.
var interaction_message := "這位居民目前沒有可進行的對話。"
var interaction_log: Array = []        # evidence: {ms, instanceId, source, accepted, reason, kind}
func _interact(instance_id: int) -> Dictionary:
    interaction_message = "這位居民目前沒有可進行的對話。"
    if talk_hook.is_valid() and automated_check:
        var local: Dictionary = await talk_hook.call(instance_id)
        interaction_log.append({"ms":Time.get_ticks_msec(),"instanceId":instance_id,"source":"local-hook","accepted":not local.is_empty(),"reason":"","kind":str(local.get("kind","local-scene"))})
        return local
    var reply = await api.request("/api/command",{"requestId":api.operation_id(),"characterId":character_id,"kind":"npc-interact","args":{"instanceId":instance_id}})
    var result = reply.get("result")
    var interaction = result.get("interaction") if result is Dictionary else reply.get("interaction")
    interaction_log.append({"ms":Time.get_ticks_msec(),"instanceId":instance_id,"source":"authority","accepted":interaction is Dictionary,
        "reason":str(reply.get("reason",api.last_reason)),"kind":str(interaction.get("kind","")) if interaction is Dictionary else "","message":api.last_error,
        "questId":interaction.get("questId") if interaction is Dictionary else null,"scenes":interaction.get("scenes") if interaction is Dictionary else null,
        "play":interaction.get("play") if interaction is Dictionary else null})
    if reply.has("state"): _apply_state(reply.state)
    if interaction is Dictionary: return interaction
    match api.last_reason:
        "npc-not-in-range": interaction_message = "離這位居民太遠了。"
        "in-combat": interaction_message = "戰鬥中無法交談。"
        "territory-loading": interaction_message = "場景還在載入，請稍候。"
        "npc-unknown": interaction_message = "這位居民目前沒有可進行的對話。"
        "story-no-position": interaction_message = "現在的位置無法交談。"
        _: interaction_message = api.last_error if not api.last_error.is_empty() else interaction_message
    return {}

# Plays what `_interact` returned: the script's scenes as the authority names them, then one scene-result.
func _play_interaction(interaction: Dictionary,instance_id: int) -> void:
    if interaction.get("quest") is Dictionary and automated_check:        # local form (parse-test hook only)
        await play_scene(interaction.quest,int(interaction.get("scene",0)),instance_id,interaction)
        return
    var script_path := str(interaction.get("script",""))
    var scene_list: Array = interaction.get("scenes",[])
    var token := str(interaction.get("token",""))
    var kind := str(interaction.get("kind","talk"))
    var npc_row: Dictionary = interaction.get("npc",{})
    if script_path.is_empty() or scene_list.is_empty():
        # kind "station" / "talk" (job-quest without a scene file is also answered by the authority's rule).
        await _send_scene_result(token,[],false)
        match kind:
            "station": _open_station_from_interaction(str(interaction.get("station","")))
            "job-quest": toast("%s：職業任務已處理。" % str(npc_row.get("name","")))
            _:
                if not await _offer_warps(npc_row,instance_id):
                    toast("%s沒有要對你說的話。" % str(npc_row.get("name","這位居民")) if not str(npc_row.get("name","")).is_empty() else "這位居民沒有要對你說的話。")
        return
    var quest = JSON.parse_string(FileAccess.get_file_as_string(project_root.path_join(script_path))) if FileAccess.file_exists(project_root.path_join(script_path)) else null
    if not quest is Dictionary:
        status.text = "這段對話的資料讀取失敗。"
        await _cancel_interaction(token)
        return
    var quest_id := int(interaction.get("questId",0))
    var meta_path := project_root.path_join("data/story/msq/quests/%d.json" % quest_id)
    var meta = JSON.parse_string(FileAccess.get_file_as_string(meta_path)) if FileAccess.file_exists(meta_path) else {}
    quest["name"] = meta.get("name","") if meta is Dictionary else ""
    quest["text"] = meta.get("text",{}) if meta is Dictionary else {}
    var rewards = meta.get("rewards",{}) if meta is Dictionary else {}
    var before := _active_quest(quest_id)
    var results: Array = []
    var skipped := false
    var declined := false
    # `expects` names the calls whose value the server needs back (QuestOffer / QuestReward / YesNo / Menu).
    var offer_calls := {}
    for expected in interaction.get("expects",[]):
        if str(expected.get("method","")) in ["QuestOffer","QuestReward"]: offer_calls["%d:%d" % [int(expected.scene),int(expected.callId)]] = str(expected.method)
    var play_mode := str(interaction.get("play","in-order"))
    for scene_number in scene_list:
        var report: Dictionary = await play_scene(quest,int(scene_number),instance_id,{"rewards":rewards})
        for call_id in report.get("results",{}):
            var value = report.results[call_id]
            results.append({"scene":int(scene_number),"callId":int(call_id),"value":value})
            if offer_calls.has("%d:%d" % [int(scene_number),int(call_id)]) and value is bool and not value: declined = true
        if scene_window.skipping: skipped = true
        if declined: break                                   # a declined offer or reward ends the interaction (no start message)
        if play_mode == "primary-then-alternates": break     # the primary scene only; the alternates belong to later visits
    var reply := await _send_scene_result(token,results,skipped)
    _report_applied(reply,quest_id,before,declined)

func _active_quest(quest_id: int) -> Dictionary:
    var q = state.get("quests")
    if q is Dictionary:
        for entry in q.get("active",[]):
            if int(entry.get("id",0)) == quest_id: return entry
        for entry in q.get("available",[]):
            if int(entry.get("id",0)) == quest_id: return entry
    return {}

func _send_scene_result(token: String,results: Array,skipped: bool) -> Dictionary:
    var reply = await api.request("/api/command",{"requestId":api.operation_id(),"characterId":character_id,"kind":"scene-result","args":{"token":token,"results":results,"skipped":skipped}})
    interaction_log.append({"ms":Time.get_ticks_msec(),"source":"authority","sent":"scene-result","accepted":not reply.is_empty(),"reason":api.last_reason,"results":results.size(),"skipped":skipped,
        "applied":reply.get("result",{}).get("applied") if reply.get("result") is Dictionary else null})
    if reply.has("state"): _apply_state(reply.state)
    if reply.is_empty(): toast(api.last_error)
    return reply

func _cancel_interaction(token: String) -> void:
    if token.is_empty() or cancelled_tokens.has(token): return
    cancelled_tokens[token] = true
    var reply = await api.request("/api/command",{"requestId":api.operation_id(),"characterId":character_id,"kind":"cancel-interaction","args":{"token":token}})
    interaction_log.append({"ms":Time.get_ticks_msec(),"source":"authority","sent":"cancel-interaction","accepted":not reply.is_empty(),"reason":api.last_reason})
    if reply.has("state"): _apply_state(reply.state)

# What the server applied, as one or two lines for the player (accepted, turned in with the rewards, declined, battle unavailable).
func _report_applied(reply: Dictionary,quest_id: int,before: Dictionary,declined: bool) -> void:
    var result = reply.get("result")
    var applied: Array = result.get("applied",[]) if result is Dictionary else []
    interaction_applied = applied
    var lines: Array = []
    var name := str(before.get("name",""))
    for entry in applied:
        match str(entry.get("kind","")):
            "accept": lines.append("接受任務　「%s」" % (name if int(entry.get("questId",0)) == quest_id and not name.is_empty() else _quest_name(int(entry.get("questId",0)))))
            "turn-in":
                var rewards = before.get("rewards")
                var gains: Array = []
                if rewards is Dictionary:
                    if int(rewards.get("experience",0)) > 0: gains.append("經驗值 %d" % int(rewards.experience))
                    if int(rewards.get("gil",0)) > 0: gains.append("金幣 %d" % int(rewards.gil))
                    for item in rewards.get("items",[]): gains.append("%s ×%d" % [str(item.get("name",item.get("itemId",""))),int(item.get("quantity",1))])
                lines.append("完成任務　「%s」%s" % [name,"　獲得 " + "　".join(gains) if not gains.is_empty() else ""])
            "declined": lines.append("沒有接下。任務維持原狀。")
            "quest-battle-unavailable": lines.append("這場任務戰鬥目前無法進行。")
            "quest-battle-declined": lines.append("沒有進入任務戰鬥。")
            "step", "nothing", "job-quest": pass
    if lines.is_empty() and declined: lines.append("沒有接下。任務維持原狀。")
    if not lines.is_empty(): toast("\n".join(lines),6.0)

func _quest_name(quest_id: int) -> String:
    var q = state.get("quests")
    if q is Dictionary:
        for entry in q.get("active",[]) + q.get("available",[]):
            if int(entry.get("id",0)) == quest_id: return str(entry.get("name",""))
    return str(quest_id)

# Station menu of an NPC the authority names (kind "station"): the same menus the E key opens.
func _open_station_from_interaction(station: String) -> void:
    if page != "town" or town == null or station.is_empty(): return
    if station == "aetheryte":
        _open_aethernet_menu()
        return
    if not town.server_stations.has(station): return
    town_station = station
    town.greet(station)
    _refresh_town_menu(state.character.career)

# A pending interaction left by an earlier session (state.quests.pendingInteraction) is cancelled: its scene is not on screen.
func _cancel_stale_interaction() -> void:
    if interaction_busy or scene_interpreter.running: return
    var q = state.get("quests")
    var pending = q.get("pendingInteraction") if q is Dictionary else null
    if pending is Dictionary and not str(pending.get("token","")).is_empty() and not cancelled_tokens.has(str(pending.token)):
        _cancel_interaction(str(pending.token))

# ---------------------------------------------------------------- journal guidance and travel (state.quests, story-goto, teleport, warp)
# Native world metres -> the frame the camera draws (town: minus the town origin; field: minus the map centre).
func _native_to_world(native: Vector3) -> Vector3:
    if page=="town" and town!=null and "origin" in town: return native-town.origin
    if _in_world(): return native-map_center
    return native

func _territory_node() -> Dictionary:
    var t = state.get("territory") if page=="town" else state.get("world")
    return t if t is Dictionary else {}

func _travel_state() -> Dictionary:
    var t := _territory_node()
    var travel = t.get("travel")
    return travel if travel is Dictionary else {}

func _own_territory_id() -> int:
    return int(_territory_node().get("territoryId",0))

# 前往 (G): `story-goto` for a quest (0 = the guide's own); the answer becomes a world marker and one-click travel offers, or the
# server's reason (blocked chain, territory not served) verbatim.
var goto_log: Array = []
func _guide_goto(quest_id: int) -> void:
    if page not in ["town","dungeon"] or not (page=="town" or _in_world()): return
    var args := {"questId":quest_id} if quest_id > 0 else {}
    var reply = await api.request("/api/command",{"requestId":api.operation_id(),"characterId":character_id,"kind":"story-goto","args":args})
    var result = reply.get("result")
    if not result is Dictionary:
        goto_log.append({"ms":Time.get_ticks_msec(),"questId":quest_id,"accepted":false,"reason":api.last_reason,"detail":api.last_error})
        guide.show_refusal(api.last_reason,api.last_error)
        return
    var route: Dictionary = result.get("route",{})
    var kind := str(route.get("kind",""))
    var marker := Vector3.INF
    var label := str(result.get("targetName",""))
    var offers: Array = []
    var here_territory := _own_territory_id()
    if bool(result.get("sameTerritory",false)) and result.get("position") is Dictionary:
        marker = Vector3(float(result.position.x),float(result.position.y),float(result.position.z))
    var t := _territory_node()
    match kind:
        "exit":
            for exit in t.get("exits",[]):
                if int(exit.get("instanceId",0)) == int(route.get("exitInstanceId",-1)) and exit.get("centre") is Dictionary:
                    marker = Vector3(float(exit.centre.x),float(exit.centre.y),float(exit.centre.z))
                    label = "出口　" + str(exit.get("destinationName",""))
        "warp":
            for warp in _travel_state().get("warps",[]):
                if int(warp.get("sourceId",-1)) == int(route.get("sourceInstanceId",-2)) or int(warp.get("instanceId",-1)) == int(route.get("sourceInstanceId",-2)):
                    if warp.get("position") is Dictionary: marker = Vector3(float(warp.position.x),float(warp.position.y),float(warp.position.z))
                    label = str(warp.get("sourceName",label))
            for npc in t.get("npcs",[]):
                if int(npc.get("instanceId",0)) == int(route.get("sourceInstanceId",-2)) and marker == Vector3.INF:
                    marker = Vector3(float(npc.x),float(npc.y),float(npc.z))
                    label = str(npc.get("name",label))
        "aethernet":
            var here: int = town.aethernet_here() if page=="town" and town!=null and town.has_method("aethernet_here") else 0
            var wanted := int(route.get("aetheryteId",0))
            if here != 0 and wanted != 0 and here != wanted:
                var point_name := str(wanted)
                for point in town.aethernet:
                    if int(point.id) == wanted: point_name = str(point.name)
                offers.append({"label":"乙太之光網路　→ %s" % point_name,"kind":"town-aethernet","args":{"aetheryteId":wanted}})
        "teleport":
            var id := int(route.get("aetheryteId",0))
            var point_name := str(id)
            var place := str(result.get("placeName",""))
            for row in _travel_state().get("aetherytes",[]):
                if int(row.get("aetheryteId",0)) == id: point_name = str(row.get("name",id))
            var fee = route.get("fee")
            offers.append({"label":"傳送　→ %s（%s）　%s" % [point_name,place,_fee_text(fee,fee == 0)],"kind":"teleport","args":{"aetheryteId":id}})
        "go":
            offers.append({"label":"直接前往 %s（專案指令，非原作的移動方式）" % str(result.get("placeName","")),"kind":"territory-go","args":{"territoryId":int(result.get("territoryId",0))}})
    goto_log.append({"ms":Time.get_ticks_msec(),"questId":quest_id,"accepted":true,"kind":kind,"instanceId":result.get("instanceId"),"targetId":result.get("targetId"),"targetName":result.get("targetName"),"sameTerritory":bool(result.get("sameTerritory",false)),
        "distance":result.get("distance"),"offers":offers.size(),"marker":str(marker),"territory":here_territory})
    guide.show_route(result,marker,label,offers)

func _fee_text(fee,free: bool = false) -> String:
    if free or (fee != null and int(fee) == 0): return "免費"
    return "%d 金幣" % int(fee) if fee != null else "費用未定"

func _guide_travel(kind: String,args: Dictionary) -> void:
    var reply = await api.request("/api/command",{"requestId":api.operation_id(),"characterId":character_id,"kind":kind,"args":args})
    travel_log.append({"ms":Time.get_ticks_msec(),"kind":kind,"args":args,"accepted":not reply.is_empty(),"reason":api.last_reason,"detail":api.last_error,
        "travel":reply.get("result",{}).get("travel") if reply.get("result") is Dictionary else null})
    if reply.has("state"):
        _apply_state(reply.state)
        status.text = ""
        guide.clear_route()
    else:
        toast("無法前往：%s" % (api.last_error if not api.last_error.is_empty() else Authority.reason_text(api.last_reason)))

var travel_log: Array = []            # evidence: {ms, kind, args, accepted, reason, detail, travel}

# Teleport menu (T): the attuned aetherytes of state.*.travel with the fee shown; in a town the aethernet points come first (E at a
# crystal or shard). One SelectString window; the answer is `town-aethernet` or `teleport`.
func _open_teleport_menu(with_aethernet: bool = false) -> void:
    if aethernet_menu_open or scene_interpreter.running or interaction_busy or not (page=="town" or _in_world()): return
    var rows: Array = []        # {label, kind, args}
    if with_aethernet and page=="town" and town!=null and town.has_method("aethernet_here"):
        var here: int = town.aethernet_here()
        for point in town.aethernet_targets(here):
            rows.append({"label":"乙太之光網路　%s" % str(point.name),"kind":"town-aethernet","args":{"aetheryteId":int(point.id)}})
    for row in _travel_state().get("aetherytes",[]):
        if not bool(row.get("served",true)): continue
        if int(row.get("territoryId",0)) == _own_territory_id() and rows.any(func(r): return str(r.label).ends_with(str(row.get("name","")))): continue
        rows.append({"label":"%s　%s" % [str(row.get("name","")),_fee_text(row.get("fee"),bool(row.get("free",false)))],"kind":"teleport","args":{"aetheryteId":int(row.aetheryteId)},
            "place":str(row.get("placeName",""))})
    if rows.is_empty():
        toast("還沒有可傳送的乙太之光。靠近並啟動乙太之光後才能傳送。")
        return
    var names: Array = rows.map(func(r): return str(r.label))
    names.append("取消")
    aethernet_menu_open = true
    scene_window.select_width = 480.0
    var index: int = await scene_window.ask("","傳送\n要前往哪裡？",names,names.size()-1,"select",{},names.size()-1)
    scene_window.select_width = 360.0
    aethernet_menu_open = false
    if index >= rows.size(): return
    var row: Dictionary = rows[index]
    await _guide_travel(str(row.kind),row.args)

# A warp row's destination for the player: the server's name, else the served territory's PlaceName, else a neutral line (rows without
# a built destination carry a null name).
func _warp_destination_name(warp: Dictionary) -> String:
    var named := str(warp.get("destName","")) if warp.get("destName") != null else ""
    if not named.is_empty(): return named
    TerritoryTown.load_served(project_root)
    var served := str(TerritoryTown.served_names.get(int(warp.get("destTerritoryId",0)),""))
    return served if not served.is_empty() else "尚未開放的目的地"

# The server's refusal code of a locked warp row in one Chinese phrase ("warp-quest-required: 65970 or 67783", "warp-level-required: 15").
func _warp_reason_text(reason: String) -> String:
    if reason.begins_with("warp-quest-required:"):
        return "需先完成任務 " + reason.trim_prefix("warp-quest-required:").strip_edges().replace(" or "," 或 ").replace(" and "," 與 ")
    if reason.begins_with("warp-level-required:"): return "需要等級 " + reason.trim_prefix("warp-level-required:").strip_edges()
    return "尚未解鎖"

# Warps offered by an NPC (state.*.travel.warps): the airship / ferry desk's question and destinations with the fee; locked rows show the
# server's reason. Returns true when a menu was shown.
func _offer_warps(npc_row: Dictionary,instance_id: int) -> bool:
    var rows: Array = []
    for warp in _travel_state().get("warps",[]):
        if not bool(warp.get("inRange",false)): continue
        if int(warp.get("sourceId",-1)) != int(npc_row.get("id",-2)) and int(warp.get("instanceId",-1)) != instance_id: continue
        rows.append(warp)
    if rows.is_empty(): return false
    var question := str(rows[0].get("question",""))
    var names: Array = rows.map(func(w):
        var dest := _warp_destination_name(w)
        var text := "%s　%s" % [dest,_fee_text(w.get("fee"),bool(w.get("free",false)))]
        return text + "（%s）" % _warp_reason_text(str(w.get("reason",""))) if bool(w.get("locked",false)) else text)
    names.append("取消")
    aethernet_menu_open = true
    scene_window.select_width = 480.0
    var index: int = await scene_window.ask(str(npc_row.get("name","")),question if not question.is_empty() else "要前往哪裡？",names,names.size()-1,"select",{},names.size()-1)
    scene_window.select_width = 360.0
    aethernet_menu_open = false
    if index >= rows.size(): return true
    var warp: Dictionary = rows[index]
    if bool(warp.get("locked",false)):
        toast("%s：%s" % [_warp_destination_name(warp),_warp_reason_text(str(warp.get("reason","")))])
        return true
    await _guide_travel("warp",{"sourceId":int(warp.get("sourceId",0)),"warpRow":int(warp.get("warpRow",0))})
    return true

# Plays one scene of a quest on the NPC `instance_id` (the talk target). Returns the interpreter's report.
func play_scene(quest: Dictionary,scene_number: int,instance_id: int,extra: Dictionary = {}) -> Dictionary:
    var ctx := {"npcs":npcs,"target":instance_id,"player":actors.get(character_id),"quest_name":str(quest.get("name","")),"description":_quest_description(quest),
        "rewards":extra.get("rewards",{}),"music":native_music}
    var npc: Node3D = npcs.node_for(instance_id)
    if npc != null and actors.has(character_id):
        var toward: Vector3 = actors[character_id].global_position-npc.global_position
        npc.rotation.y = atan2(toward.x,toward.z)
    scene_report = await scene_interpreter.run(quest,scene_number,ctx)
    return scene_report

func _unhandled_input(event: InputEvent) -> void:
    if (page=="town" or _in_world()) and not scene_interpreter.running and not aethernet_menu_open and not story_scene.playing and not journal.visible:
        if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode==KEY_F and not event.shift_pressed and not get_viewport().gui_get_focus_owner() is LineEdit:
            _talk_nearest()
            get_viewport().set_input_as_handled()
            return
        if event is InputEventMouseButton and event.pressed and event.button_index==MOUSE_BUTTON_LEFT and camera != null:
            var hit: int = npcs.pick(camera,event.position,_own_native_position(),TALK_RANGE+1.5)
            if hit != 0:
                talk_to(hit)
                get_viewport().set_input_as_handled()
                return
    if page=="field" and field_world!=null and event is InputEventKey and event.pressed and not event.echo:
        if field_world.shortcut(event.physical_keycode):
            get_viewport().set_input_as_handled()
            return
    if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode==KEY_L and limit_hud.visible and limit_hud.ready_to_fire:
        limit_hud.fire()
        get_viewport().set_input_as_handled()
        return
    if page=="dungeon" and event is InputEventKey and event.pressed and not event.echo and event.physical_keycode==KEY_R and scene_key.begins_with("field-horde."):
        _next_horde_target()
        get_viewport().set_input_as_handled()
        return
    if (page=="town" or _in_world()) and event is InputEventKey and event.pressed and not event.echo and not story_scene.playing and not scene_interpreter.running             and not get_viewport().gui_get_focus_owner() is LineEdit and not event.shift_pressed:
        match event.physical_keycode:
            KEY_J:
                if journal.visible: journal.hide()
                else: guide.toggle_window()
                get_viewport().set_input_as_handled()
                return
            KEY_G:
                _guide_goto(0)
                get_viewport().set_input_as_handled()
                return
            KEY_T:
                _open_teleport_menu(false)
                get_viewport().set_input_as_handled()
                return
    if page != "town" or not event is InputEventKey or not event.pressed or event.echo: return
    if story_scene.playing: return
    if journal.visible:
        if event.physical_keycode==KEY_ESCAPE:
            journal.hide()
            get_viewport().set_input_as_handled()
        return
    if event.physical_keycode == KEY_E:
        if _open_town_station(): get_viewport().set_input_as_handled()
    elif event.physical_keycode == KEY_ESCAPE and not town_station.is_empty():
        town_station = ""
        _refresh_town_menu(state.character.career)

func _ability_name(id: String) -> String:
    return str(abilities.get(id,{}).get("name",id))

func _next_horde_target() -> void:
    _cycle_combat_target(1)

func _field_target_row(id: String) -> Dictionary:
    if field_world!=null and field_world.target_preview.residents.has(id):
        var entry: Dictionary=field_world.target_preview.residents[id]
        if is_instance_valid(entry.actor) and entry.actor.is_visible_in_tree(): return entry.preview
    return {}

func _set_focus_target(toggle: bool) -> void:
    var id: String=""
    var row: Dictionary={}
    var tick: int=0
    if page=="dungeon" and state.get("combat") is Dictionary:
        id=target_hud.current_id
        row=target_hud.current
        tick=int(state.combat.tick)
    elif page=="field" and field_world!=null:
        id=field_world.target_preview.selected
        row=_field_target_row(id)
    if toggle or id!=target_hud.focus_id: target_hud.toggle_focus(id,row,tick)

func _select_focus_target() -> void:
    var id: String=target_hud.focus_id
    if id.is_empty(): return
    if page=="dungeon" and state.get("combat") is Dictionary:
        target_hud.popup.hide()
        _command("target",{"targetId":id})
    elif page=="field" and not _field_target_row(id).is_empty():
        field_world.target_preview.select(id,true)

func _cycle_combat_target(direction: int) -> void:
    var combat=state.get("combat")
    if not combat is Dictionary: return
    var player: Vector3=_own_draw_position() if actors.has(character_id) else Vector3.ZERO
    var rows=combat.enemies.filter(func(e): return e.health>0 and e.get("targetable",true))
    rows.sort_custom(func(a,b):
        var anchor=Vector2(player.x,player.z)
        var first=anchor.distance_squared_to(Vector2(a.position.x,a.position.z))
        var second=anchor.distance_squared_to(Vector2(b.position.x,b.position.z))
        return str(a.id)<str(b.id) if is_equal_approx(first,second) else first<second)
    var alive=rows.map(func(e):return str(e.id))
    if alive.is_empty(): return
    var current=alive.find(selected_target)
    var next=posmod(current+direction,alive.size()) if current>=0 else (0 if direction>0 else alive.size()-1)
    _command("target",{"targetId":alive[next]})

func _refresh_offers(run) -> void:
    if not state.has("character"):         # character list: no career yet (the call used to print a script error here)
        upgrades.set_offer(null)
        return
    var auto_pick_on: bool = bool(state.character.career.get("autoPickEnabled",true))
    upgrades.set_auto_pick(auto_pick_on)
    tactics_menu.auto_pick.set_pressed_no_signal(auto_pick_on)
    upgrades.set_offer(run)
    var name = ""
    if run is Dictionary and run.get("intermission") is Dictionary:
        var next = str(run.intermission.nextEncounterId)
        for stage in _route_info(str(run.get("dungeonId",""))).get("stages",[]):
            if str(stage.id) == next:
                name = str(stage.name)
                break
        if name.is_empty(): name = "下一場遭遇戰"
    var pending = intermission.sync_run(run,name)
    upgrades.reserve_intermission_space(intermission.visible and not pending)
    upgrades.visible = not pending and run is Dictionary and run.get("offers") is Dictionary and not upgrades.signature.is_empty()
    var cover=upgrades.get_global_rect() if upgrades.visible else intermission.get_global_rect() if intermission.visible else Rect2()
    target_hud.reserve_space(cover)
    if tactics_menu.reserved!=cover:
        tactics_menu.reserved=cover
        tactics_menu.reposition()

func _choose_intermission(choice_id: String,option: String) -> void:
    await _command("intermission",{"choiceId":choice_id,"option":option})
    intermission.choice_finished(choice_id)

func _actor(id: String, weapon: String = "",field_height: float=-1,field_person: Dictionary={}) -> Node3D:
    var career: Dictionary = state.get("character",{}).get("career",{}) if id==character_id else {}
    if career.is_empty():
        for member in state.get("members",[]):
            if str(member.actorId)==id:
                career=member
                break
    # Snapshots repeat the same look many times a second: skip identity, wardrobe and colour work unless
    # one of their inputs changed for this actor.
    var input_key := ""
    if id != "preview":
        input_key = JSON.stringify([weapon,field_height,career.get("appearance",field_person.get("appearance",{})),
            career.get("selectedJobId",career.get("jobId",field_person.get("job",""))),career.get("equipment",field_person.get("equipment",{})),
            career.get("wornAppearances",field_person.get("wornAppearances",{})),catalog.size()])
        if actors.has(id) and actors[id].get_meta("actor_input_key","") == input_key: return actors[id]
    var base_weapon:=weapon
    var appearance: Dictionary=career.get("appearance",field_person.get("appearance",{}))
    if id=="preview" and page=="create": appearance=preview_appearance
    var menu=int(Identities.resolve(appearance).get("sourceMenuId",0))
    var job: Dictionary=CareerDisplay.job(catalog,career.get("selectedJobId",career.get("jobId",field_person.get("job",""))))
    if job.get("baseJobId") is String: job=CareerDisplay.job(catalog,job.baseJobId)
    var equipment: Dictionary=career.get("equipment",field_person.get("equipment",{}))
    var main_hand=equipment.get("weapon",weapon)
    if job.get("starterEquipmentId") is String:
        base_weapon=job.starterEquipmentId
        # Starting weapons contain their own equipped pose and secondary pieces, including the bow's quiver.
        if main_hand!=base_weapon:
            for starter in catalog.get("jobs",[]):
                if starter.get("startingTownId") is String and starter.get("starterEquipmentId")==main_hand:
                    job=starter
                    base_weapon=main_hand
                    break
    if actors.has(id) and (actors[id].get_meta("creation_menu",0)!=menu or (not base_weapon.is_empty() and actors[id].get_meta("display_weapon","") != base_weapon)):
        _remove_actor(id)
    if not actors.has(id):
        var fallback_body := false
        var scene: PackedScene = starter_scenes.get(base_weapon,actor_scene)
        if menu!=0:
            var base_job=str(job.get("id",""))
            if base_job.is_empty():
                for starter in catalog.get("jobs",[]):
                    if starter.get("starterEquipmentId")==base_weapon and starter.get("startingTownId") is String:
                        base_job=str(starter.id)
                        break
            scene=Identities.actor_scene(project_root,menu,base_job)
            if scene==null:
                # Gap (GLA): no creation scene for this job (state/conversion-cache/creation/races/<menu>/<job>.scn is
                # built for THM, CNJ, MRD and ARC only). The shared c0101 body stands in, without its staff, so the
                # character is visible; its race, hair and sword (Item 1601) are not shown. Newly built scene to replace.
                scene=starter_scenes.get(base_weapon,actor_scene)
                fallback_body=true
        var node = scene.instantiate() if scene != null else Node3D.new()
        if fallback_body:
            node.set_meta("fallback_body",true)
            var stand_in_socket = node.find_child("WeaponSocket",true,false)
            if stand_in_socket != null and not starter_scenes.has(base_weapon): stand_in_socket.hide()   # the GLA starter scene keeps its sword
        node.set_meta("display_weapon",base_weapon)
        node.set_meta("creation_menu",menu)
        if base_weapon in ["starter.cnj.cane","starter.mrd.axe","item.1889","item.1601"] and not starter_scenes.has(base_weapon):
            var socket = node.find_child("WeaponSocket",true,false)
            if socket != null: socket.hide()
        add_child(node)
        if node.get_meta("native_asset_manifest",{}).has("action_sequences"):
            var motion = ActionMotion.new()
            motion.project_root=project_root
            motion.name = "ActionMotion"
            node.add_child(motion)
        actors[id] = node
        _play(node,"idle")
    if id=="preview" and page=="create":
        var items: Dictionary=profession_outfits.get(preview_job,{})
        var available=outfit_wardrobe.items_for(menu)
        var ready=not items.is_empty() and items.values().all(func(key): return available.has(key))
        var button=panel.find_child("PreviewOutfit",true,false)
        if button!=null:
            button.disabled=not ready
            button.set_pressed_no_signal(ready and preview_outfit_enabled)
        var look: Dictionary=items if ready and preview_outfit_enabled else {}
        if preview_closeup and actors[id].get_meta("gear_signature","")!=JSON.stringify(look):
            _preview_weapon_visibility(actors[id],false)
        outfit_wardrobe.dress(actors[id],look,{})
        _frame_creation_weapon(actors[id])
    else:
        wardrobe.dress(actors[id],equipment,career.get("wornAppearances",field_person.get("wornAppearances",{})))
    if appearance is Dictionary and not appearance.is_empty():
        Shapes.apply(actors[id],appearance)
        Colors.apply(actors[id],appearance)
    actors[id].set_meta("creation_identity",appearance)
    var stature=field_height if field_height>=0 else float(appearance.get("height",.5)) if appearance is Dictionary else .5
    _set_actor_height(actors[id],preview_height if id=="preview" and page=="create" else stature)
    if not input_key.is_empty(): actors[id].set_meta("actor_input_key",input_key)
    return actors[id]

func _set_actor_height(actor: Node3D,normalized: float) -> void:
    var identity: Dictionary=actor.get_meta("creation_identity",{})
    var key:=Vector2i(int(identity.get("tribeId",1)),int(identity.get("gender",0)))
    var limits: Vector2=stature_ranges.get(key,Vector2(.96,1.04))
    actor.scale=Vector3.ONE*lerpf(limits.x,limits.y,clampf(normalized,0.0,1.0))/float(actor.get_meta("seat_scale_factor",1.0))
    if page=="create" and actor==actors.get("preview"): _frame_creation_model()

func _remove_actor(id: String) -> void:
    if actors.has(id):
        actors[id].queue_free()
        actors.erase(id)

func _play(node: Node3D,clip: String) -> float:
    if NativeJump.is_active(node): return 0.0
    if not node.has_meta("animation_player_path"):
        return 0.0
    var player = node.get_node(node.get_meta("animation_player_path")) as AnimationPlayer
    if player.has_animation(clip):
        if player.current_animation != clip:
            player.play(clip,0.15)
            player.advance(0.0)
        return player.get_animation(clip).length
    return 0.0

func _refresh_combat(combat: Dictionary) -> void:
    if scene_map is QuarryScene: scene_map.show_encounter(str(combat.encounterId))
    encounter_view.extra_rows = _world_monster_rows() if _in_world() else []
    var run_scope = str(state.character.get("run",{}).get("id",""))
    if run_scope != combat_scope:
        combat_scope = run_scope
        target_hud.clear_focus()
        party_target = ""
        tactics_menu.hide()
        party_list.focus_id=""
        event_seen = 0
        last_cast.clear()
        notices.clear()
        observed_loot.clear()
        encounter_view.reset_run()
        spell_effects.clear()
        for child in resolved_warnings_root.get_children():
            child.queue_free()
    var live: Array = []
    encounter_view.visible = true
    target_list.visible = true
    for actor in combat.get("actors",[]):
        var id = str(actor.id)
        live.append(id)
        var job = CareerDisplay.job(catalog,actor.jobId)
        var weapon = state.character.career.get("equipment",{}).get("weapon","") if id == character_id else job.get("starterEquipmentId","")
        var actor_began := Time.get_ticks_usec()
        var node = _actor(id,weapon if weapon is String else "")
        _timed("actors",actor_began)
        FootJumpMotion.sync(node,actor.get("jump"))
        if not node.has_meta("combat_placed"):
            # First sight: stand at the authority position; _animate_combat moves it every frame from here.
            node.set_meta("combat_placed",true)
            FootJumpMotion.place(node,Vector3(actor.position.x,_ground_height(actor.position.x,actor.position.z),actor.position.z),false)
        var cast = actor.get("cast")
        if cast is Dictionary:
            var polyglot=SpellEffects.Presentation.ACTIONS.get(int(cast.get("sourceActionId",0)),{}).get("library","")=="polyglot"
            if last_cast.get(id,"") != cast.instanceId:
                var intro=preload("PolyglotMotion.gd").clip(node,project_root,"1") if polyglot else "cast_start"
                var start_length = _play(node,intro)
                node.set_meta("clip_until",Time.get_ticks_msec()+roundi(start_length*1000))
            elif Time.get_ticks_msec() >= node.get_meta("clip_until",0):
                _play(node,preload("PolyglotMotion.gd").clip(node,project_root,"2lp") if polyglot else "cast_loop")
            last_cast[id] = cast.instanceId
        elif last_cast.has(id):
            last_cast.erase(id)
            _play(node,"idle")
        # Walking/idle poses follow the drawn (interpolated or predicted) motion in _animate_combat.
        if id == character_id:
            var run = state.character.get("run",{})
            var career = state.character.career
            job_hud.update_actor(actor,int(combat.tick),int(run.get("permanentLevelAtEntry",1)),str(career.displayName),str(job.get("name",actor.jobId)))
            if actor.jobId in ["THM","BLM"]:
                native_gauge.update_actor(actor)
            else:
                native_gauge.hide()
            selected_target = str(actor.get("targetId","") if actor.get("targetId") != null else "")
            job_hud.set_auto_state(bool(actor.get("autoCast",false)),auto_request_pending)
            tactics_menu.sync_policy(str(actor.get("burstPolicy","situational")))
            var hud_began := Time.get_ticks_usec()
            _refresh_tactical(actor)
            _timed("tactical",hud_began)
    for id in actors.keys():
        if id not in live:
            _remove_actor(id)
    var enemies_began := Time.get_ticks_usec()
    # [spell-chain] Shown health and defeats wait for the source impact frame (SpellEffects.withhold); authority data is unchanged.
    var shown: Dictionary = spell_effects.withhold(combat)
    encounter_view.update_enemies(shown.enemies,selected_target,int(combat.tick),shown.events,scene_key.begins_with("field-horde."))
    _timed("enemies",enemies_began)
    var effects_began := Time.get_ticks_usec()
    encounter_view.marks.sync(combat.get("enemies",[]),encounter_view.entities,selected_target)
    encounter_view.incoming_line.sync(combat.get("enemies",[]),encounter_view.entities,actors.get(character_id),character_id,int(combat.tick))
    _timed("marks",effects_began)
    effects_began = Time.get_ticks_usec()
    target_hud.update_target(shown.combat,selected_target,character_id,state.get("members",[]),encounter_view.buttons,scene_key.begins_with("field-horde."))
    _timed("targetHud",effects_began)
    effects_began = Time.get_ticks_usec()
    spell_effects.sync_casts(combat.get("actors",[]),actors,abilities,int(combat.tick))
    spell_effects.sync_fields(combat.get("actors",[]),int(combat.tick),_ground_height)
    _timed("spellEffects",effects_began)
    var warning_specs: Array = []
    for enemy in combat.get("enemies",[]):
        if enemy.get("telegraph") is Dictionary:
            var warning: Dictionary = enemy.telegraph
            var elapsed_ticks = int(combat.tick) - int(warning.startedAt)
            var progress = clampf(float(elapsed_ticks)/maxf(1.0,warning.resolvesAt-warning.startedAt),0.0,1.0)
            if warning.shape!="single": warning_specs.append([warning,Color(1.0,0.32,0.065,lerpf(0.22,0.5,progress)),""])
    _show_party_mechanics(combat.get("partyMechanics",[]),warning_specs)
    for area in combat.get("areas",[]) if combat.get("areas") is Array else []:
        var hazard_color = Color(0.63,0.36,0.20,0.44) if area.get("effectId") == "quarry-rubble" else Color(0.45,0.8,0.12,0.38)
        warning_specs.append([{"shape":"circle","radius":area.radius,"origin":area.origin},hazard_color,""])
    _sync_warnings(warning_specs)
    for event in combat.get("events",[]):
        if int(event.sequence) <= event_seen:
            continue
        event_seen = int(event.sequence)
        _present_skill_event(event,int(combat.tick))
        spell_effects.present_event(event,abilities,actors,int(combat.tick),encounter_view.entities)
        if event.kind == "enemy-attack-resolved": _present_attack_area(event,int(combat.tick))
        if int(combat.tick)-int(event.tick) <= 120: encounter_view.present_event(event,int(combat.tick))
        if event.kind=="healed" and int(event.amount)>0 and str(event.actorId)==character_id:
            var patient_name="自己"
            if str(event.targetId)!=character_id:
                var people=state.get("members",[]).filter(func(p): return p.actorId==event.targetId)
                if not people.is_empty(): patient_name=str(people[0].name)
            notices.append("%s　%s +%d HP" % [_ability_name(str(event.abilityId)),patient_name,int(event.amount)])
            if notices.size()>4: notices.pop_front()
        if event.kind in ["enemy-spawned","enemy-defeated","phase-triggered","part-broken","field-engaged","field-joined"]:
            if scene_key.begins_with("field-horde.") and event.kind in ["enemy-spawned","enemy-defeated"]: continue
            var event_names = {"enemy-spawned":"敵方增援出現","enemy-defeated":"擊倒敵人","phase-triggered":"首領進入新階段","part-broken":"部位破壞成功",
                "field-engaged":"魔物與你交戰","field-joined":"魔物加入戰鬥"}
            # Field wording (authority kinds since 2026-12-05): `field-engaged` = a monster engages, `field-joined` = one joins a fight
            # already running; neither is a dungeon reinforcement wave. An authority that still sends enemy-spawned in the field gets
            # the neutral join line.
            if _in_world(): event_names["enemy-spawned"] = "魔物加入戰鬥"
            notices.append(event_names[event.kind])
            if notices.size() > 4:
                notices.pop_front()
    _show_new_loot(state.character.get("run",{}).get("obtainedLoot",{}))
    event_log.text = "\n".join(notices)

func _show_new_loot(loot: Dictionary) -> void:
    for id in loot:
        var increment = int(loot[id])-int(observed_loot.get(id,0))
        if increment <= 0: continue
        var item_name = TownMenu.loot_name(adventure,id)
        notices.append("獲得 %s ×%d" % [item_name,increment])
        if notices.size() > 4: notices.pop_front()
    observed_loot = loot.duplicate()

func _present_skill_event(event: Dictionary,tick: int) -> void:
    # Completion events also cover instant spells between two snapshots.
    # Cancelling a cast must not be presented as a successful release.
    var id = str(event.get("actorId",""))
    if not actors.has(id) or tick-int(event.get("tick",0)) > 120: return
    var node: Node3D = actors[id]
    var motion = node.get_node_or_null("ActionMotion")
    if motion != null and event.kind in ["cast-completed","utility-used"]:
        motion.start(int(event.get("sourceActionId",0)),tick-int(event.tick))
    if event.kind == "cast-cancelled":
        last_cast.erase(id)
        _play(node,"idle")
        node.set_meta("clip_until",0)
    elif event.kind == "cast-completed":
        # [spell-chain] The release take comes from the Action's own timeline (C010) in the shared action library.
        var clip = spell_effects.release_clip(int(event.get("sourceActionId",0)),node)
        if SpellEffects.Presentation.ACTIONS.get(int(event.get("sourceActionId",0)),{}).get("library","")=="polyglot":
            clip=preload("PolyglotMotion.gd").clip(node,project_root,"3")
        if not clip.is_empty():
            var release_length = _play(node,clip)
            node.set_meta("clip_until",Time.get_ticks_msec()+roundi(release_length*1000))
        var target = event.get("targetPosition")
        if target is Dictionary and str(event.get("targetId",""))!=id:
            var direction = Vector3(target.x,0,target.z)-node.position
            if direction.length_squared() > 0.001:
                node.rotation.y = atan2(direction.x,direction.z)

func _route_info(route_id: String) -> Dictionary:
    for category in ["routes","storyRoutes","jobTrials","fieldRoutes"]:
        for route in adventure.get(category,[]):
            if route.routeId == route_id: return route
    return adventure

func _is_sastasha(route: Dictionary) -> bool:
    return str(route.get("sceneKey","")).begins_with("sastasha") or str(route.get("routeId","")).begins_with("sastasha.")

func _sastasha_room(route: Dictionary, combat) -> String:
    if not combat is Dictionary: return "chopper"
    var stage_id = str(combat.get("encounterId","")).to_lower()
    for room in ["waverider","madison","denn","chopper"]:
        if room in stage_id: return room
    # A short route can omit the two Madison encounters or reuse their actors.
    # The active roster identifies Chopper's cave and Denn's harbour directly.
    for enemy in combat.get("enemies",[]):
        var native = str(enemy.get("nativeModelPath",""))
        if "/d1007/" in native: return "denn"
        if "/m0017/" in native: return "chopper"
        if "c0101e0010_top.mdl" in native:
            var captains = []
            for stage in route.get("stages",[]):
                if stage.get("name","").contains("麥迪森"): captains.append(str(stage.id))
            return "waverider" if captains.find(stage_id)>0 else "madison"
    return "chopper"

func _load_sastasha(room: String) -> void:
    var key = "sastasha/"+room
    if scene_map != null and scene_key == key: return
    if scene_map != null:
        remove_child(scene_map)
        scene_map.queue_free()
    scene_key=key
    _set_dungeon_environment(false)
    scene_map=TrialField.new()
    add_child(scene_map)
    scene_map.build(project_root,room,"sastasha")
    scene_map.story_environment(self,room,"state/conversion-cache/sastasha/environment.json")
    encounter_view.ground_height=_ground_height
    scene_map.show()

func _dungeon_camera_offset() -> Vector3:
    # The gates occupy the southern edge of the two Madison combat spaces.
    # These room-specific sight lines keep the walls out of the follow camera.
    match scene_key:
        "sastasha/chopper": return Vector3(0,5.8,9)
        "sastasha/madison": return Vector3(8,4.5,0)
        "sastasha/waverider": return Vector3(8,4.5,0)
        "sastasha/denn": return Vector3(-8,4.5,0)
    if scene_key == "world": return Vector3(0,3.6,7.2)
    return Vector3(6.8,8.3,9.6) if scene_key.begins_with("field-horde.") else Vector3(10,12,14)

# ---------------------------------------------------------------- seamless field world (state.world)
# The authority's field world (docs/server-v31.md "Seamless open field"): location "field" with state.world.
# It is shown on the combat page with the original territory streamed (TerritoryStream, plates in cells),
# predicted on its collision, idle monsters from world.monsters and engaged ones from state.combat (same ids),
# so engaging changes nothing on screen but the target HUD. Combat frame = native world metres (origin 0).
func _in_world() -> bool:
    return _mode(state)=="field" and state.get("world") is Dictionary

# Where `territory-leave` takes the character: the server's rule (FieldWorlds.TownArrival) is the nearest served town by zone-line hops
# from the field. The same breadth-first walk here over the served packs' exits (scene/markers.json), names read from the served index.
var _leave_names: Dictionary = {}
func _leave_destination_name() -> String:
    var start := int(state.world.get("territoryId",0)) if state.get("world") is Dictionary else 0
    if _leave_names.has(start): return _leave_names[start]
    TerritoryTown.load_served(project_root)
    var queue: Array = [start]
    var seen := {start:true}
    var found := ""
    while not queue.is_empty() and found.is_empty():
        var id: int = queue.pop_front()
        var bg: String = TerritoryTown.served_field_bg.get(id,"")
        if bg.is_empty(): continue
        var markers = JSON.parse_string(FileAccess.get_file_as_string(_territory_dir(bg)+"/scene/markers.json"))
        var exits: Array = markers.get("markers",{}).get("exits",[]) if markers is Dictionary else []
        for exit in exits:
            var destination: Dictionary = exit.get("destination",{})
            var to := int(destination.get("territoryType",0))
            if str(TerritoryTown.served_kind.get(to,"")) == "town":
                found = str(TerritoryTown.served_names.get(to,destination.get("placeName","")))
                break
        if not found.is_empty(): break
        for exit in exits:
            var to := int(exit.get("destination",{}).get("territoryType",0))
            if TerritoryTown.served_field_bg.has(to) and not seen.has(to):
                seen[to] = true
                queue.append(to)
    if found.is_empty(): found = "城鎮"
    _leave_names[start] = found
    return found

# True when the field world now names another bg than the scene in scene_map (the scene must be rebuilt).
func _world_territory_swapped() -> bool:
    if not _in_world() or scene_key != "world" or dungeon_bg.is_empty(): return false
    var bg := str(state.world.get("bgName",""))
    return not bg.is_empty() and bg != dungeon_bg and _territory_scene_available(bg)

func _world_route() -> Dictionary:
    var world: Dictionary = state.world
    var territory_id := int(world.get("territoryId",0))
    var place := ""
    for zone in adventure.get("fields",[]):
        if int(zone.get("id",0))==territory_id: place = str(zone.get("name",""))
    return {"routeId":"field.%d" % territory_id,"sceneKey":"world","placeName":place,
        "content":{"routeName":place if not place.is_empty() else "野外"},
        "collision":{"territoryId":territory_id,"bgName":str(world.get("bgName","")),"origin":{"x":0.0,"y":0.0,"z":0.0}}}

func _leave_world() -> void:
    if leave_request_pending or not _in_world(): return
    leave_request_pending = true
    await _command("territory-leave")
    leave_request_pending = false

# Leave button (refused by the authority in combat, so hidden then) and the ExitRange hint near an exit.
func _refresh_world_ui() -> void:
    var world: Dictionary = state.world
    var fighting := bool(world.get("inCombat",false))
    if is_instance_valid(settle_button): settle_button.visible = not fighting
    var hint := ""
    var nearest = null
    for exit in world.get("exits",[]):
        if float(exit.get("distance",1e9)) <= 12.0 and (nearest == null or float(exit.distance) < float(nearest.distance)): nearest = exit
    if nearest is Dictionary:
        hint = "前往%s" % str(nearest.get("destinationName",""))
        if str(nearest.get("action",""))=="unavailable": hint += "（尚未開放）"
        elif str(nearest.get("status",""))=="in-combat" or fighting: hint += "（戰鬥中無法離開）"
    town_hint.text = hint
    town_hint.visible = not hint.is_empty()
    backdrop.visible = (is_instance_valid(settle_button) and settle_button.visible) or not status.text.is_empty()   # no empty bar while the leave button is hidden in combat
    status.visible = not status.text.is_empty()

# Idle monsters (not engaged) as EncounterView rows; engaged ones come from state.combat with the same ids.
# Check hook only: fixed idle monster rows a rendered check adds to the authority's (never set in play).
var test_monster_rows: Array = []
func _world_monster_rows() -> Array:
    var rows: Array = []
    var world = state.get("world")
    if not world is Dictionary: return rows
    for monster in world.get("monsters",[]):
        if int(monster.get("health",0)) <= 0: continue
        rows.append({"id":str(monster.id),"name":str(monster.get("name","")),"health":int(monster.health),"maxHealth":int(monster.get("maxHealth",1)),
            "position":{"x":float(monster.x),"y":float(monster.y),"z":float(monster.z)},"facing":float(monster.get("facing",0.0)),
            "nativeModelPath":str(monster.get("modelPath","")),"nativeMaterialVariant":int(monster.get("variant",1)),
            "modelScale":float(monster.get("modelScale",1.0)),"targetable":true,"listed":false,"telegraph":null})
    rows.append_array(test_monster_rows)
    return rows

func _territory_dir(bg: String) -> String:
    return project_root + "/state/conversion-cache/territories/" + bg

func _territory_scene_available(bg: String) -> bool:
    return not bg.is_empty() and FileAccess.file_exists(_territory_dir(bg)+"/scene/manifest.json") and FileAccess.file_exists(_territory_dir(bg)+"/collision/collision.rcol")

# Prediction on the bound territory's collision (combat frame + map_center = native world).
func _dungeon_predict_move(from: Vector3,motion3: Vector3) -> Vector3:
    if dungeon_collision == null or not dungeon_collision.is_ready() or scene_cover.active: return from
    return dungeon_collision.move(from+map_center,Vector3(motion3.x,0,motion3.z))-map_center

func _load_dungeon(route: Dictionary) -> void:
    # Every enemy model of the route (all stages, adds and phase spawns) loads in the background now
    # instead of inside the first snapshot that shows it.
    encounter_view.preload_routes([str(route.get("routeId",route.get("id","")))])
    var binding_route = route.get("collision")
    # Original territory scene + collision when the route view carries a binding whose packs exist
    # (Toto-Rak f1r1, the field world w1f1); otherwise the legacy scenes below.
    var bound_bg: String = str(binding_route.get("bgName","")) if binding_route is Dictionary else ""
    if not _territory_scene_available(bound_bg): bound_bg = ""
    if bound_bg.is_empty():
        dungeon_binding = {}
        encounter_view.snapshot_y = false
        encounter_view.extra_rows = []
    if _is_sastasha(route):
        _load_sastasha(_sastasha_room(route,state.get("combat")))
        return
    var key = str(route.get("sceneKey","totorak"))
    var territory_cache = {"job-trial":"job-trials","story-trial":"story-battles","field-hunt":"field-hunts","field-horde":"field-hunts"}.get(key,"")
    if territory_cache != "": key = str(route.get("routeId",route.get("id","")))
    if territory_cache=="field-hunts" and field_world!=null and field_world.in_combat:
        if scene_map!=null:
            scene_map.queue_free()
            scene_map=null
        scene_key=key
        encounter_view.ground_height=_ground_height
        return
    if scene_map != null and scene_key != key:
        remove_child(scene_map)
        scene_map.queue_free()
        scene_map = null
        dungeon_stream = null
        dungeon_collision = null
    scene_key = key
    if territory_cache != "":
        _set_dungeon_environment(false)
        if scene_map == null:
            scene_map = TrialField.new()
            add_child(scene_map)
            scene_map.build(project_root,key.get_slice(".",1),territory_cache)
        if territory_cache == "story-battles":
            scene_map.story_environment(self,key.get_slice(".",1))
        elif territory_cache == "job-trials":
            scene_map.story_environment(self,key.get_slice(".",1),"config/jobs/trial-weather.json")
        elif territory_cache == "field-hunts":
            scene_map.story_environment(self,key.get_slice(".",1),"config/travel/field-daylight.json")
        encounter_view.ground_height = _ground_height
        preview_light.shadow_enabled = true
        scene_map.show()
        return
    encounter_view.ground_height = Callable()
    if key == "windcut-quarry":
        _set_dungeon_environment(false)
        if scene_map == null:
            scene_map = QuarryScene.new()
            add_child(scene_map)
            scene_map.build(project_root,route.bounds)
        view_environment.environment = scene_map.environment
        preview_light.light_energy = 0.85
        preview_light.shadow_enabled = true
        scene_map.show()
        return
    if key == "world": _set_world_environment()
    else: _set_dungeon_environment(true)
    # Reuse the built scene only when it shows this route's territory: a legacy NativeScene built for a route view
    # without a binding (e.g. an empty route) must not hide the original territory, and back.
    if scene_map != null and bound_bg != dungeon_bg:
        remove_child(scene_map)
        scene_map.queue_free()
        scene_map = null
        dungeon_stream = null
        dungeon_collision = null
    if scene_map != null:
        if not bound_bg.is_empty():
            dungeon_binding = binding_route
            encounter_view.snapshot_y = true
        scene_map.show()
        return
    scene_map = Node3D.new()
    add_child(scene_map)
    map_center = Vector3(224,-39.29175,-144)
    dungeon_binding = {}
    dungeon_bg = bound_bg
    dungeon_stream = null
    dungeon_collision = null
    if not bound_bg.is_empty():
        # Original territory streamed around the player; the server's frame is local + origin = world.
        var territory_dir := _territory_dir(bound_bg)
        var o: Dictionary = binding_route.get("origin",{})
        map_center = Vector3(float(o.get("x",0)),float(o.get("y",0)),float(o.get("z",0)))
        dungeon_binding = binding_route
        dungeon_stream = TerritoryTown.Stream.new()
        dungeon_stream.name = "Territory_" + bound_bg
        dungeon_stream.hide_lod_dummy = true
        dungeon_stream.open(territory_dir+"/scene/manifest.json",map_center)
        dungeon_stream.set_focus(_own_authority_local()+map_center)
        scene_map.add_child(dungeon_stream)
        field_lights = preload("TerritoryLights.gd").attach(dungeon_stream,project_root,bound_bg)   # LayLight lights of the field pack (CLIENT_TERRITORIES); null without a sidecar
        if key == "world": preload("WorldClock.gd").attach(scene_map,town_environment,preview_light,project_root,bound_bg,field_lights)   # Eorzea time look of the field (w1f1 data; docs "Time of day")
        dungeon_collision = TerritoryTown.Collision.new()
        dungeon_collision.load_async(territory_dir+"/collision/collision.rcol")
        encounter_view.snapshot_y = true
        orbit.occlusion = _bound_occlusion
        var place := str(route.get("placeName",route.get("content",{}).get("routeName","") if route.get("content") is Dictionary else ""))
        scene_cover.begin(place if not place.is_empty() else bound_bg,dungeon_stream,dungeon_collision)
        world_music_entered = false
        if key == "world":
            # Input is held behind the cover: stop the town walk that carried the character through the gate (the
            # authority keeps a move for 24 ticks, 1.8 m on foot, which otherwise continues into the field).
            sent_kind = "move"
            sent_move = Vector3.ZERO
            _send_move("move",{"x":0.0,"z":0.0})
            # Every converted monster of the territory loads on loader threads behind the cover.
            var listed: String = project_root+"/state/conversion-cache/territory-monsters/"+bound_bg+"/enemies.json"
            var models = JSON.parse_string(FileAccess.get_file_as_string(listed)) if FileAccess.file_exists(listed) else null
            if models is Dictionary: encounter_view.preload_keys(models.keys())
        return
    dungeon_bg = ""
    encounter_view.snapshot_y = false
    var cache = project_root + "/state/conversion-cache/totorak/"
    for manifest in ["terrain-native.json","scene-native.json"]:
        if FileAccess.file_exists(cache + manifest):
            var native_scene = NativeScene.new()
            scene_map.add_child(native_scene)
            native_scene.load_manifest(cache+manifest,cache+"models/model-lookup.json",map_center,55)

# The field uses the town's daylight sky and Ul'dah fog set-up (not native w1f1 lighting or weather; gap).
func _set_world_environment() -> void:
    if town_environment == null:
        town_environment = preview_environment.duplicate(true)
        var sky = Sky.new()
        var sky_material = ProceduralSkyMaterial.new()
        sky_material.sky_top_color = Color("557d9a")
        sky_material.sky_horizon_color = Color("c0c6b3")
        sky_material.ground_horizon_color = Color("b1b6a2")
        sky_material.ground_bottom_color = Color("62705f")
        sky.sky_material = sky_material
        town_environment.sky = sky
        town_environment.background_mode = Environment.BG_SKY
        town_environment.ambient_light_color = Color("bcc5cf")
        town_environment.ambient_light_energy = 0.42
        NativeEnvironment.configure_town_fog(town_environment,"uldah",project_root+"/config/towns/daylight.json")
    view_environment.environment = town_environment
    preview_light.light_energy = 0.94
    preview_light.shadow_enabled = true
    var local_lights = get_node_or_null("NativeSourceLights")
    if local_lights != null: local_lights.visible = false

# Own position in the combat frame as the authority last sent it (feet y on bound territories).
func _own_authority_local() -> Vector3:
    var combat = state.get("combat")
    if combat is Dictionary:
        for actor in combat.get("actors",[]):
            if str(actor.id)==character_id:
                return Vector3(float(actor.position.x),float(actor.position.get("y",0.0)),float(actor.position.z))
    return Vector3.ZERO

# Floor at or below the camera on a bound territory (combat frame), NAN where there is none.
func _bound_camera_ground(x: float,z: float) -> float:
    if dungeon_collision == null or not dungeon_collision.is_ready(): return NAN
    var y: float = dungeon_collision.floor_below(x+map_center.x,camera.position.y+map_center.y,z+map_center.z,2.0,60.0)
    return y-map_center.y if is_finite(y) else NAN

# Camera occlusion on a bound territory: ray from the character's head to the eye against the original
# collision; the eye is pulled 0.3 m in front of the first face (minimum 0.35 m), as in the town.
func _bound_occlusion(look: Vector3,eye: Vector3) -> Vector3:
    if dungeon_collision == null or not dungeon_collision.is_ready() or page != "dungeon": return eye
    var from := look
    if actors.has(character_id):
        from = _own_draw_position()+Vector3.UP*1.5
        if dungeon_collision.raycast(from+map_center,look+map_center): from = _own_draw_position()+Vector3.UP*0.9
    if not dungeon_collision.raycast(from+map_center,eye+map_center): return eye
    var span := eye-from
    var length := span.length()
    if length < 0.001: return eye
    return from+span/length*maxf(dungeon_collision.ray_fraction*length-0.3,0.35)

func _set_dungeon_environment(active: bool) -> void:
    if active and dungeon_environment == null:
        dungeon_environment = preview_environment.duplicate(true)
        source_environment_report = NativeEnvironment.configure(dungeon_environment,self,Vector3(224,-39.29175,-144),project_root+"/state/conversion-cache/totorak/arena-source-environment.json")
    var supported = active and not source_environment_report.has("error")
    view_environment.environment = dungeon_environment if supported else preview_environment
    preview_light.light_energy = 0.0 if supported else 1.8
    preview_light.shadow_enabled = false
    var local_lights = get_node_or_null("NativeSourceLights")
    if local_lights != null: local_lights.visible = supported

func _refresh_tactical(actor: Dictionary) -> void:
    var known = actor.get("abilities",{})
    var healing = known.keys().any(func(id): return abilities.get(id,{}).get("gameplay",{}).has("healPotency"))
    var cleanse = known.keys().any(func(id): return abilities.get(id,{}).get("gameplay",{}).get("cleanseOrWard",false))
    var ally_movement = known.keys().any(func(id): return abilities.get(id,{}).get("gameplay",{}).get("requiresAllyTarget",false))
    var allies: Array = []
    for member in state.get("members",[]):
        if member.actorId==character_id: continue
        var living=state.combat.get("actors",[]).any(func(a):return a.id==member.actorId and a.health>0)
        if living: allies.append({"actorId":member.actorId,"name":member.name})
    if not allies.any(func(m): return str(m.actorId)==party_target): party_target=""
    var unsupported=actor.get("unsupportedAbilities",[])
    var weapon_ready=bool(actor.get("jobWeaponReady",true))
    var permanent_level=int(actor.get("permanentLevel",0))
    var signature = JSON.stringify([known,allies,party_target,unsupported,weapon_ready,permanent_level])
    if signature == tactical_signature:
        return
    tactical_signature = signature
    for child in tactical.get_children():
        tactical.remove_child(child)
        child.queue_free()
    if (healing or cleanse) and not allies.is_empty() or ally_movement:
        var picker=OptionButton.new()
        picker.name="PartyRecipient"
        picker.tooltip_text="選擇技能指定的隊友，保留目前的敵方目標。"
        var caption="隊員目標" if ally_movement or cleanse else "治療對象"
        var empty_option="自己" if healing or cleanse else "選擇隊友"
        if ally_movement and allies.is_empty(): empty_option="沒有可位移的隊友"
        picker.add_item(caption+"　"+empty_option)
        picker.disabled=allies.is_empty()
        picker.set_item_metadata(0,"")
        for member in allies:
            picker.add_item(caption+"　"+str(member.name))
            var index=picker.item_count-1
            picker.set_item_metadata(index,str(member.actorId))
            if str(member.actorId)==party_target: picker.select(index)
        picker.item_selected.connect(func(i):
            party_target=str(picker.get_item_metadata(i))
            party_list.focus_id=party_target if not party_target.is_empty() else character_id if healing or cleanse else ""
            _sync_party_list()
            _refresh_tactical(actor))
        tactical.add_child(picker)
    var buttons=GridContainer.new()
    buttons.columns=2
    buttons.add_theme_constant_override("h_separation",5)
    buttons.add_theme_constant_override("v_separation",4)
    for id in known:
        var ability = abilities.get(id,{})
        if str(ability.get("category","")).to_lower() not in ["active","evolution","tactical","limit"] or id in unsupported:
            continue
        var ability_id = str(id)
        var args=_manual_ability_args(ability_id)
        var title=_ability_name(ability_id)
        var effects=ability.get("gameplay",{})
        if (effects.has("healPotency") or effects.get("cleanseOrWard",false)) and party_target.is_empty(): title+=" · 自己"
        var button = _button(title,_command.bind("ability",args),buttons)
        button.disabled=args.is_empty() or not weapon_ready
        button.name="Use_"+ability_id.replace(".","_")
        button.tooltip_text=presentation.describe(ability,int(known[id]),permanent_level,false) if weapon_ready else Authority.WEAPON_MISMATCH
        button.size_flags_horizontal=Control.SIZE_EXPAND_FILL
        button.icon = presentation.icon(ability_id)
        button.icon_alignment = HORIZONTAL_ALIGNMENT_LEFT
        button.add_theme_constant_override("icon_max_width",28)
    if buttons.get_child_count():
        tactical.add_child(Style.label("手動技能",14,Style.MUTED))
        tactical.add_child(buttons)
    else: buttons.free()
    tactics_menu.call_deferred("reposition")

# Project-authored tactical overlay. Only the authority decides actual occupancy.
func _show_party_mechanics(mechanics: Variant,specs: Array) -> void:
    if not mechanics is Array: return
    for mechanic in mechanics:
        if mechanic.kind not in ["tower","stack"] or not mechanic.origin is Dictionary: continue
        var reserved=character_id in mechanic.get("assignedActorIds",[])
        var excluded=character_id in mechanic.get("excludedActorIds",[])
        var color=Color(0.18,0.74,0.78,0.30) if mechanic.kind=="tower" else Color(0.78,0.62,0.21,0.30)
        var count=str(mechanic.minCount) if mechanic.minCount==mechanic.maxCount else "%d–%d"%[mechanic.minCount,mechanic.maxCount]
        var instruction=" · 禁止進入" if excluded else " · 你的站位" if reserved else ""
        specs.append([{"shape":"circle","radius":mechanic.radius,"origin":mechanic.origin},color,
            ("%s %s 人"%["踩塔" if mechanic.kind=="tower" else "分攤",count])+instruction])

# Ground warnings are rebuilt only when their geometry (or label) changes; otherwise only the colour moves.
func _sync_warnings(specs: Array) -> void:
    var wanted := {}
    for spec in specs:
        var warning: Dictionary = spec[0]
        var key := JSON.stringify([scene_key,warning.get("instanceId",""),warning.get("shape"),warning.get("radius"),warning.get("innerRadius",0),
            warning.get("angleDegrees",360),warning.get("direction"),warning.get("origin"),spec[2]])
        wanted[key] = true
        var node = warning_nodes.get(key)
        if node != null and is_instance_valid(node) and not node.is_queued_for_deletion():
            node.material_override.albedo_color = spec[1]
            continue
        node = _warning(warning,spec[1])
        warning_nodes[key] = node
        if str(spec[2]).is_empty(): continue
        var label=Label3D.new()
        label.billboard=BaseMaterial3D.BILLBOARD_ENABLED
        label.pixel_size=0.009
        label.font_size=28
        label.no_depth_test=true
        label.text=spec[2]
        node.add_child(label)
        label.global_position=Vector3(warning.origin.x,_decal_height(warning.origin.x,warning.origin.z,float(warning.origin.get("y",own_server_y)))+1.0,warning.origin.z)
    for key in warning_nodes.keys():
        if wanted.has(key): continue
        var stale = warning_nodes[key]
        warning_nodes.erase(key)
        if is_instance_valid(stale):
            if stale.get_parent() != null: stale.get_parent().remove_child(stale)
            stale.queue_free()

func _present_attack_area(event: Dictionary,tick: int) -> void:
    var warning = event.get("attackFootprint")
    var remaining = 0.42 - maxf(0.0,(tick - float(event.tick))/60.0)
    if not warning is Dictionary or remaining <= 0.0 or warning.shape=="single": return
    var poison = event.abilityId in SpellEffects.POISON_ATTACKS
    var color = Color(0.53,0.84,0.28,0.44) if poison else Color(1.0,0.68,0.25,0.45)
    var impact = _warning(warning,color,resolved_warnings_root)
    var fade = impact.create_tween()
    fade.tween_property(impact.material_override,"albedo_color:a",0.0,remaining)
    fade.tween_callback(impact.queue_free)

# Own character on an original-collision route: the floor under the predicted position near the authority's
# feet height (the same rule the authority stands it on); the authority's y while the pack loads.
func _dungeon_floor(x: float,z: float,reference: float) -> float:
    if dungeon_collision == null or not dungeon_collision.is_ready(): return reference
    var y: float = dungeon_collision.floor_below(x+map_center.x,reference+map_center.y,z+map_center.z,1.0,3.0)
    return y-map_center.y if is_finite(y) else reference

func _ground_height(x: float,z: float) -> float:
    if field_world!=null and field_world.in_combat: return field_world.terrain.height_at(x,z)
    return scene_map.height_at(x,z) if scene_map is TrialField else 0.0

# Decal height: on a bound original territory the collision floor near the telegraph origin's feet height
# (the authority's y; multi-level floors), elsewhere the scene's ground function.
func _decal_height(x: float,z: float,reference: float) -> float:
    if not dungeon_bg.is_empty(): return _dungeon_floor(x,z,reference)
    return _ground_height(x,z)

func _warning(warning: Dictionary,color: Color,parent: Node3D = warnings_root) -> MeshInstance3D:
    var reference := float(warning.origin.get("y",own_server_y)) if warning.get("origin") is Dictionary else own_server_y
    var mesh = ImmediateMesh.new()
    var material = StandardMaterial3D.new()
    material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    material.albedo_color = color
    material.cull_mode = BaseMaterial3D.CULL_DISABLED
    mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
    var radius = float(warning.radius)
    var inner = float(warning.get("innerRadius",0)) if warning.shape == "donut" else 0.0
    var angle = deg_to_rad(float(warning.get("angleDegrees",360))) if warning.shape == "cone" else TAU
    var direction = warning.get("direction",{"x":0,"z":1})
    var orientation = atan2(float(direction.x),float(direction.z))
    if warning.shape == "line":
        var forward = Vector3(direction.x,0,direction.z)
        var side = Vector3(forward.z,0,-forward.x)*maxf(0.5,float(warning.get("innerRadius",0)))
        var lift = Vector3(0,0.05,0)
        for vertex in [-side+lift,side+lift,forward*radius+side+lift,-side+lift,forward*radius+side+lift,forward*radius-side+lift]:
            mesh.surface_add_vertex(vertex + Vector3.UP*_decal_height(warning.origin.x+vertex.x,warning.origin.z+vertex.z,reference))
    else:
        for i in range(48):
            var a = -angle/2 + angle*i/48 + orientation
            var b = -angle/2 + angle*(i+1)/48 + orientation
            var p = Vector3(sin(a)*radius,0.05,cos(a)*radius)
            var q = Vector3(sin(b)*radius,0.05,cos(b)*radius)
            var r = Vector3(sin(a)*inner,0.05,cos(a)*inner)
            var s = Vector3(sin(b)*inner,0.05,cos(b)*inner)
            for vertex in [r,p,q,r,q,s]:
                mesh.surface_add_vertex(vertex + Vector3.UP*_decal_height(warning.origin.x+vertex.x,warning.origin.z+vertex.z,reference))
    mesh.surface_end()
    var node = MeshInstance3D.new()
    node.mesh = mesh
    node.material_override = material
    node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    node.position = Vector3(warning.origin.x,0,warning.origin.z)
    parent.add_child(node)
    return node

func _integration() -> void:
    # Isolated owner/token; no writes to the normal player's session file.
    var reply = await api.request("/api/session",{})
    if reply.is_empty():
        push_error(api.last_error)
        get_tree().quit(4)
        return
    api.token = reply.token
    catalog = await api.request("/api/catalog")
    adventure = await api.request("/api/adventure")
    for ability in catalog.get("abilities",[]):
        abilities[ability.id] = ability
    if "--origins" in OS.get_cmdline_user_args():
        await preload("TownOriginCheck.gd").new().execute(self)
        return
    if "--archer" in OS.get_cmdline_user_args():
        await preload("ArcherCreationCheck.gd").new().execute(self)
        return
    if "--identities" in OS.get_cmdline_user_args():
        await preload("RaceCreationCheck.gd").new().execute(self)
        return
    if "--perf" in OS.get_cmdline_user_args():
        # Opt-in frame-time diagnostic; see PerfProbe.gd and tools/Measure-ClientPerf.ps1.
        var probe = load("res://PerfProbe.gd").new()
        add_child(probe)
        probe.begin(self)
        return
    await _create_character("整合測試")
    if "--full-run" in OS.get_cmdline_user_args():
        var run_check = preload("ClientRunCheck.gd").new()
        await run_check.prepare_town(self)
        await run_check.execute(self)
        return
    await _command("enter",{"buildId":"thm.foundation"})
    await get_tree().create_timer(3).timeout
    await _poll()
    var report = {"source":"Actual Godot HTTP client against local authority","nativeActor":actor_scene != null,"characterId":character_id,"location":state.get("location"),"combat":state.get("combat"),"renderAcceptance":false}
    var evidence_dir = project_root + "/evidence/client"
    DirAccess.make_dir_recursive_absolute(evidence_dir)
    var file = FileAccess.open(evidence_dir+"/integration.json",FileAccess.WRITE)
    file.store_string(JSON.stringify(report,"  "))
    if DisplayServer.get_name() != "headless":
        await RenderingServer.frame_post_draw
        get_viewport().get_texture().get_image().save_png(evidence_dir+"/integration.png")
    print(JSON.stringify({"location":state.get("location"),"character":not character_id.is_empty(),"nativeActor":actor_scene != null}))
    get_tree().quit(0 if state.get("location") == "dungeon" else 5)

func _toggle_auto() -> void:
    if auto_request_pending or page not in ["field","dungeon"]: return
    var field_mode=page=="field"
    var current=_auto_enabled()
    if current==null: return
    auto_request_pending=true
    job_hud.set_auto_state(current,true)
    await _command("field-auto" if field_mode else "autocast",{"enabled":not current})
    auto_request_pending=false
    current=_auto_enabled()
    job_hud.set_auto_state(bool(current) if current!=null else false,false)

func _auto_enabled():
    if page=="field" and state.get("field") is Dictionary: return bool(state.field.get("autoBattle",true))
    if page=="dungeon" and state.get("combat") is Dictionary:
        for actor in state.combat.actors:
            if actor.id==character_id: return bool(actor.autoCast)
    return null

func _manual_ability_args(id: String) -> Dictionary:
    var args={"abilityId":id}
    var gameplay=abilities.get(id,{}).get("gameplay",{})
    var needs_ally=gameplay.get("requiresAllyTarget",false)
    if needs_ally and party_target.is_empty(): return {}
    if (needs_ally or gameplay.has("healPotency") or gameplay.get("cleanseOrWard",false)) and not party_target.is_empty(): args["targetId"]=party_target
    return args

func _use_hotbar(id: String) -> void:
    if manual_request_pending or auto_request_pending or not job_hud.weapon_ready or _auto_enabled()!=false: return
    var args=_manual_ability_args(id)
    if args.is_empty():
        if not tactics_menu.visible: tactics_menu.toggle()
        var picker=tactical.get_node_or_null("PartyRecipient")
        if picker!=null and not picker.disabled: picker.grab_focus()
        return
    manual_request_pending=true
    await _command("ability",args)
    manual_request_pending=false

func _choose_burst_policy(policy: String) -> void:
    if tactics_menu.policy.disabled or page!="dungeon": return
    tactics_menu.policy.disabled=true
    await _command("burst",{"policy":policy})
    tactics_menu.policy.disabled=false
    if state.get("combat") is Dictionary:
        for actor in state.combat.actors:
            if actor.id==character_id: tactics_menu.sync_policy(str(actor.burstPolicy))

func _set_creation_closeup(enabled: bool) -> void:
    preview_closeup=enabled
    if is_instance_valid(actors.get("preview")): _frame_creation_weapon(actors.preview)
    preview_distance=.63 if enabled else 2.65
    var framing=panel.find_child("PreviewFraming",true,false)
    if framing: framing.text="查看全身" if enabled else "臉部近看"
    _frame_creation_model()

func _frame_creation_weapon(model: Node3D) -> void:
    _preview_weapon_visibility(model,preview_closeup)

func _preview_weapon_visibility(model: Node3D,closeup: bool) -> void:
    for socket in model.find_children("*","BoneAttachment3D",true,false):
        if not socket.has_meta("equipped_weapon") and not str(socket.name).begins_with("WeaponSocket") and socket.bone_name not in ["n_buki_l","n_buki_r","j_buki_sebo_r"]: continue
        if closeup:
            if not socket.has_meta("before_closeup"): socket.set_meta("before_closeup",socket.visible)
            socket.hide()
        elif socket.has_meta("before_closeup"):
            socket.visible=socket.get_meta("before_closeup")
            socket.remove_meta("before_closeup")

func _frame_creation_model() -> void:
    var eye_height:=1.67
    var actor: Node3D=actors.get("preview")
    if is_instance_valid(actor) and actor.has_meta("skeleton_path"):
        var rig: Skeleton3D=actor.get_node(actor.get_meta("skeleton_path"))
        var eye:=rig.find_bone("j_f_eye_l")
        var head:=rig.find_bone("j_kao")
        if eye>=0:
            var eye_position:=rig.get_bone_global_pose(eye) if preview_closeup else rig.get_bone_global_rest(eye)
            eye_height=rig.to_global(eye_position.origin).y
        elif head>=0: eye_height=rig.to_global(rig.get_bone_global_rest(head).origin).y+.09
    var center=Vector3(0,eye_height-.035 if preview_closeup else eye_height*.62,0)
    var distance=preview_distance if preview_closeup else preview_distance*eye_height/1.67
    camera.position=center+Vector3(sin(preview_yaw)*cos(preview_pitch),sin(preview_pitch),cos(preview_yaw)*cos(preview_pitch))*distance
    camera.look_at(center)

func _process(delta: float) -> void:
    var now := _seconds()
    render_tick = clock.advance(delta,now)
    encounter_view.render_tick = render_tick
    elapsed += delta
    # The periodic HTTP poll is only the fallback while the snapshot stream is unavailable.
    if elapsed > 0.2:
        elapsed = 0.0
        if not stream.healthy(): _poll()
    orbit.set_enabled(page in ["town","field","dungeon"] and not story_scene.playing and not (page=="town" and town_station not in ["","aetheryte","aethernet"]))
    if page == "dungeon": _animate_combat(delta,now)
    if dungeon_stream != null and is_instance_valid(dungeon_stream) and actors.has(character_id) and not scene_cover.active:
        dungeon_stream.set_focus(_own_draw_position()+map_center)
    if scene_cover.active and page == "dungeon":
        # Behind the cover the stream loads around the authority's position (the drawn one is not placed yet).
        var arrival: Vector3 = _own_authority_local()+map_center
        if dungeon_stream != null and is_instance_valid(dungeon_stream): dungeon_stream.set_focus(arrival)
        scene_cover.poll(arrival)
    if page == "dungeon" and _in_world():
        var world: Dictionary = state.world
        # Territory music starts when the cover goes down and the own actor stands on the field: enter_territory
        # then (once per arrival, which re-arms the zone-in-only ranges) and the first evaluation at the placed
        # position. Behind the cover nothing is evaluated, because world.self / the drawn actor can still carry
        # the previous visit's or the town's position in the first frames (t2/t3 second arrival fell to the base
        # situation that way).
        var placed: bool = actors.has(character_id) and actors[character_id].has_meta("combat_placed") and not scene_cover.active
        var me = world.get("self")
        if placed and not world_music_entered:
            # The first (zone-in) evaluation also needs the drawn actor where the authority says it is.
            placed = me is Dictionary and me.has("x") and Vector2(float(me.x)-(_own_draw_position().x+map_center.x),float(me.z)-(_own_draw_position().z+map_center.z)).length() < 3.0
        if placed:
            if not world_music_entered or not native_music.territory_mode or native_music.territory_bg != str(world.get("bgName","")):
                world_music_entered = native_music.enter_territory(str(world.get("bgName","")),int(world.get("territoryId",0)))
            native_music.update_listener(_own_draw_position()+map_center,bool(world.get("inCombat",false)))
    _watch_territory_ready()
    _update_npcs()
    guide.visible = (page=="town" or _in_world()) and not story_scene.playing and not scene_cover.active and not upgrades.blocks_play() and not (page=="town" and town!=null and bool(town.get("loading")))
    guide.set_own(_own_native_position(),_own_territory_id())
    npcs.preferred_npc_id = int(guide.guide_objective().get("targetId",0))
    if story_scene.playing: return
    if page=="field" and field_world!=null:
        field_world.move_and_follow(delta)
        return
    if page == "town" and actors.has(character_id):
        _process_town(delta)
        return
    if page != "dungeon":
        return
    if _in_world(): camera_assist.update(self,delta)
    var movement = Vector2.ZERO
    if not automated_check and not scene_cover.active and not scene_interpreter.running and not interaction_busy:
        movement = orbit.to_world(_movement_input(),_dungeon_base_yaw())
    held_intent = Vector3(movement.x,0,movement.y)
    _stream_move("move",{"x":movement.x,"z":movement.y},movement==Vector2.ZERO,delta)
    if actors.has(character_id):
        # Follows the predicted character every frame; 1.63/s matches the former 0.15 lerp per 0.1 s step.
        orbit.follow(camera,_own_draw_position(),_dungeon_camera_offset(),Vector3(0,1,0),delta,1.63,_camera_ground())

# Loading hold (docs/server-v31.md, FieldWorlds.ClientLoadingHold and TownPresence): after a territory change the
# authority holds the character as not present until the client sends `territory-ready` (or 5 s pass). It goes out
# once, when the loading cover has come down on the field world or the authority-driven town territory.
var ready_pending := false
var ready_log: Array = []          # evidence: {ms, page, accepted, reason}
func _watch_territory_ready() -> void:
    var covered: bool = scene_cover.active or (page=="town" and town!=null and bool(town.get("loading")))
    if covered:
        ready_pending = true
        return
    if not ready_pending: return
    if page=="dungeon" and _in_world() and not _audit_arrival(): return
    if (page=="dungeon" and _in_world()) or (page=="town" and _town_authority()): _send_ready()
    elif page not in ["town","dungeon"] or (page=="dungeon" and not _in_world()): ready_pending = false

# Arrival audit on a field pack (after the cover, before territory-ready): walkable collision must lie under the feet within 3 m. Ground only
# above the feet is a bad start of the authority's arrival point (or of the pack's start data): it is reported (arrival_log, a toast) and the
# authority is asked once more for an arrival through `territory-go` for the same territory; the client never moves the character itself.
# Returns false while a retry is in flight (readiness is withheld until the retry's state arrives).
var arrival_log: Array = []         # evidence: {ms, territory, feet, floor, above, bad, retried}
var arrival_retry_territory := 0
func _audit_arrival() -> bool:
    if dungeon_collision == null or not dungeon_collision.is_ready(): return true
    var feet: Vector3 = _own_authority_local()+map_center
    var below: float = dungeon_collision.floor_below(feet.x,feet.y+0.6,feet.z,0.5,3.0)
    var territory_id := int(state.world.get("territoryId",0))
    if is_finite(below):
        if arrival_retry_territory == territory_id: arrival_retry_territory = 0
        arrival_log.append({"ms":Time.get_ticks_msec(),"territory":territory_id,"feet":feet,"floor":below,"bad":false})
        return true
    var above: float = dungeon_collision.floor_below(feet.x,feet.y+80.0,feet.z,0.0,80.6)
    var bad: bool = is_finite(above) and above > feet.y+0.5
    var row := {"ms":Time.get_ticks_msec(),"territory":territory_id,"feet":feet,"floor":null,"above":above if is_finite(above) else null,"bad":bad,"retried":false}
    if bad and arrival_retry_territory != territory_id:
        arrival_retry_territory = territory_id
        row.retried = true
        toast("到達點位於地面之下，向伺服器重新請求到達位置")
        arrival_log.append(row)
        ready_pending = true
        _guide_travel("territory-go",{"territoryId":territory_id})
        return false
    arrival_log.append(row)
    return true

func _send_ready() -> void:
    ready_pending = false
    var reply = await api.request("/api/command",{"requestId":api.operation_id(),"characterId":character_id,"kind":"territory-ready","args":{}})
    ready_log.append({"ms":Time.get_ticks_msec(),"page":page,"accepted":bool(reply.get("accepted",false)),"reason":str(reply.get("reason","")),"keys":reply.keys(),"error":str(api.last_error)})
    if ready_log.size() > 32: ready_log.pop_front()
    if reply.has("state"): _apply_state(reply.state)

func _seconds() -> float:
    return Time.get_ticks_usec()/1000000.0

# Input is sent as soon as it changes (no 0.1 s quantisation of starts and stops) and repeated every 0.1 s
# while held so the authority's input expiry (18 ticks dungeon, 24 ticks field) never lapses.
func _stream_move(kind: String,args: Dictionary,idle: bool,delta: float) -> void:
    move_keepalive += delta
    if kind != sent_kind:
        sent_kind = kind
        sent_move = Vector3.ZERO
    var direction := Vector3(float(args.get("x",0)),float(args.get("y",0)),float(args.get("z",0)))
    var changed: bool = (direction==Vector3.ZERO) != (sent_move==Vector3.ZERO) or direction.distance_to(sent_move) > 0.05
    if changed or (not idle and move_keepalive >= 0.1):
        move_keepalive = 0.0
        sent_move = direction
        _send_move(kind,args)

func _dungeon_base_yaw() -> float:
    # W always walks away from the camera, so every room turns WASD to its default camera heading.
    var offset=_dungeon_camera_offset()
    return atan2(offset.x,offset.z)

func _town_ground(x: float,z: float) -> float:
    # Multi-level towns answer with the floor at or below the camera's current height.
    return town.surface_height(Vector3(x,camera.position.y,z)) if town != null else NAN

func _camera_ground() -> Callable:
    if not dungeon_bg.is_empty() and dungeon_collision != null: return _bound_camera_ground
    if (field_world!=null and field_world.in_combat) or scene_map is TrialField: return _ground_height
    return Callable()

# Remote actors are drawn at the playback tick between buffered snapshots; the own character is predicted.
func _animate_combat(delta: float,now: float) -> void:
    if not state.get("combat") is Dictionary: return
    for id in actors.keys():
        if id == "preview": continue
        var node: Node3D = actors[id]
        var at: Vector3
        var moving := false
        var facing := NAN
        if id == character_id and predictor.initialized:
            var intent := _local_intent(18)
            at = predictor.step(delta,clock.server_now(now),intent,local_speed,0.0,clock.rate/60.0)
            moving = predictor.moving
            if moving or intent != Vector3.ZERO: facing = predictor.heading
        else:
            var buffer = motion_buffers.get("a:"+id)
            if buffer == null or buffer.is_empty(): continue
            at = buffer.sample(render_tick)
            moving = buffer.moving
            if moving: facing = buffer.yaw
        var y := _ground_height(at.x,at.z)
        if not dungeon_binding.is_empty():
            # Own: the prediction runs the collision port (feet height); remote: the snapshot feet height.
            y = at.y if id != character_id or predictor.mover.is_valid() else _dungeon_floor(at.x,at.z,own_server_y)
        # A rider is moved through its mount (the rider sits on the mount's seat socket).
        if world_mounts.place(id,Vector3(at.x,y,at.z),moving,facing,delta): continue
        FootJumpMotion.place(node,Vector3(at.x,y,at.z),moving)
        if not is_nan(facing): node.rotation.y = lerp_angle(node.rotation.y,facing,1-exp(-delta*12))
        if not last_cast.has(id) and Time.get_ticks_msec() >= node.get_meta("clip_until",0):
            _play(node,"move_forward" if moving else "idle")

# Intent of the local character in world space: held keys in normal play; the last move command (until the
# authority's input expiry) when a check or the perf probe drives movement through _command.
func _local_intent(expiry_ticks: int) -> Vector3:
    if not automated_check: return held_intent
    return commanded_intent if _seconds() < commanded_at+expiry_ticks/60.0 else Vector3.ZERO

func _on_stream_state(incoming: Dictionary) -> void:
    if not incoming.get("character") is Dictionary or str(incoming.character.get("career",{}).get("characterId",""))!=character_id: return
    # A stream frame captured in the same tick as an already applied command reply may predate the command.
    if state.has("character") and int(incoming.get("serverTick",0)) <= int(state.get("serverTick",0)) \
            and int(incoming.character.get("revision",0)) <= int(state.character.get("revision",0)): return
    _apply_state(incoming)

func motion_buffer(key: String):
    if not motion_buffers.has(key): motion_buffers[key]=SnapshotBuffer.new()
    return motion_buffers[key]

static func person_key(person: Dictionary) -> String:
    return "p:%s|%s|%d" % [str(person.id),str(person.driver) if person.get("driver")!=null else "",int(person.get("mountId",0))]

# Feeds every authoritative state into the per-entity buffers, the clock and the local predictor.
func _ingest_motion(incoming: Dictionary) -> void:
    var tick := int(incoming.get("serverTick",0))
    clock.observe(tick,_seconds())
    var combat = incoming.get("combat")
    var field = incoming.get("field")
    var run = incoming.character.get("run")
    var scope := str(incoming.get("mode",incoming.get("location","")))
    var world = incoming.get("world") if scope == "field" else null
    # The field world's encounter id turns "open-field" at the first fight; engaging must not reset prediction.
    if world is Dictionary: scope += "|world" + str(world.get("territoryId","")) + "|" + (str(run.get("id","")) if run is Dictionary else "")
    elif combat is Dictionary: scope += "|" + (str(run.get("id","")) if run is Dictionary else "") + "|" + str(combat.get("encounterId",""))
    elif field is Dictionary: scope += "|" + str(field.get("zoneId",""))
    var territory = incoming.get("territory") if scope == "town" else null
    if territory is Dictionary: scope += "|t" + str(territory.get("territoryId",""))
    if scope != motion_scope:
        motion_scope = scope
        motion_buffers.clear()
        predictor.initialized = false
        local_mode = ""
        combat_tick_seen = -1
    if combat is Dictionary:
        # The authority stops advancing a finished encounter; predicting held input there only walks into a wall.
        var combat_tick := int(combat.get("tick",0))
        if combat_tick != combat_tick_seen:
            combat_tick_seen = combat_tick
            combat_tick_moved = tick
        var paused := tick-combat_tick_moved > 6
        # Feet height (combat snapshots' additive `y`) is kept for remote entities. The own prediction is planar,
        # except on a bound original territory (Toto-Rak f1r1, the field world), where it runs the collision port
        # with feet height like the town.
        var bound := not dungeon_binding.is_empty() and dungeon_collision != null
        for actor in combat.get("actors",[]):
            var at := Vector3(float(actor.position.x),0,float(actor.position.z))
            if str(actor.id) == character_id:
                # The field world reports its own speed (4.5 on foot, 6.0 + 1.5 x tier mounted, 9.0 flying).
                var base_speed := float(world.self.get("speed",4.5)) if world is Dictionary and world.get("self") is Dictionary else 4.5
                local_speed = base_speed*float(actor.get("movementMultiplier",1.0)) if int(actor.get("health",1)) > 0 and not paused else 0.0
                own_server_y = float(actor.position.get("y",0.0))
                if bound:
                    predictor.mover = _dungeon_predict_move
                    at.y = own_server_y
                predictor.observe(tick,at)
            else: motion_buffer("a:"+str(actor.id)).push(tick,Vector3(at.x,float(actor.position.get("y",0.0)),at.z))
        var engaged: Dictionary = {}
        for enemy in combat.get("enemies",[]):
            engaged[str(enemy.id)] = true
            motion_buffer("e:"+str(enemy.id)).push(tick,Vector3(float(enemy.position.x),float(enemy.position.get("y",0.0)),float(enemy.position.z)))
        if world is Dictionary:
            for monster in world.get("monsters",[]):
                if not engaged.has(str(monster.id)):
                    motion_buffer("e:"+str(monster.id)).push(tick,Vector3(float(monster.x),float(monster.y),float(monster.z)),float(monster.get("facing",0.0)))
    elif field is Dictionary:
        for person in field.get("people",[]):
            var at := Vector3(float(person.x),float(person.get("altitude",0)),float(person.z))
            if str(person.id) == character_id and person.get("driver") == null:
                var mode := "%d" % int(person.get("mountId",0))
                if mode != local_mode:
                    local_mode = mode
                    predictor.initialized = false
                predictor.observe(tick,at)
            elif person.get("driver") == null:
                motion_buffer(person_key(person)).push(tick,at,float(person.get("heading",0)))
            elif str(person.id) == character_id:
                local_mode = "passenger"
    elif territory is Dictionary:
        # Full-territory town under the authority: world-frame feet (y = the server's ground height).
        var own: Dictionary = territory.get("self",{})
        local_speed = float(territory.get("speed",4.5))
        predictor.mover = _town_predict_move
        predictor.observe(tick,Vector3(float(own.get("x",0)),float(own.get("y",0)),float(own.get("z",0))))
        for person in territory.get("people",[]):
            motion_buffer("t:"+str(person.id)).push(tick,Vector3(float(person.x),float(person.y),float(person.z)),float(person.get("facing",0)))
    if not territory is Dictionary and not (combat is Dictionary and not dungeon_binding.is_empty() and dungeon_collision != null):
        predictor.mover = Callable()

func _movement_input() -> Vector2:
    if get_viewport().gui_get_focus_owner() is LineEdit or scene_interpreter.running or aethernet_menu_open: return Vector2.ZERO
    return Vector2(float(Input.is_physical_key_pressed(KEY_D))-float(Input.is_physical_key_pressed(KEY_A)),
        float(Input.is_physical_key_pressed(KEY_S))-float(Input.is_physical_key_pressed(KEY_W))).limit_length()

func _town_predict_move(from: Vector3,motion3: Vector3) -> Vector3:
    return town.predict_move(from,motion3) if town != null and town.has_method("predict_move") else from

func _town_authority() -> bool:
    return town != null and town.has_method("authority_active") and town.authority_active()

# Server-authoritative town walking: the input goes to the authority as `town-move` (world XZ direction) and
# the own character is predicted on the same collision rule, reconciled to state.territory.self.
func _move_in_town_authority(movement: Vector2,delta: float) -> void:
    town_driven_frame = Engine.get_process_frames()
    var player: Node3D = actors[character_id]
    held_intent = Vector3(movement.x,0,movement.y)
    # While a territory loads (after a transfer) the held input is withdrawn, so a direction sent before the
    # client saw the transfer does not keep walking the character away from its arrival PopRange.
    if town.loading: movement = Vector2.ZERO
    _stream_move("town-move",{"x":movement.x,"z":movement.y},movement==Vector2.ZERO,delta)
    if not predictor.initialized: return
    var world: Vector3 = predictor.step(delta,clock.server_now(_seconds()),held_intent if not town.loading else Vector3.ZERO,local_speed,0.0,clock.rate/60.0)
    town_position = world-town.origin
    var moving: bool = predictor.moving
    if moving or movement.length_squared() > 0.001:
        player.rotation.y = lerp_angle(player.rotation.y,predictor.heading,1.0-exp(-delta*18.0))
    if FootJumpMotion.place(player,town_position,moving).is_empty():
        _play(player,"move_forward" if moving else "idle")

# Other characters in the same territory (state.territory.people), drawn at the playback tick.
func _sync_town_people(delta: float) -> void:
    var wanted := {}
    var territory = state.get("territory")
    for person in (territory.get("people",[]) if territory is Dictionary else []):
        var key := "town:"+str(person.id)
        wanted[key] = true
        var buffer = motion_buffers.get("t:"+str(person.id))
        if buffer == null or buffer.is_empty(): continue
        var node: Node3D = actors.get(key)
        if node == null:
            var shown: Dictionary = person.duplicate()
            shown["job"] = person.get("jobId","")
            node = _actor(key,str(person.get("weapon","")),-1,shown)
        var at: Vector3 = buffer.sample(render_tick)-town.origin
        FootJumpMotion.place(node,at,buffer.moving)
        if buffer.moving: node.rotation.y = lerp_angle(node.rotation.y,buffer.yaw,1-exp(-delta*12))
        _play(node,"move_forward" if buffer.moving else "idle")
    for id in actors.keys():
        if str(id).begins_with("town:") and not wanted.has(id): _remove_actor(id)

func _move_in_town(movement: Vector2,delta: float) -> void:
    if _town_authority():
        _move_in_town_authority(movement,delta)
        return
    var player: Node3D = actors[character_id]
    if movement.length_squared() > 0.001:
        town_position = town.move_player(town_position,movement,delta)
        player.rotation.y = lerp_angle(player.rotation.y,atan2(movement.x,movement.y),1.0-exp(-delta*18.0))
    var moving:=movement.length_squared()>0.001
    if FootJumpMotion.place(player,town_position,moving).is_empty():
        _play(player,"move_forward" if moving else "idle")

# Field zone reached through a town exit: the exit's own territory when this client has that field,
# otherwise the town's existing field gate zone (Central Thanalan 141 has no field yet, so its exit enters
# Western Thanalan 140 exactly as the old gate did).
func _field_zone_for_exit(territory: int) -> int:
    for zone in adventure.get("fields",[]):
        if int(zone.id)==territory: return territory
    return int(town.travel.get("territoryId",territory))

func _process_town(delta: float) -> void:
    var authority := _town_authority()
    if automated_check:
        # Checks drive _move_in_town themselves; with the authority an undriven frame still reconciles.
        if not authority: FootJumpMotion.place(actors[character_id],town_position,false)
        elif Engine.get_process_frames()-town_driven_frame > 1: _move_in_town_authority(Vector2.ZERO,delta)
    else: _move_in_town(Vector2.ZERO if journal.visible or scene_interpreter.running or interaction_busy else orbit.to_world(_movement_input()),delta)
    backdrop.visible=not town.inside_gate
    if "camera_anchor" in town: town.camera_anchor = town_position
    if authority:
        # Exits, transfers and field entry are the authority's; the scene follows its territoryId (_refresh).
        town.update(town_position,delta)
        native_music.update_listener(town_position+town.origin,false)
        _sync_town_people(delta)
    elif town.has_method("update"):
        # Full territory: original ExitRanges. 130 <-> 131 transfers locally with a short load; exits to
        # territories without a streamed scene make the same field-enter call as the old gate.
        var event: Dictionary = town.update(town_position,delta)
        if event.has("teleport"):
            town_position = event.teleport
            if actors.has(character_id): FootJumpMotion.place(actors[character_id],town_position,false)
            if event.has("territory"):
                orbit.place(camera,town_position,town.camera_offset(false),TOWN_LOOK)
                town_station = ""
                _enter_town_music()
        if event.has("field"):
            orbit.follow(camera,town_position,town.camera_offset(false),TOWN_LOOK,delta,6.0,_town_ground)
            if not town_gate_requested:
                town_gate_requested=true
                _command("field-enter",{"zoneId":_field_zone_for_exit(int(event.field))})
            return
        native_music.update_listener(town_position+town.origin,false)
    elif town.at_field_exit(town_position):
        if not town_gate_requested:
            town_gate_requested=true
            _command("field-enter",{"zoneId":int(town.travel.territoryId)})
        return
    town_gate_requested=false
    var station: String = town.nearest_station(town_position)
    var exit_hint: String = town.exit_hint(town_position) if town.has_method("exit_hint") else ""
    if town.inside_gate:town_hint.text="前往"+town.field_name()
    elif town.has_method("update") and town.loading:town_hint.text=""
    elif station.is_empty() and not exit_hint.is_empty():town_hint.text=exit_hint
    elif station=="aetheryte":town_hint.text="E　"+town.crystal_name()
    elif station=="aethernet":town_hint.text="E　"+town.resident_name(station)
    else:town_hint.text = "WASD 移動　空白鍵 跳躍" if station.is_empty() else "E　" + (town.station_role(station) if town.has_method("station_role") else str(SafeTown.STATIONS[station].role))
    if station != "": town.turn_to_player(station,town_position,delta)
    if not town_station.is_empty() and station != town_station:
        town_station = ""
        _refresh_town_menu(state.character.career)
    if town_station.is_empty() or town_station in ["aetheryte","aethernet"]:
        orbit.follow(camera,town_position,town.camera_offset(false),TOWN_LOOK,delta,6.0,_town_ground)
        return
    # Conversation close-up with a resident: a fixed composition, not orbitable.
    var face: Vector3 = town.face_position(town_station)
    var toward_player: Vector3 = town_position - town.station_position(town_station)
    toward_player.y = 0
    toward_player = toward_player.normalized() if toward_player.length_squared()>0.01 else Vector3.BACK
    var side = Vector3.UP.cross(toward_player)
    var target = face - Vector3.UP*0.21 - side*0.42
    var eye = face + toward_player*1.35 + side*0.47 + Vector3.UP*0.10
    if town.has_method("camera_occlusion"): eye = town.camera_occlusion(target,eye)
    camera.position = camera.position.lerp(eye,1.0-exp(-delta*6.0))
    if camera.position.distance_squared_to(target)>0.0001: camera.look_at(target)


# The authority's `state.mode` ("town", "field", "dungeon"; serialised since 2026-12-05, equal to `location`); an older authority
# without the key is read through `location`.
func _mode(snapshot: Dictionary) -> String:
    return str(snapshot.get("mode",snapshot.get("location","town")))
