extends SceneTree

func _initialize() -> void: call_deferred("verify")

func verify() -> void:
    var settings=OS.get_cmdline_user_args()[0]
    var config=JSON.parse_string(FileAccess.get_file_as_string(settings))
    var client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    await process_frame
    client.automated_check=true
    client.api.base_url=config.url
    client.api.token=config.token
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    if not client.catalog.has("abilities"):
        push_error("Unable to load the ability catalog: "+client.api.last_error)
        quit(2)
        return
    for a in client.catalog.abilities: client.abilities[a.id]=a
    FileAccess.open(settings.get_base_dir().path_join("client-ready"),FileAccess.WRITE).store_line("ready")
    var snapshot={}
    while snapshot.get("location")!="dungeon":
        await create_timer(.1).timeout
        snapshot=await client.api.request("/api/state?characterId="+str(config.id))
    client.character_id=config.id
    client._apply_state(snapshot)
    if client.state.get("location")!="dungeon" or client.state.combat.actors.size()!=1:
        print("Unexpected state: ",client.state.get("location")," ",client.page)
        quit(2)
        return
    var dest=client.project_root.path_join("evidence/client/healing")
    if not client.job_hud.cooldown_views.has("cnj.cure") or not client.job_hud.cooldown_views.has("cnj.stone"):
        push_error("The HUD did not display both learned actions.")
        quit(6)
        return
    DirAccess.make_dir_recursive_absolute(dest)
    if not is_instance_valid(client.auto_button):
        print("Auto-cast control missing on ",client.page)
        quit(3)
        return
    var wound_deadline=Time.get_ticks_msec()+50000
    while Time.get_ticks_msec()<wound_deadline:
        var self_actor=client.state.combat.actors[0]
        if not self_actor.autoCast and self_actor.health<650:
            if self_actor.health<=0:
                push_error("Healer down before auto-casting was enabled.")
                quit(5)
                return
            FileAccess.open(settings.get_base_dir().path_join("health-before"),FileAccess.WRITE).store_string(str(int(self_actor.health)))
            client.auto_button.pressed.emit()
            break
        await process_frame
    var deadline=Time.get_ticks_msec()+16000
    var cast_seen=false
    var healed=false
    while Time.get_ticks_msec()<deadline:
        await process_frame
        if client.state.combat==null: continue
        var actor=client.state.combat.actors[0]
        if not cast_seen and actor.cast is Dictionary and actor.cast.abilityId=="cnj.cure":
            var cure=client.job_hud.cooldown_views["cnj.cure"]
            var stone=client.job_hud.cooldown_views["cnj.stone"]
            if cure.texture==null or cure.frames.size()!=81 or not cure.visible or cure.seconds.text!=stone.seconds.text:
                push_error("The original recast sweep and the paired skill countdown are missing.")
                quit(7)
                return
            cast_seen=true
            await RenderingServer.frame_post_draw
            root.get_texture().get_image().save_png(dest+"/solo-reading-cure.png")
        if not healed and client.event_log.text.contains("自己 +"):
            # Let the recipient's native impact effect advance beyond its first frame.
            await create_timer(.22).timeout
            await RenderingServer.frame_post_draw
            root.get_texture().get_image().save_png(dest+"/solo-cure-impact.png")
            healed=true
        if cast_seen and healed: quit(0);return
    print("Self-Cure capture expired. Cast=",cast_seen," effect=",healed," text=",client.event_log.text," status=",client.status.text," last=",client.state.combat.actors[0])
    quit(4)
