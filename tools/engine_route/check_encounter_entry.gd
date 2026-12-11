extends "check_duty_builds.gd"

func enter_at_counter(route_id: String) -> bool:
	var found=false
	if client.page=="town" and await preload("res://ClientRunCheck.gd").new()._visit(client,"route"):
		var routes=client.panel.find_child("DungeonRoute",true,false)
		if routes!=null:
			for i in routes.item_count:
				if routes.get_item_metadata(i)==route_id:
					await Click.select_option(client,routes,i)
					found=true
					break
	if found:
		await process_frame
		var chooser=client.panel.find_child("DutyBuildChoice",true,false)
		if chooser!=null: await Click.click(client,chooser.entered)
		else:
			for button in client.panel.find_children("*","Button",true,false):
				if button.text.begins_with("出發 ·") and button.is_visible_in_tree():
					await Click.click(client,button)
					break
	var deadline=Time.get_ticks_msec()+7000
	while found and client.page!="dungeon" and Time.get_ticks_msec()<deadline: await process_frame
	return client.page=="dungeon" and client.state.character.run.dungeonId==route_id

func run() -> void:
	var cfg=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
	client=load("res://Main.tscn").instantiate()
	root.add_child(client)
	await process_frame
	client.automated_check=true
	client.api.base_url=cfg.url
	client.api.token=cfg.token
	client.catalog=await client.api.request("/api/catalog")
	client.adventure=await client.api.request("/api/adventure")
	for action in client.catalog.abilities: client.abilities[action.id]=action
	output=client.project_root.path_join("evidence/client/encounter-entry").path_join(str(cfg.route).validate_filename())
	DirAccess.make_dir_recursive_absolute(output)
	await client._choose_character(cfg.id)
	var report={"characterId":cfg.id,"route":cfg.route,"events":[],"samples":[]}
	report.entered=await enter_at_counter(cfg.route)
	if report.entered:
		report.runId=client.state.character.run.id
		await shot("room")
		var seen={}
		var sample_at=0
		var previous_motion=Vector2.ZERO
		var helper=preload("res://ClientRunCheck.gd").new()
		var deadline=Time.get_ticks_msec()+int(cfg.seconds)*1000
		while client.page=="dungeon" and Time.get_ticks_msec()<deadline:
			var combat=client.state.get("combat")
			if combat is Dictionary:
				for event in combat.get("events",[]):
					var key=JSON.stringify(event)
					if seen.has(key): continue
					seen[key]=true
					report.events.append(event.duplicate(true))
					if event.kind=="enemy-telegraph" and not report.has("castFrame"):
						report.castFrame=event.tick
						await shot("cast")
				if Time.get_ticks_msec()>=sample_at:
					sample_at=Time.get_ticks_msec()+500
					var actors_sample=[]
					var pos=Vector2.ZERO
					for actor in combat.get("actors",[]):
						actors_sample.append({"id":actor.id,"position":actor.position,"hp":actor.health,"job":actor.jobId})
						if actor.id==cfg.id: pos=Vector2(actor.position.x,actor.position.z)
					var mechanics=combat.get("partyMechanics",[])
					report.samples.append({"tick":combat.tick,"actors":actors_sample,"mechanics":mechanics})
					var motion=helper._avoid(combat,cfg.id)
					for mechanic in mechanics if mechanics is Array else []:
						if cfg.id in mechanic.assignedActorIds:
							var offset=Vector2(mechanic.origin.x,mechanic.origin.z)-pos
							motion=offset.normalized() if offset.length()>mechanic.radius*.55 else Vector2.ZERO
						if not report.has(mechanic.kind):
							report[mechanic.kind]=combat.tick
							await shot(mechanic.kind)
					if motion!=Vector2.ZERO or previous_motion!=Vector2.ZERO:
						await client._command("move",{"x":motion.x,"z":motion.y})
					previous_motion=motion
			var run_state=client.state.character.run
			if run_state.phase in ["completed","failed"]:
				report.phase=run_state.phase
				await shot("result")
				await Click.click(client,client.settle_button)
				if client.duty_completion.shield.visible: await Click.click(client,client.duty_completion.confirm)
				var until=Time.get_ticks_msec()+5000
				while client.page!="town" and Time.get_ticks_msec()<until: await process_frame
				if client.page=="town":
					report.receipt=client.state.lastSettlement
					var dismiss=client.settlement_receipt.find_child("Dismiss",true,false)
					if dismiss!=null and dismiss.is_visible_in_tree(): await Click.click(client,dismiss)
					report.reentered=await enter_at_counter(cfg.route)
					if report.reentered:
						report.retryRunId=client.state.character.run.id
						report.retryInitialEvents=client.state.combat.events.duplicate(true)
						report.retryInitialMechanics=client.state.combat.get("partyMechanics",[])
				break
			if run_state.get("intermission") is Dictionary and run_state.intermission.status=="pending":
				await client._command("intermission",{"choiceId":run_state.intermission.id,"option":"safe"})
			if run_state.offers is Dictionary and not run_state.offers.options.is_empty():
				var choice=run_state.offers.options[0]
				var args={"offerId":run_state.offers.id,"abilityId":choice.abilityId}
				if choice.replacementRequired: args.replacementAbilityId=choice.replaceableAbilityIds[0]
				await client._command("select",args)
			await process_frame
	report.passed=report.entered and report.events.size()>0
	if cfg.route=="party.eight-drill":
		var outcomes=report.events.filter(func(e): return e.kind=="party-mechanic-resolved" and e.detail=="success").map(func(e): return int(e.amount))
		outcomes.sort()
		var max_roster=0
		for sample in report.samples: max_roster=maxi(max_roster,sample.actors.size())
		var clean=report.get("reentered",false) and report.get("retryRunId")!=report.get("runId")
		clean=clean and (report.get("retryInitialMechanics")==null or report.retryInitialMechanics.is_empty())
		report.checks={"occupancy":outcomes,"maximumRoster":max_roster,"cleanRetry":clean}
		report.passed=report.passed and outcomes==[3,3,8] and max_roster==8 and report.get("phase")=="completed" and clean
	report.endPage=client.page
	report.status=client.status.text
	FileAccess.open(output.path_join("entry.json"),FileAccess.WRITE).store_string(JSON.stringify(report))
	print("Encounter entry ",cfg.route," admitted=",report.entered," events=",report.events.size()," ",report.status)
	client.queue_free()
	await process_frame
	quit(0 if report.passed else 1)
