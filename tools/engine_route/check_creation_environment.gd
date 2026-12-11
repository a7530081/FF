extends SceneTree

func drag(button: MouseButton, point: Vector2):
    var press := InputEventMouseButton.new()
    press.button_index=button
    press.position=point
    press.pressed=true
    root.push_input(press,true)
    var motion := InputEventMouseMotion.new()
    motion.relative=Vector2(45,0)
    motion.position=point+motion.relative
    root.push_input(motion,true)
    press.position=motion.position
    press.pressed=false
    root.push_input(press,true)

func _initialize():
    call_deferred("verify")

func verify():
    var client = load("res://Main.gd").new()
    root.add_child(client)
    var project: String = client.project_root
    client.catalog = JSON.parse_string(FileAccess.get_file_as_string(project + "/data/jobs/blackmage-v31.json"))
    for skill in client.catalog.abilities: client.abilities[skill.id] = skill
    var music=client.native_music
    music.capture=AudioEffectCapture.new()
    AudioServer.add_bus_effect(music.bus_index,music.capture)
    AudioServer.set_bus_mute(music.bus_index,true)
    client._clear_panel("characters")
    var selection_player=music.players[music.active_player]
    client._show_create()
    for i in 12: await process_frame
    await RenderingServer.frame_post_draw
    var active = root.get_texture().get_image()
    var base := project + "/evidence/client/creation/"
    var saved = active.save_png(base + "aetherial-in-game.png")
    client.creation_environment.hide()
    await process_frame
    await RenderingServer.frame_post_draw
    var control = root.get_texture().get_image()
    var differences := 0
    var samples := 0
    for y in range(30, active.get_height()-50, 9):
        for x in range(int(active.get_width()*.72), active.get_width()-12, 9):
            var a = active.get_pixel(x,y)
            var b = control.get_pixel(x,y)
            if abs(a.b - b.b) + abs(a.g - b.g) > .015: differences += 1
            samples += 1
    client._show_create()
    var reused: bool = client.creation_environment.get_child_count() == 4
    var framing=client.panel.find_child("PreviewFraming",true,false)
    var full_position: Vector3 = client.camera.position
    framing.pressed.emit()
    for i in 3: await process_frame
    await RenderingServer.frame_post_draw
    var closeup: bool = client.preview_closeup and client.camera.position.distance_to(full_position)>1.0
    root.get_texture().get_image().save_png(base + "face-camera.png")
    framing.pressed.emit()
    var restored: bool = client.camera.position.is_equal_approx(full_position)
    var point = root.get_visible_rect().size * .5
    var rotation: float = client.actors.preview.rotation.y
    drag(MOUSE_BUTTON_LEFT,point)
    var orbit: Vector3 = client.camera.position
    var orbit_only: bool = orbit.distance_to(full_position)>.2 and is_equal_approx(rotation,client.actors.preview.rotation.y)
    drag(MOUSE_BUTTON_RIGHT,point)
    var actor_only: bool = absf(rotation-client.actors.preview.rotation.y)>.2 and client.camera.position.is_equal_approx(orbit)
    client.panel.find_child("CustomizeAppearance",true,false).pressed.emit()
    await process_frame
    var portraits_ok:=true
    var portrait_count:=0
    for group in [0,1]:
        var editor=client.appearance_panel
        editor.group.select(group)
        editor.group.item_selected.emit(group)
        for option in editor.grid.get_children():
            portrait_count+=1
            var native=JSON.parse_string(FileAccess.get_file_as_string(project+"/evidence/client/creation/tc-creation-identities.json"))
            var parts=str(option.name).split("_")
            var row=native.menus[0]["faces" if parts[0]=="faceId" else "hairs"].filter(func(o): return int(o.id)==int(parts[1]))[0]
            var image_path=project+"/state/conversion-cache/creation/portraits/%d.png"%int(row.iconId)
            portraits_ok=portraits_ok and option.icon!=null and Image.load_from_file(image_path).get_data()==option.icon.get_image().get_data()
        editor.grid.get_child(-1).pressed.emit()
    client.appearance_panel.group.select(0)
    client.appearance_panel.group.item_selected.emit(0)
    await process_frame
    await RenderingServer.frame_post_draw
    root.get_texture().get_image().save_png(base + "native-face-selection.png")
    var camera_before: Vector3 = client.camera.position
    drag(MOUSE_BUTTON_LEFT,client.appearance_panel.get_global_rect().get_center())
    var guarded: bool = camera_before.is_equal_approx(client.camera.position)
    client._clear_panel("town")
    await create_timer(1.5).timeout
    var playback=music.evidence()
    var track=music.cues.get("system.character",{})
    var continuity: bool=selection_player==music.players[music.active_player] and music.transitions.size()==1
    var audio_ok: bool=playback.cue=="system.character" and playback.playing and playback.mixedPeak>0 and continuity and selection_player.stream.loop and absf(selection_player.stream.loop_offset-track.audio.loop.startSeconds)<.0001
    music.update_state({"character":{"career":{"startingTownId":"gridania"}}})
    var changed_to_town: bool=music.cue.begins_with("town.") and music.players[music.active_player]!=selection_player
    var passed: bool = audio_ok and changed_to_town and closeup and restored and orbit_only and actor_only and guarded and portraits_ok and portrait_count>=7 and reused and not client.creation_environment.visible and saved == OK and differences > samples*.20
    var file = FileAccess.open(base + "aetherial-render.json",FileAccess.WRITE)
    file.store_string(JSON.stringify({"passed":passed,"nativeLayers":client.creation_environment.get_child_count(),
        "changedBackgroundSamples":differences,"samples":samples,"faceCloseup":closeup,"restoredFullLength":restored,
        "nativePortraitMatches":portrait_count if portraits_ok else 0,"leftOrbitsCamera":orbit_only,
        "rightTurnsCharacter":actor_only,"editingPaneConsumesDrag":guarded,
        "musicSource":track.nativePath,"characterMusicContinues":continuity,"originalMusicLoop":audio_ok,"mixedPeak":playback.mixedPeak,"townMusicTakesOver":changed_to_town,
        "hiddenOutsideCreation":not client.creation_environment.visible}, "  "))
    file.close()
    quit(0 if passed else 1)
