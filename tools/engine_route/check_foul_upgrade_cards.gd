extends SceneTree

const Controls=preload("res://ClientTestInput.gd")

func _initialize() -> void: call_deferred("verify")

func verify():
    var f=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    var client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    await process_frame
    client.automated_check=true
    client.api.base_url=f.url
    client.api.token=f.token
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for ability in client.catalog.abilities: client.abilities[ability.id]=ability
    await client._choose_character(f.id)
    var run=client.state.character.run
    var panel=client.upgrades
    var level=int(run.permanentLevelAtEntry)
    var checks={}
    checks.authority_offer=client.page=="dungeon" and run.dungeonId=="windcut.quarry" and run.offers.id==f.offerId and panel.signature==f.offerId and panel.visible
    var options=run.offers.options.map(func(o): return o.abilityId)
    checks.level_and_pool=level==int(f.level) and run.level>1 and "blm.foul" in options and not run.abilities.has("blm.foul")
    var matches=panel.find_children("*","Label",true,false).filter(func(label): return label.text=="穢濁")
    if matches.size()!=1: push_error("Missing Foul draft card"); quit(2); return
    var card=matches[0].get_parent().get_parent().get_parent().get_parent()
    var labels=card.find_children("*","Label",true,false).map(func(label): return label.text)
    var text="　·　".join(labels)
    var words=text.split("　·　")
    checks.cast= ("基礎詠唱 2.0 秒" in words and "瞬發" not in words) if level<80 else ("瞬發" in words and not "詠唱 2.0 秒" in text)
    var binding=client.presentation.icons["blm.foul"]
    var native_icon=Image.load_from_file(binding.path)
    var icons=card.find_children("*","TextureRect",true,false)
    checks.native_icon=binding.sourceRowId==7422 and binding.sourceIconId==2664 and binding.sourceNativePath=="ui/icon/002000/002664.tex" and icons.any(func(i): return i.texture!=null and i.texture.get_image().get_data()==native_icon.get_data())
    panel.offer_scroll.ensure_control_visible(card)
    await process_frame
    await RenderingServer.frame_post_draw
    var folder=client.project_root.path_join("evidence/client/polyglot")
    var image_name="foul-card-%d.png"%level
    var area=panel.offer_scroll.get_global_rect()
    checks.card_in_view=area.encloses(card.get_global_rect())
    checks.frame=root.get_texture().get_image().save_png(folder.path_join(image_name))==OK
    var pick=card.find_children("*","Button",true,false).filter(func(b): return b.text in ["取得能力","替換能力"])
    checks.selected=pick.size()==1 and await Controls.click(client,pick[0])
    for i in 40:
        if client.state.character.run.abilities.has("blm.foul"): break
        await create_timer(.05).timeout
    checks.earned=client.state.character.run.abilities.get("blm.foul",0)==1
    var report={"checks":checks,"permanentLevelAtEntry":level,"runLevel":run.level,"routeId":run.dungeonId,
        "encounter":client.state.combat.encounterId,"offer":f.offerId,"offeredAbilities":options,"randomSeed":f.seed,
        "enemyDefeats":f.earned,"labels":labels,"sourceAction":7422,"sourceTrait":461,"icon":binding.sourceNativePath,
        "image":image_name,"gpu":RenderingServer.get_video_adapter_name(),
        "guide":"https://www.ffxiv.com.tw/web/intro/guide/battle/blackmage/",
        "nativeTiming":f.timing,
        "fixture":"Isolated promoted BLM and deterministic random seed. Actual enemy defeat granted the displayed level-up choice."}
    FileAccess.open(folder.path_join("foul-card-%d.json"%level),FileAccess.WRITE).store_string(JSON.stringify(report,"  ")+"\n")
    print(level," ",checks," ",labels)
    for player in client.native_music.players: player.stop()
    client.queue_free()
    await create_timer(.25).timeout
    quit(0 if not false in checks.values() else 1)
