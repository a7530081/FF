extends SceneTree

const Click=preload("res://ClientTestInput.gd")
var client
var output: String
var results: Array=[]
var failure: String=""

func _initialize() -> void:call_deferred("run")

func shot(id: String) -> void:
	if DisplayServer.get_name()=="headless":return
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(output.path_join(id+".png"))

func walk_to_route() -> bool:
	client.automated_check=false
	var end=Time.get_ticks_msec()+(30000 if client.town.has_method("path_to") else 11000)
	var held: Array=[]
	# Full-territory Ul'dah: follow a flood path on the original collision (the server's route point is not
	# reachable in a straight line from the spawn). Keys assume the default camera heading, as before.
	var path: Array=client.town.path_to(client.town_position,client.town.station_position("route"),2.0) if client.town.has_method("path_to") else []
	var step:=0
	while Time.get_ticks_msec()<end and client.town.nearest_station(client.town_position)!="route":
		while step+1<path.size() and Vector2(path[step].x-client.town_position.x,path[step].z-client.town_position.z).length()<.35:step+=1
		var goal: Vector3=path[step] if not path.is_empty() else client.town.station_position("route")
		var target: Vector3=goal-client.town_position
		var keys: Array=[]
		var dead:=.15 if not path.is_empty() else .4
		if absf(target.x)>dead:keys.append(KEY_D if target.x>0 else KEY_A)
		if absf(target.z)>dead:keys.append(KEY_S if target.z>0 else KEY_W)
		for code in held:
			if code not in keys:movement_key(code,false)
		for code in keys:
			if code not in held:movement_key(code,true)
		held=keys
		await process_frame
	for code in held:movement_key(code,false)
	client.automated_check=true
	Click.key(root,KEY_E)
	await process_frame
	return client.town_station=="route"

func movement_key(code: Key,down: bool) -> void:
	var event=InputEventKey.new()
	event.physical_keycode=code
	event.keycode=code
	event.pressed=down
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func exercise(check: Dictionary) -> bool:
	client.api.token=check.token
	await client._choose_character(check.id)
	if client.page!="town" or not await walk_to_route():
		failure="Could not reach the route NPC "+check.build
		return false
	var routes: OptionButton=client.panel.find_child("DungeonRoute",true,false)
	var option=-1
	for i in routes.item_count:
		if routes.get_item_metadata(i)=="windcut.quarry":option=i
	if option>=0:await Click.select_option(client,routes,option)
	if client.town_route_id!="windcut.quarry":
		failure="Route selection (index %d, active '%s')"%[option,client.town_route_id]
		return false
	await process_frame
	var chooser=client.panel.find_child("DutyBuildChoice",true,false)
	var end=Time.get_ticks_msec()+5000
	while Time.get_ticks_msec()<end and not chooser.previews.has(check.build):await process_frame
	var tab=chooser.find_child("Choose_"+str(check.build).replace(".","_"),true,false)
	if chooser.buttons.size()!=3 or not await Click.click(client,tab):
		failure="Three build buttons"
		return false
	if client.state.character.run!=null or chooser.builds[chooser.selected].id!=check.build:
		failure="Preview started the dungeon or selected a wrong build"
		return false
	var origin=chooser.find_child("StartingSkills",true,false).text
	var strategy=chooser.find_child("AutoStrategy",true,false).text
	var recommendations=chooser.find_child("DraftPreferences",true,false)
	if "暴雪" not in origin or recommendations.get_child_count()!=3 or strategy.length()<12:
		failure="Missing actual starter, strategy, or preferences"
		return false
	if chooser.entered.get_global_rect().end.y>root.get_visible_rect().end.y:
		failure="Entry button beyond viewport"
		return false
	await shot(check.build.get_slice(".",1))
	if not await Click.click(client,chooser.find_child("ShowStartingLoadout",true,false)):
		failure="Cannot inspect granted job skills"
		return false
	var grid=chooser.find_child("StartingLoadout",true,false).get_child(0)
	var granted: Array=[]
	for item in grid.get_children():granted.append(str(item.get_meta("ability_id")))
	granted.sort()
	if granted.is_empty() or "thm.blizzard" not in granted or "blm.between_lines" in granted:
		failure="Incorrect actual level or prerequisite handling"
		return false
	if check.level==30: await shot("level-30-start")
	if not await Click.click(client,chooser.entered):
		failure="Entry click"
		return false
	end=Time.get_ticks_msec()+6000
	while Time.get_ticks_msec()<end and client.page!="dungeon":await process_frame
	if client.page!="dungeon":
		failure="Entry was rejected: "+client.status.text
		return false
	var entered=client.state.character.run
	var actual: Array=entered.abilities.keys()
	actual.sort()
	if actual!=granted or entered.buildId!=check.build or entered.dungeonId!="windcut.quarry":
		failure="Preview did not match real admission "+check.build
		return false
	results.append({"build":check.build,"level":check.level,"startingText":origin,"strategy":strategy,
		"acquired":actual,"matchesPreview":true,"route":entered.dungeonId,"openedAt":"town route NPC · E"})
	return true

func run() -> void:
	var config=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
	client=load("res://Main.tscn").instantiate()
	root.add_child(client)
	await process_frame
	client.automated_check=true
	client.api.base_url=config.url
	client.api.token=config.players[0].token
	client.catalog=await client.api.request("/api/catalog")
	client.adventure=await client.api.request("/api/adventure")
	for a in client.catalog.abilities:client.abilities[a.id]=a
	output=client.project_root.path_join("evidence/client/builds")
	DirAccess.make_dir_recursive_absolute(output)
	for character in config.players:
		if not await exercise(character):break
	var passed=failure.is_empty() and results.size()==3
	FileAccess.open(output.path_join("check.json"),FileAccess.WRITE).store_string(JSON.stringify({"passed":passed,"failure":failure,"runs":results},"  "))
	print("DUTY BUILDS ",passed," ",failure)
	client.set_process(false)
	client.encounter_view.reset_run()
	client.spell_effects.clear()
	client.native_music.select_cue("","")
	await create_timer(.6).timeout
	client.queue_free()
	await process_frame
	quit(0 if passed else 1)
