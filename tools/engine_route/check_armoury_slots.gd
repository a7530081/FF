extends SceneTree

const InputCheck=preload("res://ClientTestInput.gd")
const Walk=preload("res://ClientRunCheck.gd")
const Gear=preload("res://GearRoom.gd")
var checks: Dictionary={}
var evidence: String
var root_path: String

func _initialize() -> void: call_deferred("verify")

func save_frame(name: String) -> void:
    await process_frame
    await RenderingServer.frame_post_draw
    checks[name]=root.get_texture().get_image().save_png(evidence.path_join(name+".png"))==OK

func verify() -> void:
    var f=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    var client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    await process_frame
    root_path=client.project_root
    evidence=root_path.path_join("evidence/client/collection-windows")
    var source=JSON.parse_string(FileAccess.get_file_as_string(evidence.path_join("armoury-sources.json")))
    var atlas=Image.load_from_file(root_path.path_join("state/conversion-cache/ui/windows/armouryboard/ArmouryBoard.png"))
    var frames=Image.load_from_file(root_path.path_join("state/conversion-cache/ui/windows/armouryboard/IconA_Frame.png"))
    client.automated_check=true
    client.api.base_url=f.url
    client.api.token=f.token
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for ability in client.catalog.abilities: client.abilities[ability.id]=ability
    await client._choose_character(f.character)
    checks.town_chest=await Walk.new()._visit(client,"gear")
    var rooms=client.panel.find_children("*","VBoxContainer",true,false).filter(func(n): return n.get_script()==Gear)
    if rooms.is_empty(): quit(2); return
    var room=rooms[0]
    var filter: OptionButton=room.slot_filter
    var indices: Dictionary={}
    for i in range(1,filter.item_count): indices[filter.get_item_metadata(i)]=i
    checks.every_owned_slot=indices.size()==f.items.size() and indices.has_all(f.items.keys())
    checks.generic_unmarked=filter.get_item_icon(0)==null and filter.get_item_icon(indices.accessory)==null
    for slot in source.slots:
        var r=source.slots[slot].rect
        var tex=filter.get_item_icon(indices[slot])
        checks["native_"+slot]=tex!=null and tex.get_image().get_data()==atlas.get_region(Rect2i(r[0],r[1],r[2],r[3])).get_data()
    checks.open_slots=await InputCheck.click(client,filter) and filter.get_popup().visible
    await save_frame("armoury-slot-menu")
    filter.get_popup().hide()
    for slot in f.items:
        var selected=await InputCheck.select_option(client,filter,indices[slot])
        var ids: Array=[]
        var same_slot=true
        for i in room.selection.item_count:
            var key=room.selection.get_item_metadata(i)
            ids.append(key)
            same_slot=same_slot and room.items[key].slot==slot
        checks["filter_"+slot]=selected and same_slot and f.items[slot] in ids
        if slot=="weapon":
            var gun=ids.find(f.items.weapon)
            checks.gun_selected=await InputCheck.select_option(client,room.selection,gun)
            var gun_tex=room.selection.get_item_icon(gun)
            var gun_file=root_path.path_join("state/conversion-cache/quest-gear/icons/034607.png")
            checks.gun_uses_item_icon=gun_tex!=null and gun_tex.get_image().get_data()==Image.load_from_file(gun_file).get_data()
            var frame=room.details.find_child("ArmouryItemFrame",true,false)
            checks.original_item_frame=frame!=null and frame.texture!=null and frame.texture.get_image().get_data()==frames.get_region(Rect2i(0,0,48,48)).get_data()
            if frame!=null:
                var icon=frame.get_parent().get_child(0)
                checks.item_geometry=frame.size==Vector2(48,48) and icon.position==Vector2(4,3) and icon.size==Vector2(40,40)
            await save_frame("armoury-machinist-weapon")
    checks.choose_head=await InputCheck.select_option(client,filter,indices.head)
    checks.wardrobe=await InputCheck.select_option(client,room.category,1) and filter.visible and filter.get_selected_metadata()=="head" and room.selection.get_selected_metadata()==f.items.head
    checks.inventory=await InputCheck.select_option(client,room.category,2) and not filter.visible
    checks.return_to_chest=await InputCheck.select_option(client,room.category,0) and filter.visible and room.selection.get_selected_metadata()==f.items.head
    var file=FileAccess.open(evidence.path_join("armoury-slots-check.json"),FileAccess.WRITE)
    file.store_string(JSON.stringify({"checks":checks,"fixture":"隔離咒術士存檔預置十一種台服裝備部位各一件，以及一件通用飾品。在烏爾達哈兵裝庫選取機工士白鋼步槍（Item 10462、圖示 34607）。"},"  ")+"\n")
    file.close()
    print(checks)
    quit(0 if not false in checks.values() else 1)
