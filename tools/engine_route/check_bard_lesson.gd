extends SceneTree

const Click=preload("res://ClientTestInput.gd")
var game
var out: String

func _initialize() -> void: call_deferred("verify")

func fail(message: String) -> void:
    push_error(message)
    quit(1)

func wait_until(condition: Callable,seconds: float=25.0) -> bool:
    var until=Time.get_ticks_msec()+int(seconds*1000)
    while Time.get_ticks_msec()<until:
        if condition.call(): return true
        await process_frame
    return false

func save_image(key: String) -> void:
    await RenderingServer.frame_post_draw
    root.get_texture().get_image().save_png(out.path_join(key+".png"))

func verify() -> void:
    var fixture=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    game=load("res://Main.tscn").instantiate()
    root.add_child(game)
    await process_frame
    game.automated_check=true
    game.api.base_url=fixture.url
    game.api.token=fixture.token
    game.catalog=await game.api.request("/api/catalog")
    game.adventure=await game.api.request("/api/adventure")
    for a in game.catalog.abilities: game.abilities[a.id]=a
    await game._choose_character(fixture.id)
    out=game.project_root.path_join("evidence/client/bard/lesson-35")
    DirAccess.make_dir_recursive_absolute(out)
    Click.key(root,KEY_J)
    await process_frame
    var journal=game.journal
    if not await Click.click(game,journal.find_child("JournalTabJob",true,false)):
        fail("Town journal did not open the job missions."); return
    var picker=journal.find_child("QuestPicker",true,false)
    var row=picker.get_item_index(66622)
    if row<0: fail("Selected Bard cannot find the Lv35 quest."); return
    picker.select(row)
    picker.item_selected.emit(row)
    await process_frame
    var reward=journal.find_child("JobSkillReward",true,false)
    if reward==null or not reward.get_child(-1).text.contains("光陰神的禮讚凱歌"):
        fail("Native job reward absent from journal for "+str(journal.selected)+", entries "+str(journal.body.get_children())); return
    var source_icon: Texture2D=journal.skills.icon("brd.wardens_paean")
    if source_icon==null or reward.get_child_count()!=2:
        fail("Native action icon absent from the job reward."); return
    var waiting=journal.find_child("AdvanceJobObjective",true,false)
    if waiting==null or not waiting.text.contains("接雨草樹林"):
        fail("No native destination in the quest journal."); return
    await save_image("journal")
    journal.scroll.ensure_control_visible(waiting)
    if not await Click.click(game,waiting): fail("The waiting control was blocked."); return
    if not await wait_until(func():return journal.find_child("EnterJobTrial",true,false)!=null):
        fail("The completed wait did not open the hunt."); return
    var begin=journal.find_child("EnterJobTrial",true,false)
    journal.scroll.ensure_control_visible(begin)
    if not await Click.click(game,begin): fail("The trial entry control was blocked."); return
    var id="quest-target.4305637"
    if not await wait_until(func():return game.scene_key=="job-quest.66622" and game.encounter_view.entities.has(id),55):
        fail("The native field and first spirit did not load."); return
    var view=game.encounter_view.entities[id]
    var actor=view.get_node_or_null("Visual")
    var nameplate=view.get_node_or_null("Nameplate")
    var geom=game.scene_map.geometry
    if geom.loaded_instances<1 or actor==null or not actor.has_meta("skeleton_path") or nameplate==null or not nameplate.text.contains("徘徊之魂"):
        fail("Native spirit model, label or Raincatcher Gully geometry missing."); return
    # Keep the same actual first enemy alive while the Python side obtains the snapshot.
    await game.api.request("/api/command",{"requestId":game.api.operation_id(),"characterId":fixture.id,"kind":"autocast","args":{"enabled":false}})
    await game.api.request("/api/command",{"requestId":game.api.operation_id(),"characterId":fixture.id,"kind":"target","args":{"targetId":id}})
    await create_timer(2.5).timeout
    var pixel=game.camera.unproject_position(view.global_position+Vector3.UP)
    if game.camera.is_position_behind(view.global_position) or not root.get_visible_rect().has_point(pixel) or pixel.y>root.size.y*0.75:
        fail("The quest enemy is outside the usable default camera view at "+str(pixel)); return
    await save_image("raincatcher-gully")
    var report={"device":RenderingServer.get_video_adapter_name(),"quest":66622,"rewardIcon":2609,
        "clicked":["AdvanceJobObjective","EnterJobTrial"],"sourceInstances":geom.loaded_instances,
        "visibleName":nameplate.text,"modelScale":actor.scale.x,"skeleton":str(actor.get_meta("skeleton_path")),
        "route":game.scene_key,"screenPosition":str(pixel)}
    FileAccess.open(out.path_join("check.json"),FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    quit(0)
