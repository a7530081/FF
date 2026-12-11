extends SceneTree

const Controls=preload("res://ClientTestInput.gd")
const Walk=preload("res://ClientRunCheck.gd")
var client
var folder: String
var checks: Dictionary={}
var transitions: Array=[]
var emitted: Array=[]

func _initialize(): call_deferred("verify")

func run_state() -> Dictionary: return client.state.character.run

func ids(run_data: Dictionary) -> Array:
    return run_data.offers.options.map(func(o): return o.abilityId)

func snapshot() -> Dictionary:
    var run_data=run_state()
    return {"offer":run_data.offers.id,"options":ids(run_data),"alternatives":run_data.offers.hasRerollAlternatives,
        "rerolls":run_data.rerollsRemaining,"exclusions":run_data.exclusionsRemaining,
        "excludedAbilities":run_data.excludedAbilities.duplicate(),"knownBlizzardRank":run_data.abilities.get("thm.blizzard",0)}

func after_replacement(previous: String) -> bool:
    for attempt in 50:
        if client.upgrades.signature!=previous and client.upgrades.signature!="": return true
        await create_timer(.04).timeout
    return false

func card(id: String) -> Control:
    var label=client.abilities[id].name
    var found=client.upgrades.find_children("*","Label",true,false).filter(func(n): return n.text==label)
    return found[0].get_parent().get_parent().get_parent().get_parent()

func exclude_button(id: String) -> Button:
    return card(id).find_children("*","Button",true,false).filter(func(b): return b.text.begins_with("排除"))[0]

func capture(name: String) -> void:
    await process_frame
    await RenderingServer.frame_post_draw
    checks[name]=root.get_texture().get_image().save_png(folder.path_join(name+".png"))==OK

func press_disabled(button: Button) -> bool:
    if not button.disabled or not button.is_visible_in_tree(): return false
    var point=button.get_global_rect().get_center()
    var motion=InputEventMouseMotion.new()
    motion.position=point
    motion.global_position=point
    client.get_viewport().push_input(motion,true)
    var hovered=client.get_viewport().gui_get_hovered_control()
    if hovered!=button and (hovered==null or not button.is_ancestor_of(hovered)): return false
    for down in [true,false]:
        var event=InputEventMouseButton.new()
        event.position=point
        event.global_position=point
        event.button_index=MOUSE_BUTTON_LEFT
        event.pressed=down
        client.get_viewport().push_input(event,true)
        await process_frame
    return true

func verify():
    var f=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    var level=int(f.level)
    client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    await process_frame
    folder=client.project_root.path_join("evidence/client/draft-reroll")
    DirAccess.make_dir_recursive_absolute(folder)
    client.automated_check=true
    client.api.base_url=f.url
    client.api.token=f.token
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for a in client.catalog.abilities: client.abilities[a.id]=a
    await client._choose_character(f.id)
    checks.crystal=await Walk.new()._visit(client,"aetheryte")
    checks.challenge=await Controls.click(client,client.panel.find_child("TownCrystalHorde",true,false))
    var end=Time.get_ticks_msec()+45000
    while Time.get_ticks_msec()<end and not client.upgrades.visible: await create_timer(.08).timeout
    if not client.upgrades.visible: push_error("The normal first level-up offer did not appear"); quit(2); return
    var run_data=run_state()
    var defeated=client.state.combat.events.filter(func(e): return e.kind=="enemy-defeated")
    checks.earned=run_data.level>=2 and run_data.permanentLevelAtEntry==level and run_data.dungeonId=="field-horde.140" and not defeated.is_empty()
    client.upgrades.command_requested.connect(func(kind,args): emitted.append({"kind":kind,"args":args.duplicate()}))
    var before=snapshot()
    transitions.append(before)
    checks.enabled=before.alternatives and not client.upgrades.reroll_button.disabled
    await capture("before-%d"%level)
    checks.reroll=await Controls.click(client,client.upgrades.reroll_button) and await after_replacement(before.offer)
    var fresh=snapshot()
    transitions.append(fresh)
    var new_ids=fresh.options.filter(func(id): return id not in before.options)
    checks.fresh= new_ids.size()==(1 if level==1 else 3)
    checks.budget=fresh.rerolls==before.rerolls-1 and fresh.exclusions==before.exclusions
    await capture("after-%d"%level)
    if level==1:
        var omit=fresh.options.filter(func(id): return not run_data.abilities.has(id))[0]
        client.upgrades.offer_scroll.ensure_control_visible(card(omit))
        await process_frame
        checks.exclude_new=await Controls.click(client,exclude_button(omit)) and await after_replacement(fresh.offer)
        var final=snapshot()
        transitions.append(final)
        checks.excluded=omit in final.excludedAbilities and omit not in final.options and final.exclusions==before.exclusions-1
        checks.exhausted_pool=not final.alternatives and final.options.size()==3 and final.rerolls==fresh.rerolls and final.rerolls>0
        var owned=exclude_button("thm.blizzard")
        client.upgrades.offer_scroll.ensure_control_visible(card("thm.blizzard"))
        await process_frame
        var before_clicks=emitted.size()
        checks.block_owned=owned.tooltip_text=="已取得的能力無法排除" and await press_disabled(owned)
        checks.block_reroll=client.upgrades.reroll_button.tooltip_text=="目前可選的能力已全部列出" and await press_disabled(client.upgrades.reroll_button)
        await create_timer(.25).timeout
        checks.no_command=emitted.size()==before_clicks
        var state=await client.api.request("/api/state?characterId="+f.id)
        var actual=state.character.run
        checks.protected=actual.offers.id==final.offer and actual.rerollsRemaining==final.rerolls and actual.exclusionsRemaining==final.exclusions and "thm.blizzard" not in actual.excludedAbilities and actual.abilities.get("thm.blizzard",0)==1
        await capture("protected-and-no-alternatives")
        var rank=card("thm.blizzard").find_children("*","Button",true,false).filter(func(b): return b.text=="升階")[0]
        checks.select_owned=await Controls.click(client,rank)
        for attempt in 40:
            if run_state().abilities.get("thm.blizzard",0)==2: break
            await create_timer(.05).timeout
        checks.ranked=run_state().abilities.get("thm.blizzard",0)==2
    var proof={"checks":checks,"route":run_data.dungeonId,"permanentLevelAtEntry":level,"runLevel":run_data.level,
        "defeats":defeated.map(func(e):return {"id":e.targetId,"tick":e.tick,"xp":e.amount}),
        "offers":transitions,"freshIds":new_ids,"commandsFromControls":emitted,"isolatedRunsSha256":f.runsSha256,
        "gpu":RenderingServer.get_video_adapter_name(),"fixture":"Fresh THM at level 1; the second independent test character has permanent level 17. Standard local town crystal, combat XP and pool with unmodified random state."}
    FileAccess.open(folder.path_join("level-%d.json"%level),FileAccess.WRITE).store_string(JSON.stringify(proof,"  ")+"\n")
    print(level," ",checks," ",transitions)
    for player in client.native_music.players: player.stop()
    client.queue_free()
    await create_timer(.25).timeout
    quit(0 if not false in checks.values() else 1)
