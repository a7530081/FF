extends "check_player_jump.gd"

var passenger_api
var passenger_id: String

func passenger_command(kind: String,args: Dictionary={}) -> Dictionary:
    return await passenger_api.request("/api/command",{"requestId":passenger_api.operation_id(),
        "characterId":passenger_id,"kind":kind,"args":args})

func clip(node: Node3D) -> String:
    return node.get_node(node.get_meta("animation_player_path")).current_animation

func run() -> void:
    var fixture=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    client=load("res://Main.tscn").instantiate()
    client.api.free()
    client.api=preload("check_combat_controls.gd").RecordedApi.new()
    root.add_child(client)
    client.api.base_url=fixture.url
    client.api.token=fixture.token
    client.character_id=fixture.character
    passenger_api=preload("res://Authority.gd").new()
    root.add_child(passenger_api)
    passenger_api.base_url=fixture.url
    passenger_api.token=fixture.locked.token
    passenger_id=fixture.locked.character
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for ability in client.catalog.abilities: client.abilities[ability.id]=ability
    directory=client.project_root.path_join("evidence/client/travel/jump")
    DirAccess.make_dir_recursive_absolute(directory)
    await client._poll()
    await client._command("field-enter",{"zoneId":140})
    await client._command("field-auto",{"enabled":false})
    check((await passenger_command("field-enter",{"zoneId":140})).get("accepted",false),"Passenger entered the field")
    await preload("res://ClientTestInput.gd").summon_mount(client,318)
    await client._command("field-boarding",{"open":true})
    check((await passenger_command("field-board",{"driverId":client.character_id})).get("accepted",false),"Independent passenger boarded")
    await client._poll()
    var until_ms=Time.get_ticks_msec()+5000
    while Time.get_ticks_msec()<until_ms and client.field_world.riders.size()!=2: await process_frame
    if client.field_world.riders.size()==2:
        await test_jump()
    else: check(false,"Two seats did not become available")
    await passenger_command("field-dismount")
    await client._command("field-dismount")
    var capture_kind="headless" if DisplayServer.get_name()=="headless" else "gpu"
    FileAccess.open(directory.path_join("seated-"+capture_kind+".json"),FileAccess.WRITE).store_string(JSON.stringify({
        "passed":failures.is_empty(),"errors":failures,"observations":observations,
        "fixture":"Two independently authenticated THM characters in Western Thanalan. Mount collection and flight eligibility seeded only in the driver's disposable career."},"  "))
    print("SEATED JUMP ",failures)
    client.set_process(false)
    client.native_music.select_cue("","")
    await create_timer(.6).timeout
    client.queue_free()
    passenger_api.queue_free()
    await process_frame
    quit(0 if failures.is_empty() else 1)

func test_jump() -> void:
    var mount=client.field_world.vehicles[client.character_id]
    var driver=client.actors[client.character_id]
    var passenger=client.actors[passenger_id]
    check(driver.get_parent().bone_name=="n_mount" and passenger.get_parent().bone_name=="n_mount_a","Driver and passenger occupied their original different seat bones")
    var denied=await passenger_command("jump")
    var denied_reason=str(denied.get("reason",passenger_api.last_error))
    check(not denied.get("accepted",false) and (denied_reason.contains("field-unavailable") or denied_reason.contains("目前無法控制跳躍")),"Passenger cannot take over jump control")
    var local_seat: Transform3D=passenger.transform
    await shot("gl-is-ground")
    tap_space()
    var deadline=Time.get_ticks_msec()+4500
    var samples={}
    var peak=0.0
    var paired=false
    var landed=false
    var remote={}
    while Time.get_ticks_msec()<deadline:
        await process_frame
        var driver_snapshot=me(client.state.field.people)
        var others=client.state.field.people.filter(func(p):return p.id==passenger_id)
        if others.is_empty():continue
        var other=others[0]
        var phase=str(mount.get_meta("native_jump_phase",""))
        var height=float(mount.get_meta("drawn_jump_height",0.0))
        if phase=="jump_loop" and height>peak:peak=height
        if driver_snapshot.get("jump") is Dictionary and other.get("jump") is Dictionary:
            paired=paired or (other.jump.startTick==driver_snapshot.jump.startTick and other.jump.height==driver_snapshot.jump.height and driver_snapshot.jump.height>0)
            check(other.driver==client.character_id and other.seat==1 and other.altitude==0,"Passenger shared the ground ride, with flight altitude zero")
        if not phase.is_empty() and not samples.has(phase):
            samples[phase]={"vehicle":clip(mount),"driver":clip(driver),"passenger":clip(passenger),"drawnHeight":height}
        if phase=="jump_loop" and height>0.43 and remote.is_empty():
            check(passenger.transform.is_equal_approx(local_seat),"Passenger kept its single native seat transform in midair")
            var reply=await passenger_api.request("/api/state?characterId="+passenger_id)
            var rows: Array=reply.field.people
            var riders=rows.filter(func(row):return row.get("jump") is Dictionary)
            if riders.size()==2:
                remote={"commonTick":riders[0].jump.startTick,"sameTick":riders[0].jump.startTick==riders[1].jump.startTick,
                    "observedHeight":riders[0].jump.height,"sameHeight":riders[0].jump.height==riders[1].jump.height}
            await shot("gl-is-shared-air")
        if not samples.is_empty() and not driver_snapshot.get("jump") is Dictionary and phase.is_empty():
            landed=absf(height)<.01 and not other.get("jump") is Dictionary and passenger.get_parent().bone_name=="n_mount_a"
            if landed:break
    check(samples.get("jump_loop",{}).get("vehicle")=="cbnm_jump_2" and samples.get("jump_land",{}).get("vehicle")=="cbnm_jump_3","Mount played its separate native ground-jump takes")
    check(samples.get("jump_loop",{}).get("driver")=="rider/cbnm_mt_jump_lp0" and samples.get("jump_loop",{}).get("passenger")=="rider/cbnm_mt_id0","Native driver jump and passenger seat pose played together")
    check(peak>.45 and paired and landed and remote.get("sameTick",false) and remote.get("sameHeight",false),"Both owners observed one vehicle trajectory and landed still seated")
    await create_timer(.15).timeout
    check(clip(driver)=="rider/cbnm_mt_id0" and clip(mount)=="cbnm_id0","Mount and driver resumed their idle clips")
    await shot("gl-is-landed")
    observations={"zone":140,"mount":318,"peakDrawnHeight":peak,"poseSamples":samples,"pairedAuthoritativeSnapshot":paired,
        "passengerOwnSession":remote,"passengerCommandReason":denied_reason,"landedSeated":landed,
        "driverCommands":client.api.commands.filter(func(c):return c.kind=="jump"),
        "manualFlight":not client.field_world.automatic_takeoff}
