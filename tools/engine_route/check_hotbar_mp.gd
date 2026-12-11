extends SceneTree

const Click=preload("res://ClientTestInput.gd")
var client
var config: Dictionary
var output: String
var samples: Array=[]
var failure: String=""

func _initialize() -> void: call_deferred("run")

func actor() -> Dictionary:
	for a in client.state.combat.actors:
		if a.id==config.id: return a
	return {}

func shot(file: String) -> void:
	if DisplayServer.get_name()=="headless": return
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(output.path_join(file+".png"))

func check_cast(id: String,price: int,stage: String) -> bool:
	var deadline=Time.get_ticks_msec()+7500
	while client.manual_request_pending or actor().cast!=null or actor().nextCastAt>client.state.combat.tick:
		if Time.get_ticks_msec()>deadline:
			failure="GCD did not clear: "+stage
			return false
		await process_frame
	var living=client.state.combat.enemies.filter(func(e):return e.health>0 and e.get("targetable",true))
	var next_room=Time.get_ticks_msec()+8000
	while living.is_empty():
		if Time.get_ticks_msec()>next_room:
			failure="No target for "+stage
			return false
		var choice=client.state.character.run.get("intermission")
		if choice is Dictionary and choice.status=="pending":
			await client._command("intermission",{"choiceId":choice.id,"option":"safe"})
		await process_frame
		living=client.state.combat.enemies.filter(func(e):return e.health>0 and e.get("targetable",true))
	living.sort_custom(func(a,b):return a.health>b.health)
	if actor().targetId!=living[0].id:
		await client._command("target",{"targetId":living[0].id})
	var hud=client.job_hud
	var button: Button=hud.manual_buttons[id]
	var cost: Label=hud.mana_cost_labels[id]
	var before=actor()
	var displayed=cost.text
	if int(before.skillManaCosts[id])!=price or displayed!=str(price) or not cost.is_visible_in_tree():
		failure="%s: expected %s, got %s (MP %s)"%[stage,price,cost.text,before.mana]
		return false
	if not ("目前消耗 %d MP"%price in button.tooltip_text) or "→" in button.tooltip_text:
		failure=stage+" incorrect current-rank tooltip: "+button.tooltip_text
		return false
	var rect=button.get_global_rect()
	var price_rect=cost.get_global_rect()
	if price_rect.position.x>rect.position.x+5 or price_rect.end.y<rect.end.y-5 or price_rect.end.x>rect.end.x+2:
		failure=stage+" cost is outside the lower-left corner"
		return false
	if stage in ["hearts","firestarter"]: await shot(stage)
	var tick_before=client.state.combat.tick
	if not await Click.click(client,button):
		failure="Unable to click "+stage
		return false
	var end=Time.get_ticks_msec()+5500
	while Time.get_ticks_msec()<end:
		for event in client.state.combat.events:
			if event.actorId==config.id and event.abilityId==id and event.kind=="cast-completed" and event.tick>=tick_before:
				var spent=int(event.amount)
				if spent!=price:
					failure="%s: UI %d, spent %d"%[stage,price,spent]
					return false
				samples.append({"stage":stage,"id":id,"mpShown":displayed,
					"committed":spent,"mpBefore":before.mana,"fire":before.astralFire,"ice":before.umbralIce,
					"hearts":before.umbralHearts,"firestarter":before.firestarter,"rank":before.abilities[id],
					"icon":str(rect),"label":str(price_rect),"tick":event.tick})
				if stage=="firestarter":
					var cooldown=client.job_hud.cooldown_views[id]
					if not cooldown.is_visible_in_tree() or not cost.is_visible_in_tree():
						failure="Shared cooldown or corner price disappeared after Firestarter"
						return false
					await shot("shared-recast")
				return true
		await process_frame
	failure="Hotbar did not complete "+stage+" "+client.status.text
	return false

func run() -> void:
	config=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
	client=load("res://Main.tscn").instantiate()
	root.add_child(client)
	await process_frame
	client.automated_check=true
	client.api.base_url=config.url
	client.api.token=config.token
	client.catalog=await client.api.request("/api/catalog")
	client.adventure=await client.api.request("/api/adventure")
	for a in client.catalog.abilities:client.abilities[a.id]=a
	await client._choose_character(config.id)
	output=client.project_root.path_join("evidence/client/hotbar-mp")
	DirAccess.make_dir_recursive_absolute(output)
	await client._command("ability",{"abilityId":"thm.manaward"})
	await client._command("target",{"targetId":"quarry-forewatch"})
	for step in [["blm.ice_shift",800,"neutral"],["blm.freeze",0,"ice"],["blm.fire_shift",0,"ice_to_fire"],
			["thm.fire",800,"hearts"],["blm.flare",-1,"flare_with_hearts"]]:
		var price=int(step[1]) if step[1]>=0 else floori(int(actor().mana)*.66)
		if not await check_cast(step[0],price,step[2]):break
	if failure.is_empty():
		var hud=client.job_hud
		var player=actor()
		if hud.mana_cost_labels["thm.fire"].text!="1600" or hud.mana_cost_labels["blm.flare"].text!=str(int(player.mana)):
			failure="Astral Fire or Flare retained a spent heart"
	if failure.is_empty(): await check_cast("thm.fire",1600,"astral_fire_without_hearts")
	if failure.is_empty():
		await client._command("ability",{"abilityId":"blm.manafont"})
		await check_cast("blm.paradox",1600,"paradox")
	if failure.is_empty(): await check_cast("blm.fire_shift",0,"firestarter")
	if failure.is_empty(): await check_cast("blm.despair",int(actor().mana),"all_mp")
	if failure.is_empty() and (actor().mana!=0 or client.job_hud.mana_cost_labels["blm.despair"].text!="0" or
		not ("MP 不足" in client.job_hud.manual_buttons["blm.despair"].tooltip_text)):
		failure="Zero MP and minimum cast requirement did not reach the hotbar"
	var evidence={"passed":failure.is_empty(),"detail":failure,"samples":samples,
		"fixture":"Level 100 BLM with five acquired spells in an isolated quarry run. MP costs were read immediately before pressing the real skill buttons."}
	FileAccess.open(output.path_join("check.json"),FileAccess.WRITE).store_string(JSON.stringify(evidence,"  "))
	print("HOTBAR MP ",evidence.passed," ",failure," ",samples.size()," casts")
	client.set_process(false)
	client.encounter_view.reset_run()
	client.spell_effects.clear()
	client.native_music.select_cue("","")
	await create_timer(0.6).timeout
	client.queue_free()
	await process_frame
	quit(0 if failure.is_empty() else 1)
