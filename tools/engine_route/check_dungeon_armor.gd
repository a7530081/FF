extends SceneTree

func _initialize() -> void:
    call_deferred("run")

func run() -> void:
    var project=ProjectSettings.globalize_path("res://../..").simplify_path()
    var folder=project.path_join("evidence/client/dungeon-armor")
    DirAccess.make_dir_recursive_absolute(folder)
    var wardrobe=preload("res://NativeWardrobe.gd").new()
    wardrobe.configure(project)
    var camera=Camera3D.new()
    root.add_child(camera)
    camera.position=Vector3(0,1.15,4.9)
    camera.look_at(Vector3(0,1,0))
    camera.fov=32
    camera.environment=Environment.new()
    camera.environment.background_mode=Environment.BG_COLOR
    camera.environment.background_color=Color("243442")
    camera.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    camera.environment.ambient_light_color=Color.WHITE
    camera.environment.ambient_light_energy=.87
    var sun=DirectionalLight3D.new()
    root.add_child(sun)
    sun.rotation_degrees=Vector3(-35,-20,0)
    var results=[]
    var passed=true
    var menus=[]
    var item_ids=[3093,3094,3095,4206,3786,3787]
    var appearances=JSON.parse_string(FileAccess.get_file_as_string(project.path_join("config/characters/appearance.json")))
    for identity in appearances.identities:
        if not identity.available: continue
        var menu=int(identity.sourceMenuId)
        menus.append(menu)
        var catalog=wardrobe.items_for(menu)
        var directory=wardrobe.directory if menu==0 else wardrobe.directory.path_join("races/%d"%menu)
        for id in item_ids:
            var key="item.%d"%id
            if catalog.get(key,{}).get("source","")=="" or not FileAccess.file_exists(directory.path_join("scenes/"+key+".scn")):
                push_error("Missing wearable %s for character menu %d"%[key,menu])
                passed=false
    FileAccess.open(folder.path_join("body-coverage.json"),FileAccess.WRITE).store_string(JSON.stringify(
        {"passed":passed,"items":item_ids,"characterMenuIds":menus,"checkedPackedModels":menus.size()*item_ids.size()},"  "))
    for outfit in [["MRD",3093,3786],["ARC",3094,3786],["CNJ",3095,3787]]:
        var actor=load(project.path_join("state/conversion-cache/creation/races/1/%s.scn"%outfit[0])).instantiate()
        root.add_child(actor)
        actor.position.x=(results.size()-1)*1.45
        var animation=actor.get_node(actor.get_meta("animation_player_path"))
        animation.play("idle",0,0)
        animation.seek(.25,true)
        var gear={"body":"item.%d"%outfit[1],"boots":"item.%d"%outfit[2],"ears":"item.4206"}
        wardrobe.dress(actor,gear,{})
        var matches=actor.get_meta("native_worn_items")==gear
        for part in actor.get_meta("wardrobe_nodes"):
            for mesh in part.find_children("*","MeshInstance3D",true,false):
                matches=matches and mesh.get_node_or_null(mesh.skeleton)==actor.get_node(actor.get_meta("skeleton_path"))
        passed=passed and matches
        results.append({"job":outfit[0],"equipped":gear,"wearablesBoundToActor":matches})
    await RenderingServer.frame_post_draw
    await RenderingServer.frame_post_draw
    var image_error=root.get_texture().get_image().save_png(folder.path_join("three-chestpieces.png"))
    passed=passed and image_error==OK
    FileAccess.open(folder.path_join("check.json"),FileAccess.WRITE).store_string(JSON.stringify(
        {"passed":passed,"characterMenu":1,"outfits":results,"gpu":RenderingServer.get_video_adapter_name()},"  "))
    quit(0 if passed else 1)
