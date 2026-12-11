extends SceneTree

const InputTest=preload("res://ClientTestInput.gd")
var client
var out: String
var checks := {}

func _initialize() -> void:
    verify.call_deferred()

func capture(key: String) -> void:
    await process_frame
    await RenderingServer.frame_post_draw
    checks[key]=root.get_texture().get_image().save_png(out.path_join(key+".png"))==OK

func hover(button: Button) -> void:
    var event=InputEventMouseMotion.new()
    event.position=button.get_global_rect().get_center()
    event.global_position=event.position
    root.push_input(event,true)
    await process_frame

func verify() -> void:
    var fixture=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    await process_frame
    out=client.project_root.path_join("evidence/client/collection-windows")
    client.automated_check=true
    client.api.base_url=fixture.url
    client.api.token=fixture.token
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for ability in client.catalog.abilities: client.abilities[ability.id]=ability
    await client._choose_character(fixture.character)
    await client._command("field-enter",{"zoneId":140})
    client.field_world.shortcut(KEY_M)
    var book=client.panel.get_node("MountNotebook")
    checks["four-source-entries"]=book.buttons.keys()==[15,222,247,318]
    await process_frame
    checks["empty-favorites"]=await InputTest.click(client,book.favorites_tab) and book.empty.visible and not book.favorite_action.visible
    await InputTest.click(client,book.all_tab)
    var wagon=book.buttons[222]
    await hover(wagon)
    checks["original-description"]=book.description.text=="乘坐陸行鳥篷車。由陸行鳥牽引的浮空篷車。"
    var art=client.project_root.path_join(book.ART)
    for pair in [["NativeFocus","focus"],["IconFrame","frame"],["PassengerCapacity/PassengerIcon","passengers"]]:
        var texture=wagon.get_node(pair[0]).texture
        checks[pair[1]]=texture.get_image().get_data()==Image.load_from_file(art.path_join(pair[1]+".png")).get_data()
    checks["only-multiple-show-capacity"]=not book.buttons[15].has_node("PassengerCapacity") and wagon.get_node("PassengerCapacity/Count").text=="4"
    await InputTest.click(client,book.favorite_action)
    checks["added"]=222 in book.favorites and wagon.get_node("FavoriteStar").visible
    await capture("mount-list-native")
    await InputTest.click(client,book.favorites_tab)
    checks["filters"]=book.buttons.values().filter(func(b):return b.visible)==[wagon]
    await capture("mount-favorites")
    await client._command("field-leave")
    await client._command("field-enter",{"zoneId":140})
    if not client.field_world.travel_open: client.field_world.shortcut(KEY_M)
    book=client.panel.get_node("MountNotebook")
    checks["favorite-reloaded"]=book.favorites==[222]
    await InputTest.click(client,book.favorites_tab)
    await InputTest.click(client,book.favorite_action)
    checks["removal-updates-filter"]=book.empty.visible and book.favorites.is_empty()
    await InputTest.click(client,book.all_tab)
    var cruiser=book.buttons[247]
    cruiser.grab_focus()
    await process_frame
    checks["keyboard-focus-selects"]=book.selected==247 and cruiser.get_node("NativeFocus").visible
    await InputTest.click(client,book.favorite_action)
    await InputTest.click(client,book.favorites_tab)
    checks["summon-click"]=await InputTest.click(client,cruiser)
    for i in 80:
        var actor=client.actors.get(client.character_id)
        if client.field_world.riders.has(client.character_id) and actor!=null and not actor.has_meta("boarding_until"): break
        await create_timer(.1).timeout
    checks["summon-authority"]=client.state.field.people.any(func(p):return p.id==fixture.character and int(p.mountId)==247)
    var model=client.field_world.vehicles.get(fixture.character)
    checks["summon-native-model"]=model!=null and model.is_visible_in_tree() and int(model.get_meta("mount_id"))==247
    if client.field_world.travel_open: client.field_world.shortcut(KEY_ESCAPE)
    await capture("mount-favorite-summoned")
    var file=FileAccess.open(out.path_join("mount-notebook.json"),FileAccess.WRITE)
    file.store_string(JSON.stringify({"checks":checks,"fieldZone":140,"favoriteSummonId":247}, "  "))
    file.close()
    print(checks)
    quit(1 if false in checks.values() else 0)
