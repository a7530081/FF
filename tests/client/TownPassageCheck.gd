extends SceneTree

var main
var output:String
var problems:Array=[]
var report:Array=[]

func _initialize() -> void:
    call_deferred("_run")

func expect(condition:bool,label:String) -> void:
    if not condition:
        problems.append(label)
        printerr(label)

func key(code:int) -> void:
    var event:=InputEventKey.new()
    event.physical_keycode=code
    event.pressed=true
    main._unhandled_input(event)

func walk_to(at:Vector3) -> void:
    for tick in range(1000):
        var delta:Vector3=at-main.town_position
        var dir:=Vector2(delta.x,delta.z)
        if dir.length()<0.015:return
        var previous:Vector3=main.town_position
        main._move_in_town(dir.normalized(),minf(1.0/30,dir.length()/4.0))
        if previous==main.town_position:break
    expect(false,"Cannot walk to %s, stopped at %s" % [at,main.town_position])

func wait_page(page:String) -> bool:
    var end:=Time.get_ticks_msec()+20000
    while main.page!=page and Time.get_ticks_msec()<end:await process_frame
    expect(main.page==page,"Expected %s, got %s / %s, position %s, exit=%s, requested=%s, status=%s" % [page,main.page,main.api.last_error,main.town_position,main.town.at_field_exit(main.town_position),main.town_gate_requested,main.status.text])
    return main.page==page

func photo(name:String) -> void:
    if DisplayServer.get_name()=="headless":return
    for _i in range(3):await RenderingServer.frame_post_draw
    expect(root.get_texture().get_image().save_png(output+"/"+name+".png")==OK,"Screenshot "+name)

func _run() -> void:
    var args:=OS.get_cmdline_user_args()
    main=load("res://Main.tscn").instantiate()
    root.add_child(main)
    main.automated_check=true
    main.api.base_url=args[0]
    output=main.project_root+"/evidence/client/field/city-gates"
    DirAccess.make_dir_recursive_absolute(output)
    var login=await main.api.request("/api/session",{})
    main.api.token=login.token
    main.catalog=await main.api.request("/api/catalog")
    main.adventure=await main.api.request("/api/adventure")
    for skill in main.catalog.abilities: main.abilities[skill.id]=skill
    for job in ["CNJ","THM","MRD"]:
        await main._create_character("城門驗證"+job,job)
        if not await wait_page("town"):break
        var town=main.town
        var city:String=town.origin_town_id
        if town.has_method("update"):
            # Ul'dah is the full original territory (TerritoryTown): there is no cropped gate corridor any
            # more; its exits, field entry and return are checked by tests/client/TerritoryTownCheck.gd.
            report.append({"city":city,"retired":"full territory; see evidence/territories/w1t1/town-client*/check.json"})
            continue
        if town.travel.is_empty():
            expect(false,"Missing travel "+city)
            break
        var zone:int=town.travel.territoryId
        var crystal:Vector3=town.station_position("aetheryte")
        expect(crystal.is_finite(),"Unwalkable crystal "+city)
        walk_to(crystal)
        key(KEY_E)
        expect(main.town_station=="aetheryte","Physical crystal interaction "+city)
        for _i in range(55):main._process_town(1.0/30)
        await photo(city+"-crystal")
        key(KEY_ESCAPE)
        expect(main.town_station.is_empty(),"Crystal closes "+city)
        key(KEY_E)
        var explore=main.panel.find_child("TownCrystalExplore",true,false)
        if explore==null:
            expect(false,"Exploration destination "+city)
            break
        explore.pressed.emit()
        print(city," crystal free exploration")
        if not await wait_page("field"):break
        expect(int(main.state.field.zoneId)==zone,"Exploration field "+city)
        await main._command("field-auto",{"enabled":false})
        expect(not main.state.character.career.autoBattle,"Manual preference "+city)
        await main._command("field-leave")
        if not await wait_page("town"):break
        var entry:Vector3=town.gate_approach_position()
        if city=="gridania":
            walk_to(Vector3(4.2,0,main.town_position.z))
            walk_to(Vector3(4.2,0,-6.9))
        walk_to(Vector3(entry.x,0,-7.7))
        walk_to(entry+Vector3.FORWARD*3.2)
        expect(town.inside_gate and town.gate_scene.loaded_instances>0,"Native gate "+city)
        for _i in range(55):main._process_town(1.0/30)
        await photo(city+"-gate")
        walk_to(town.gate_position())
        main._process_town(1.0/30)
        print(city," physical exit ",main.town_position)
        if not await wait_page("field"):break
        expect(int(main.state.field.zoneId)==zone,"Gate field "+city)
        await main._command("field-leave")
        if not await wait_page("town"):break
        for _i in range(10):main._process_town(1.0/30)
        expect(not town.inside_gate and not main.town_gate_requested,"Unsafe return spawn "+city)
        walk_to(town.station_position("aetheryte"))
        key(KEY_E)
        var horde=main.panel.find_child("TownCrystalHorde",true,false)
        if horde==null:
            expect(false,"Missing horde destination "+city)
            break
        horde.pressed.emit()
        if not await wait_page("dungeon"):break
        expect(main.state.character.run.dungeonId=="field-horde."+str(zone),"Teleport selected wrong route "+city)
        var player:Dictionary=main.state.combat.actors.filter(func(a):return a.id==main.character_id)[0]
        expect(not player.autoCast,"Manual combat on direct crystal entry "+city)
        report.append({"city":city,"zone":zone,"walkedGateMeters":town.travel.gateLength,
            "nativeExit":town.travel.gateSource,"nativeInstances":town.gate_scene.loaded_instances,
            "nativeCrystal":town.travel.crystalSource,"exploration":true,"horde":main.state.character.run.dungeonId,
            "returnedWithoutReentering":true,"manualPreferencePreserved":not player.autoCast})
        await main._show_characters()
    var file:=FileAccess.open(output+"/passages.json",FileAccess.WRITE)
    file.store_string(JSON.stringify({"cities":report,"failures":problems},"  "))
    print("Town passages verified: ",report.size()," cities / ",problems)
    main.queue_free()
    await process_frame
    await process_frame
    quit(0 if problems.is_empty() and report.size()==3 else 1)
