extends SceneTree

func _initialize() -> void: call_deferred("capture")

func capture() -> void:
    var f=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    var client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    await process_frame
    client.automated_check=true
    client.api.base_url=f.baseUrl
    client.api.token=f.token
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for a in client.catalog.abilities: client.abilities[a.id]=a
    client.character_id=f.characterId
    await client._poll()
    if client.page!="field" or client.field_world==null or client.field_world.terrain.geometry==null:
        quit(3)
        return
    if client.field_world.terrain.geometry.loaded_instances<1 or client.field_world.wildlife.is_empty():
        quit(4)
        return
    if client.field_world.riders.size()!=int(f.expectedRiders):
        push_error("Authority / rendered seat count mismatch")
        quit(5)
        return
    var audio_checks={}
    var music=client.native_music
    if f.name=="mount-audio":
        for id in [15,222,318,247]:
            await preload("res://ClientTestInput.gd").summon_mount(client,id)
            await create_timer(.2).timeout
            audio_checks["music-%d"%id]=music.cue=="mount.%d"%id and music.evidence().playing
            var events=client.field_world.mount_effects
            audio_checks["summon-%d"%id]=events.played.count("%d-call"%id)==1
            if id==247:
                var actor=client.field_world.vehicles[client.character_id]
                var anim=actor.get_node(actor.get_meta("animation_player_path"))
                audio_checks["ground-form"]=anim.current_animation=="cbnm_id0"
                await form_shot(client,"ground")
                await client._command("jump",{"automaticTakeoff":true})
                await client._command("field-move",{"x":0,"y":1,"z":0})
                await create_timer(.32).timeout
                await client._command("field-move",{"x":0,"y":0,"z":0})
                audio_checks["takeoff"]=anim.current_animation=="cbnm_fmt_takeoff"
                await create_timer(2.4).timeout
                await client._poll()
                audio_checks["air-form"]=anim.current_animation=="cbnm_fmt_id0"
                await form_shot(client,"air")
                # Refresh the short-lived input until the authority reports touchdown.
                for step in 18:
                    await client._command("field-move",{"x":0,"y":-1,"z":0})
                    var pilot=client.state.field.people.filter(func(p):return p.id==client.character_id)[0]
                    if float(pilot.altitude)<=.01: break
                    await create_timer(.09).timeout
                await client._command("field-move",{"x":0,"y":0,"z":0})
                audio_checks["landing"]=anim.current_animation=="cbnm_fmt_landing"
                await create_timer(1.6).timeout
                await client._poll()
                audio_checks["returned-ground-form"]=anim.current_animation=="cbnm_id0"
            await client._command("field-dismount")
            audio_checks["dismount-%d"%id]=events.played.count("%d-bye"%id)==1 and not music.cue.begins_with("mount.")
    if f.name in ["gl-is-two-riders","gl-is-passenger"]:
        audio_checks["driver-or-passenger-music"]=music.cue=="mount.318" and music.evidence().playing
    if false in audio_checks.values():
        push_error("Mount audio mismatch "+str(audio_checks))
        quit(6)
        return
    for i in 35: await process_frame
    await RenderingServer.frame_post_draw
    var path=client.project_root.path_join("evidence/client/field/"+str(f.name)+".png")
    root.get_texture().get_image().save_png(path)
    var report=FileAccess.open(path.get_basename()+".json",FileAccess.WRITE)
    report.store_string(JSON.stringify({"zoneId":client.state.field.zoneId,"region":client.header.text,"audioChecks":audio_checks,
        "nativeInstances":client.field_world.terrain.geometry.loaded_instances,"wildCreatures":client.field_world.wildlife.size(),
        "residentSpecies":client.field_world.wildlife.values().map(func(m):return m.get_meta("resident_name","")),
        "identifiedRiders":client.field_world.riders.size(),"sky":client.view_environment.environment.background_mode==Environment.BG_SKY,
        "panelButtons":client.panel.find_children("*","Button",true,false).map(func(b):return b.text)},"  "))
    report.close()
    quit(0)

func form_shot(client: Node,form: String) -> void:
    await RenderingServer.frame_post_draw
    var path=client.project_root.path_join("evidence/travel/cruise-chaser-"+form+".png")
    root.get_texture().get_image().save_png(path)
