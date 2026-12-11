extends SceneTree

var client
var directory: String
var failures: Array[String] = []
var observations = {}
var photo_centers = {}

func _initialize() -> void:
    call_deferred("run")

func key(physical: Key, pressed: bool, repeat: bool=false) -> void:
    var event := InputEventKey.new()
    event.physical_keycode = physical
    event.keycode = physical
    event.pressed = pressed
    event.echo = repeat
    Input.parse_input_event(event)
    Input.flush_buffered_events()

func tap_space() -> void:
    key(KEY_SPACE,true)
    key(KEY_SPACE,false)

func check(value: bool, message: String) -> void:
    if not value:
        failures.append(message)
        push_error(message)

func me(rows: Array) -> Dictionary:
    for row in rows:
        if row.id == client.character_id:
            return row
    return {}

func jump_state():
    match client.page:
        "town": return client.state.get("townJump")
        "field": return me(client.state.field.people).get("jump")
        "dungeon": return me(client.state.combat.actors).get("jump")
    return null

func relative_height() -> float:
    var pos: Vector3 = client.actors[client.character_id].global_position
    match client.page:
        "town": return pos.y-client.town_position.y
        "field": return pos.y-client.field_world.terrain.height_at(pos.x,pos.z)
        "dungeon": return pos.y-client._ground_height(pos.x,pos.z)
    return 0.0

func shot(filename: String) -> void:
    if DisplayServer.get_name() == "headless":
        return
    await RenderingServer.frame_post_draw
    var image: Image = root.get_texture().get_image()
    if client.actors.has(client.character_id):
        var center: Vector2 = client.camera.unproject_position(client.actors[client.character_id].global_position+Vector3.UP*.8)
        photo_centers[filename] = [center.x,center.y]
    check(image.save_png(directory.path_join(filename+".png"))==OK,"Could not save "+filename)

func check_jump(page: String) -> void:
    if client.page != page or not client.actors.has(client.character_id):
        check(false,"Unable to enter "+page+" with the playable character")
        return
    await create_timer(0.45).timeout
    var baseline = relative_height()
    var start = Time.get_ticks_msec()
    var samples = []
    var starts = {}
    var max_height = 0.0
    var repeated = false
    var image_taken = false
    var landed = false
    var peak = 0.0
    var first_snapshot = {}
    var observed_clips = {}
    var raw_error = false
    await shot(page+"-ground")
    tap_space()
    while Time.get_ticks_msec()-start < 4200:
        await process_frame
        var jump = jump_state()
        raw_error = raw_error or "HTTP " in client.status.text or "{\"accepted\"" in client.status.text
        var height = relative_height()-baseline
        max_height = maxf(max_height,height)
        if jump is Dictionary:
            starts[int(jump.startTick)] = true
            if first_snapshot.is_empty():
                first_snapshot = jump.duplicate(true)
            peak = maxf(peak,float(jump.peak))
        var elapsed = Time.get_ticks_msec()-start
        if samples.is_empty() or elapsed-samples[-1].ms>=36:
            var anim = client.actors[client.character_id].find_children("*","AnimationPlayer",true,false)
            if not anim.is_empty(): observed_clips[str(anim[0].current_animation)] = true
            samples.append({"ms":elapsed,"actorAboveGround":snappedf(height,.001),"phase":jump.get("phase") if jump is Dictionary else null,
                "clip":str(anim[0].current_animation) if not anim.is_empty() else ""})
        if jump is Dictionary and height>0.1 and not repeated:
            repeated = true
            tap_space()
        if jump is Dictionary and not image_taken and height>maxf(.12,peak*.50):
            image_taken = true
            await shot(page+"-air")
        if repeated and not jump is Dictionary and absf(height)<.08:
            landed = true
            break
    var first_start = int(first_snapshot.get("startTick",-1))
    check(repeated and image_taken and landed and max_height>.12,page+" did not visibly rise and land after Space")
    check(starts.size()==1,page+" started a second jump while airborne")
    check(not raw_error,page+" showed a transport error for a repeated Space press")
    check(observed_clips.has("jump_air") and observed_clips.has("jump_land"),page+" did not display the original air and landing poses")
    check(peak>0.0 and max_height>peak*.7 and max_height<peak*1.2,page+" character motion did not reach the authority jump arc")
    var next_tick = -1
    var landed_again = false
    if landed:
        tap_space()
        var second_start = Time.get_ticks_msec()
        while Time.get_ticks_msec()-second_start < 3200:
            await process_frame
            var jump = jump_state()
            if jump is Dictionary:
                next_tick = int(jump.startTick)
            elif next_tick > first_start and absf(relative_height()-baseline)<.08:
                landed_again = true
                break
    check(landed_again,page+" did not allow a fresh jump after landing")
    observations[page] = {"baselineAboveGround":baseline,"firstSnapshot":first_snapshot,
        "maxActorRise":max_height,"repeatSpaceIssued":repeated,"firstJumpStartTicks":starts.keys(),
        "landed":landed,"secondJumpStartTick":next_tick,"secondLanding":landed_again,"rawErrorVisible":raw_error,
        "observedClips":observed_clips.keys(),"samples":samples}

func mounted_height(person: Dictionary) -> float:
    var vehicle: Node3D = client.field_world.vehicles[client.character_id]
    return vehicle.global_position.y-client.field_world.terrain.height_at(person.x,person.z)

func check_mount(unlocked: bool) -> void:
    check(not client.field_world.automatic_takeoff,"Fresh character did not default to manual takeoff")
    await preload("res://ClientTestInput.gd").summon_mount(client,15)
    var person = me(client.state.field.people)
    if int(person.mountId)!=15 or client.state.field.flightUnlocked!=unlocked:
        check(false,"Unicorn or the expected territory flight entitlement did not load.")
        return
    var label = "mount-unlocked" if unlocked else "mount-locked"
    var jump_limit = 0.0
    var first_tick = -1
    var held_flight = false
    var start = Time.get_ticks_msec()
    var echoed = false
    key(KEY_SPACE,true)
    while Time.get_ticks_msec()-start < 3500:
        await process_frame
        person = me(client.state.field.people)
        if person.get("jump") is Dictionary:
            first_tick = int(person.jump.startTick)
            jump_limit = maxf(jump_limit,mounted_height(person))
            if not echoed and person.jump.height>.15:
                key(KEY_SPACE,true,true)
                echoed = true
        held_flight = held_flight or float(person.altitude)>.02
        if first_tick>=0 and not person.get("jump") is Dictionary and absf(mounted_height(person))<.08: break
    key(KEY_SPACE,false)
    var grounded = float(person.altitude)<.02 and not person.get("jump") is Dictionary and absf(mounted_height(person))<.08
    check(echoed and jump_limit>.15 and grounded and not held_flight,label+" held Space / key repeat must produce one ground jump")
    tap_space()
    start = Time.get_ticks_msec()
    var second_tick = -1
    while Time.get_ticks_msec()-start < 2000:
        await process_frame
        person = me(client.state.field.people)
        if person.get("jump") is Dictionary and person.jump.height>.14:
            second_tick = int(person.jump.startTick)
            await shot(label+"-jump")
            break
    check(second_tick>first_tick,label+" second ground jump did not start")
    key(KEY_SPACE,true)
    var attained_altitude = 0.0
    var new_jump_tick = false
    start = Time.get_ticks_msec()
    while Time.get_ticks_msec()-start < 2300:
        await process_frame
        person = me(client.state.field.people)
        attained_altitude = maxf(attained_altitude,float(person.altitude))
        if person.get("jump") is Dictionary and int(person.jump.startTick)!=second_tick:
            new_jump_tick = true
        if unlocked and attained_altitude>1.35: break
    key(KEY_SPACE,false)
    await create_timer(.45).timeout
    var hover: float = me(client.state.field.people).altitude
    await create_timer(.4).timeout
    var hover_next: float = me(client.state.field.people).altitude
    check(not new_jump_tick,label+" airborne second Space created another ground jump")
    if unlocked:
        check(attained_altitude>1.0 and hover>.5 and absf(hover-hover_next)<.15,"Second Space failed to enter flight and hover")
        await shot("mounted-flight")
        key(KEY_CTRL,true)
        var descent = Time.get_ticks_msec()
        while Time.get_ticks_msec()-descent < 4200 and float(me(client.state.field.people).altitude)>.02:
            await process_frame
        key(KEY_CTRL,false)
    else:
        check(attained_altitude<.02 and absf(mounted_height(person))<.08,"Territory-locked mount flew on second Space")
    var landed = float(me(client.state.field.people).altitude)<.03
    check(landed,label+" did not return to the field terrain")
    observations[label] = {"mountId":15,"flightUnlocked":unlocked,"firstHoldGroundJumpTick":first_tick,
        "firstHoldMaxDrawnJump":jump_limit,"keyboardEchoIssued":echoed,"firstHoldEnteredFlight":held_flight,
        "landedWhileHeld":grounded,"secondGroundJumpTick":second_tick,"secondPressMaxFlightAltitude":attained_altitude,
        "hover":hover,"hoverAfter400ms":hover_next,"secondPressRestartedGroundJump":new_jump_tick,"landed":landed}
    await client._command("field-dismount")

func click_button(button: Button) -> void:
    var point = button.get_global_rect().get_center()
    var motion = InputEventMouseMotion.new()
    motion.position = point
    motion.global_position = point
    root.push_input(motion,true)
    for down in [true,false]:
        var mouse = InputEventMouseButton.new()
        mouse.position = point
        mouse.global_position = point
        mouse.button_index = MOUSE_BUTTON_LEFT
        mouse.pressed = down
        root.push_input(mouse,true)
        await process_frame

func check_auto_mode() -> void:
    key(KEY_M,true)
    key(KEY_M,false)
    await create_timer(.2).timeout
    var selected: Button
    for button in client.panel.find_children("*","Button",true,false):
        if button.text=="飛行操作類型　手動" and button.is_visible_in_tree():
            selected = button
            break
    if selected==null:
        check(false,"M did not open the manual flight setting")
        return
    await click_button(selected)
    var switched = client.field_world.automatic_takeoff
    check(switched,"Clicking the manual flight setting did not enable automatic flight")
    await shot("mount-control-setting")
    key(KEY_ESCAPE,true)
    key(KEY_ESCAPE,false)
    await create_timer(.22).timeout
    await client._command("field-leave")
    await client._command("field-enter",{"zoneId":140})
    var retained = client.field_world.automatic_takeoff
    check(retained,"The chosen flight setting was lost when entering the field again")
    await preload("res://ClientTestInput.gd").summon_mount(client,15)
    var start = Time.get_ticks_msec()
    var ground_jump = false
    var altitude = 0.0
    tap_space()
    while Time.get_ticks_msec()-start < 2000:
        await process_frame
        var person = me(client.state.field.people)
        ground_jump = ground_jump or person.get("jump") is Dictionary
        altitude = maxf(altitude,float(person.altitude))
        if altitude>.02: break
    check(not ground_jump and altitude>.02,"Automatic mode did not fly with one Space press")
    observations["mount-automatic"] = {"clickedViaTravelMenu":switched,"persistedOnReentry":retained,
        "oneTapFlightAltitude":altitude,"groundJumpTriggered":ground_jump}
    key(KEY_CTRL,true)
    await create_timer(.55).timeout
    key(KEY_CTRL,false)
    await client._command("field-dismount")

func run() -> void:
    var fixture = JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    client = load("res://Main.tscn").instantiate()
    root.add_child(client)
    client.api.base_url = fixture.url
    client.api.token = fixture.token
    client.catalog = await client.api.request("/api/catalog")
    client.adventure = await client.api.request("/api/adventure")
    for ability in client.catalog.abilities: client.abilities[ability.id] = ability
    directory = client.project_root.path_join("evidence/client/movement")
    client.character_id = fixture.character
    await client._poll()
    await check_jump("town")
    await client._command("field-enter",{"zoneId":140})
    await client._command("field-auto",{"enabled":false})
    await check_jump("field")
    if client.page=="field":
        await check_mount(true)
        await check_auto_mode()
        await client._command("field-leave")
    await client._command("enter",{"routeId":"windcut.quarry","buildId":"thm.foundation"})
    await check_jump("dungeon")
    client.api.token = fixture.locked.token
    client.character_id = fixture.locked.character
    await client._poll()
    await client._command("field-enter",{"zoneId":140})
    await client._command("field-auto",{"enabled":false})
    if client.page=="field":
        await check_mount(false)
    else:
        check(false,"Could not enter the locked-flight territory with the second owner")
    var out = FileAccess.open(directory.path_join("jump-check.json"),FileAccess.WRITE)
    out.store_string(JSON.stringify({"passed":failures.is_empty(),"errors":failures,"observations":observations,"captureCenters":photo_centers,
        "rendered":DisplayServer.get_name()!="headless","scope":"Ordinary Godot Space key events, real character root and local authority. Only mount, flight and dungeon prerequisites were seeded in an isolated career."},"  "))
    out.close()
    print("JUMP RESULTS ",JSON.stringify(failures))
    client.set_process(false)
    if client.page=="field": await client._command("field-leave")
    client.native_music.select_cue("","")
    client.encounter_view.reset_run()
    client.spell_effects.clear()
    await create_timer(.65).timeout
    client.queue_free()
    await process_frame
    await process_frame
    quit(0 if failures.is_empty() else 1)
