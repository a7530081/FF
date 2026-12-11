extends RefCounted

const Test=preload("ClientTestInput.gd")
const Identities=preload("CreationIdentities.gd")
var failures:Array[String]=[]
var samples:Dictionary={}
var folder:String

func expect(ok: bool,message: String) -> void:
    if not ok: failures.append(message)

func select(client: Node,button: OptionButton,value: Variant) -> bool:
    for i in button.item_count:
        if str(button.get_item_metadata(i))==str(value):
            return await Test.select_option(client,button,i)
    return false

func record(actor: Node3D) -> Dictionary:
    var manifest: Dictionary=actor.get_meta("native_asset_manifest",{})
    var shape=manifest.get("shape_nodes",{})
    var meshes={}
    var hair_shaders=[]
    for kind in shape:
        var source=actor.get_node(shape[kind]).find_children("*","MeshInstance3D",true,false)[0]
        meshes[kind]=source.get_meta("native_appearance_path","")
        if kind=="hair":
            for i in source.mesh.get_surface_count():
                var material=source.get_active_material(i)
                if not material is ShaderMaterial or material.shader!=preload("NativeHair.gdshader"): continue
                var highlight=material.get_shader_parameter("highlight_swatch") as Color
                var primary=material.get_shader_parameter("swatch") as Color
                hair_shaders.append({"sourceMaps":material.get_shader_parameter("source_normal")!=null and material.get_shader_parameter("source_mask")!=null,
                    "primary":"#"+primary.to_html(false).to_upper(),"highlight":"#"+highlight.to_html(false).to_upper()})
    return {"path":actor.scene_file_path,"sourceMenu":manifest.get("character_menu_id",-1),"modelRaceCode":manifest.get("race_model",""),
        "appearance":actor.get_meta("creation_identity",{}),"colors":actor.get_meta("native_color_channels",{}),"hairShaders":hair_shaders,"meshes":meshes,"scale":actor.scale.y}

func validate(sample: Dictionary,row: Dictionary,expected: Dictionary) -> void:
    expect(int(sample.sourceMenu)==int(row.sourceMenuId) and sample.modelRaceCode==row.modelRaceCode,"Actor menu/rig "+str(row.sourceMenuId)+" "+str(sample.path))
    var expected_scale=lerpf(float(row.heightMin),float(row.heightMax),float(expected.get("height",.5)))
    expect(absf(float(sample.scale)-expected_scale)<.0001,"Native height range "+str(row.sourceMenuId))
    for key in ["raceId","tribeId","gender","faceId","hairId","skinTone","hairColor","eyeColor","modelRaceCode","hairHighlightColor"]:
        expect(sample.appearance.get(key)==expected.get(key),"Actor appearance "+key+" "+str(row.sourceMenuId))
    for key in ["skinTone","hairColor","eyeColor"]: expect(sample.colors.get(key)==expected.get(key),"Material "+key+" "+str(row.sourceMenuId))
    expect(sample.hairShaders.any(func(s):return s.sourceMaps and s.primary==expected.hairColor and s.highlight==expected.hairHighlightColor),"Original highlight mask and material "+str(row.sourceMenuId))
    for kind in ["face","hair"]: expect(str(sample.meshes.get(kind,"")).begins_with("chara/human/"),"Missing native "+kind+" source for "+str(row.sourceMenuId))

func picture(client: Node,file: String) -> void:
    if DisplayServer.get_name()=="headless": return
    await RenderingServer.frame_post_draw
    client.get_viewport().get_texture().get_image().save_png(folder.path_join(file+".png"))

func create(client: Node,row: Dictionary) -> String:
    await client._show_characters()
    var entry=client.panel.find_children("*","Button",true,false).filter(func(b):return b.text=="建立角色")
    if entry.is_empty() or not await Test.click(client,entry[0]): return ""
    expect(await select(client,client.panel.get_node("StarterJob"),"ARC"),"Select Archer")
    var height=client.panel.get_node("CharacterHeight")
    height.grab_focus()
    Test.key(client.get_viewport(),KEY_END)
    for i in 27: Test.key(client.get_viewport(),KEY_LEFT)
    await client.get_tree().process_frame
    expect(await Test.click(client,client.panel.get_node("CustomizeAppearance")),"Open looks")
    var looks=client.appearance_panel
    for key in ["raceId","tribeId","gender"]:
        var button={"raceId":looks.race,"tribeId":looks.tribe,"gender":looks.gender}[key]
        expect(await select(client,button,int(row[key])),"Select "+key+" "+str(row.sourceMenuId))
    var face=int(row.faceIds.back())
    var hair=int(Identities.compatible_hair(row,face).max())
    for key in ["faceId","hairId","skinTone","hairColor","eyeColor","hairHighlightColor"]:
        var choice={"faceId":face,"hairId":hair,"skinTone":18,"hairColor":75,"eyeColor":44,"hairHighlightColor":94}[key]
        expect(await select(client,looks.group,key),"Change "+key)
        var choice_button=looks.grid.get_node_or_null("%s_%d"%[key,choice])
        if not is_instance_valid(choice_button):
            failures.append("Missing choice "+key+" "+str(choice))
            return ""
        looks.scroll.ensure_control_visible(choice_button)
        await client.get_tree().process_frame
        expect(await Test.click(client,choice_button),"Select choice "+key)
    var expected=looks.values.duplicate()
    expected.height=.73
    var preview=record(client.actors.preview)
    validate(preview,row,expected)
    await picture(client,"face-"+str(int(row.sourceMenuId)))
    expect(await Test.click(client,looks.find_child("ConfirmAppearance",true,false)),"Close looks")
    var name="Race"+str(int(row.sourceMenuId))
    await Test.type_name(client,client.panel.get_node("CharacterName"),name)
    expect(await Test.click(client,client.panel.get_node("CreateCharacter")),"Create")
    if not await wait_town(client):
        failures.append("Cannot enter town "+client.status.text)
        return ""
    var id=client.character_id
    var stored=client.state.character.career.appearance.duplicate()
    for key in expected: expect(stored.get(key)==expected[key],"Saved "+key)
    var town=record(client.actors[id])
    validate(town,row,expected)
    await picture(client,"city-"+str(int(row.sourceMenuId)))
    await client._show_characters()
    var chosen=client.panel.find_children("*","Button",true,false).filter(func(b):return b.text.begins_with(name+"　"))
    expect(not chosen.is_empty() and await Test.click(client,chosen[0]),"Reselect "+name)
    if not await wait_town(client):return ""
    var reload=record(client.actors[id])
    validate(reload,row,expected)
    samples[str(int(row.sourceMenuId))]={"preview":preview,"firstTown":town,"reselected":reload,"stored":stored}
    return id

func wait_town(client: Node) -> bool:
    var until=Time.get_ticks_msec()+12000
    while client.page!="town" and Time.get_ticks_msec()<until: await client.get_tree().process_frame
    return client.page=="town"

func verify_peer(client: Node,row: Dictionary,appearance: Dictionary) -> Dictionary:
    var remote=preload("Authority.gd").new()
    client.add_child(remote)
    remote.base_url=client.api.base_url
    var owner=await remote.request("/api/session",{})
    remote.token=owner.token
    var look=appearance.duplicate()
    for key in ["faceId","hairId","raceId","tribeId","gender"]: look[key]=int(look[key])
    var create_peer=await remote.request("/api/characters",{"jobId":"CNJ","name":"同行者","requestId":remote.operation_id(),"appearance":look})
    if not create_peer.has("career"):
        failures.append("Create independent observer "+remote.last_error)
        return {}
    var id=str(create_peer.career.characterId)
    var cmd=func(k,args):return await remote.request("/api/command",{"requestId":remote.operation_id(),"characterId":id,"kind":k,"args":args})
    await client._command("field-enter",{"zoneId":148})
    var field_entry=await cmd.call("field-enter",{"zoneId":148})
    expect(field_entry.get("accepted",false),"Remote field entry "+str(field_entry.get("reason","")))
    expect(client.page=="field","Local field entry "+client.status.text)
    await wait_observer(client,id)
    var field={}
    if client.actors.has(id):
        await cmd.call("field-move",{"x":1,"y":0,"z":0})
        await client.get_tree().create_timer(.55).timeout
        await cmd.call("field-move",{"x":0,"y":0,"z":0})
        await client._poll()
        field=record(client.actors[id])
        validate(field,row,appearance)
        expect(field.path.ends_with("/CNJ.scn"),"Remote field CNJ scene")
        await picture(client,"field-peers-"+str(int(row.sourceMenuId)))
    else: failures.append("Missing field observer")
    await cmd.call("field-leave",{})
    await client._command("field-leave")
    var check_gear=int(row.sourceMenuId)==27 and "--race-gear" in OS.get_cmdline_user_args()
    if check_gear:
        await client._command("quest-accept",{"questId":"trail-survey"})
        expect("quest.accepted.trail-survey" in client.state.character.career.unlockFlags,"Accept equipment quest")
    await client._command("enter",{"buildId":"arc.foundation"})
    var joined=await cmd.call("party-join",{"partyId":client.state.partyId,"buildId":"cnj.foundation"})
    expect(joined.get("accepted",false),"Remote party entry "+str(joined.get("reason","")))
    await wait_observer(client,id)
    var party={}
    if client.actors.has(id):
        party=record(client.actors[id])
        validate(party,row,appearance)
        expect(party.path.ends_with("/CNJ.scn"),"Remote dungeon CNJ scene")
        await picture(client,"party-peers-"+str(int(row.sourceMenuId)))
    else: failures.append("Missing party observer")
    var result={"field":field,"party":party}
    if check_gear:
        result.loot=await preload("RaceLootCheck.gd").new().verify(client,remote,id)
        expect(result.loot.passed,"Native post-combat equipment "+str(result.loot))
        if result.loot.passed:
            var peer_state=await remote.request("/api/state?characterId="+id)
            if peer_state.character.get("run") is Dictionary: await cmd.call("settle",{})
            var equipped=await cmd.call("equip",{"slot":"accessory","itemId":"field.nightwatch-band"})
            expect(equipped.get("accepted",false),"Peer equips its own native loot "+str(equipped.get("reason","")))
            await cmd.call("field-enter",{"zoneId":148})
            await client._command("field-enter",{"zoneId":148})
            await wait_observer(client,id)
            var people=client.state.get("field",{}).get("people",[]).filter(func(p):return p.id==id)
            var seen=client.actors[id].get_meta("native_worn_items",{}) if client.actors.has(id) else {}
            result.loot["remoteWorn"]=seen.duplicate()
            result.loot["remoteEquipment"]=people[0].get("equipment",{}) if not people.is_empty() else {}
            expect(result.loot.remoteEquipment.get("accessory")=="field.nightwatch-band" and seen.get("wrists")=="item.4091","Independent peer's earned field equipment")
            await picture(client,"equipped-field-peers")
    remote.queue_free()
    return result

func wait_observer(client: Node,id: String) -> void:
    var until=Time.get_ticks_msec()+6000
    while not client.actors.has(id) and Time.get_ticks_msec()<until:
        await client._poll()
        await client.get_tree().create_timer(.12).timeout

func execute(client: Node) -> void:
    folder=client.project_root.path_join("evidence/client/creation/identities")
    DirAccess.make_dir_recursive_absolute(folder)
    var peers={}
    for menu in [1,9,27,30]:
        var filtered=Identities.rows.filter(func(r):return int(r.sourceMenuId)==menu and r.available)
        if filtered.is_empty():
            failures.append("Missing registered identity "+str(menu))
            continue
        var row: Dictionary=filtered[0]
        expect(not (await create(client,row)).is_empty(),"Created "+str(row.modelRaceCode))
        if menu in [9,30]:
            var peer_id=1 if menu==9 else 27
            var peer=Identities.rows.filter(func(r):return int(r.sourceMenuId)==peer_id)[0]
            if samples.has(str(peer_id)): peers[str(peer_id)]=await verify_peer(client,peer,samples[str(peer_id)].stored)
    var result={"passed":failures.is_empty(),"failures":failures,"samples":samples,"observers":peers}
    FileAccess.open(folder.path_join("entry.json"),FileAccess.WRITE).store_string(JSON.stringify(result,"  "))
    print("RACE CREATION ",JSON.stringify({"passed":result.passed,"samples":samples.keys(),"failures":failures}))
    client.get_tree().quit(0 if result.passed else 1)
