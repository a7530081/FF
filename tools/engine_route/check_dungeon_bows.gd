extends SceneTree

const Arrow=preload("res://ArcherArrow.gd")
var client
var folder: String

func _initialize() -> void: call_deferred("verify")

func record(key: String,equipped: String,display: String,variant: String) -> Dictionary:
    var career: Dictionary=client.state.character.career
    var actor: Node3D=client.actors[client.character_id]
    var arrow=Arrow.nocked_on(actor)
    var bows=[]
    var quivers=[]
    var materials=[]
    for socket in actor.get_meta("wardrobe_nodes",[]):
        if not socket is BoneAttachment3D or not socket.is_visible_in_tree(): continue
        var piece=socket.get_child(0)
        if socket.bone_name=="j_buki_sebo_r":
            quivers.append(piece.get_meta("native_path",""))
        if socket.bone_name!="n_buki_l": continue
        bows.append(piece.get_meta("native_path",""))
        for mesh in piece.find_children("*","MeshInstance3D",true,false):
            for index in mesh.mesh.get_surface_count():
                var mat=mesh.mesh.surface_get_material(index)
                if mat is BaseMaterial3D and mat.albedo_texture!=null: materials.append(mat.resource_name)
    var projectile=Arrow.new()
    projectile.source=actor
    client.add_child(projectile)
    var arrow_matches=arrow!=null and actor.get_meta("equipped_arrow",null)==arrow and projectile.get_child(0).mesh==arrow.mesh
    projectile.free()
    var preview=Camera3D.new()
    client.add_child(preview)
    preview.global_position=actor.global_position+Vector3(1.45,1.16,1.75)
    preview.look_at(actor.global_position+Vector3.UP*.98)
    preview.make_current()
    if DisplayServer.get_name()!="headless":
        await RenderingServer.frame_post_draw
        await RenderingServer.frame_post_draw
        root.get_texture().get_image().save_png(folder.path_join(key+".png"))
    preview.free()
    client.camera.make_current()
    var arrow_mat=arrow.mesh.surface_get_material(0).resource_name if arrow!=null else ""
    var valid=career.equipment.weapon==equipped and actor.get_meta("native_worn_items",{}).get("weapon","")==display and bows.size()==1 and quivers.size()==1 and quivers[0].contains("w0698b0001") and not materials.is_empty() and materials.all(func(m):return str(m).contains(variant)) and arrow_matches
    return {"passed":valid,"equipped":career.equipment.weapon,"appearance":career.wornAppearances.get("weapon"),
        "display":actor.get_meta("native_worn_items",{}).get("weapon"),"leftHand":bows,"back":quivers,"materials":materials,
        "nockedArrowMaterial":arrow_mat,"projectileUsesEquippedArrow":arrow_matches}

func verify() -> void:
    var setup=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    await process_frame
    client.automated_check=true
    client.api.base_url=setup.url
    client.api.token=setup.token
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for ability in client.catalog.abilities:client.abilities[ability.id]=ability
    await client._choose_character(setup.character)
    folder=client.project_root.path_join("evidence/client/dungeon-bows")
    DirAccess.make_dir_recursive_absolute(folder)
    var results={}
    await client._command("equip",{"slot":"weapon","itemId":"item.31424"})
    results.equip31424=await record("plundered","item.31424","item.31424","v0005")
    await client._command("equip",{"slot":"weapon","itemId":"item.1907"})
    results.equip1907=await record("night-owl","item.1907","item.1907","v0006")
    await client._command("wardrobe",{"slot":"weapon","itemId":"item.31424"})
    results.project31424=await record("glamour","item.1907","item.31424","v0005")
    await client._command("wardrobe",{"slot":"weapon","itemId":null})
    results.clear=await record("restored","item.1907","item.1907","v0006")
    var ok=results.values().all(func(s):return s.passed) and results.project31424.appearance=="item.31424" and results.clear.appearance==null
    FileAccess.open(folder.path_join("check.json"),FileAccess.WRITE).store_string(JSON.stringify(
        {"passed":ok,"cases":results,"device":RenderingServer.get_video_adapter_name(),"fixture":"Level-24 ARC owning both appearances. Town commands through the normal localhost authority, then a close-up of the equipped actor."},"  "))
    print("BOW APPEARANCES ",ok," ",results)
    client.queue_free()
    await process_frame
    quit(0 if ok else 1)
