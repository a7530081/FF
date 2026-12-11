extends PanelContainer

signal command_requested(kind: String,args: Dictionary,cut_id: int)
signal replay_requested(cut_id: int)
signal closed

const Style = preload("BattleUiStyle.gd")
const QuestText = preload("QuestText.gd")
const Career = preload("CareerPresentation.gd")
var skills = preload("AbilityPresentation.gd").new()
var root_dir := ""
var chapters: Array = []
var jobs: Array = []
var story: Dictionary = {}
var career: Dictionary = {}
var catalogue: Dictionary = {}
var rewards_by_quest: Dictionary = {}
var reward_items: Dictionary = {}
var playable: Dictionary = {}
var available: Array = []
var completed: Array = []
var entries: Dictionary = {}
var tab := "main"
var selected := 0
var chapter_index := -1
var contact := 0
var content := VBoxContainer.new()
var scroll := ScrollContainer.new()
var body := VBoxContainer.new()
var loaded_catalog := false
var last_state := ""
var place_names: Dictionary = {}
var meeting_open := false
var all_jobs := false
# The quest-instance and general resident ENpcBase rows are identical in all
# named appearance / equipment fields in the installed TC tables.
const QUEST_RESIDENTS = {1003988:1001353,1001140:1000100}

func _ready() -> void:
    name = "StoryJournal"
    set_anchors_preset(Control.PRESET_TOP_RIGHT)
    offset_left = -524
    offset_right = -27
    offset_top = 30
    add_theme_stylebox_override("panel",Style.window_frame())
    add_child(content)
    var header := HBoxContainer.new()
    content.add_child(header)
    var title = Style.label("任務日誌",24,Style.GOLD)
    title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    header.add_child(title)
    var close_button = Style.button("關閉",Style.MUTED)
    close_button.name = "CloseJournal"
    close_button.pressed.connect(func(): hide(); closed.emit())
    header.add_child(close_button)
    content.add_child(Style.title_rule())
    content.add_child(scroll)
    scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
    scroll.custom_minimum_size = Vector2(450,545)
    body.add_theme_constant_override("separation",9)
    body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    scroll.add_child(body)
    hide()

func configure(project_root: String) -> void:
    root_dir = project_root
    skills.configure(project_root)
    var locations = root_dir+"/state/conversion-cache/story/territories.json"
    if FileAccess.file_exists(locations): place_names = JSON.parse_string(FileAccess.get_file_as_string(locations))

func sync_data(adventure: Dictionary,cat: Dictionary,snapshot: Dictionary,scenes: Dictionary) -> void:
    var data = adventure.get("mainScenario",{})
    if not loaded_catalog and data is Dictionary and not data.get("chapters",[]).is_empty():
        chapters = data.chapters
        for chapter in chapters:
            for quest in chapter.get("quests",[]): entries[int(quest.id)] = quest
        loaded_catalog = true
    catalogue = cat
    if rewards_by_quest.is_empty():
        for row in cat.get("questRewards",[]): rewards_by_quest[int(row.questId)]=row
        for item in cat.get("nativeItems",[]): reward_items[item.id]=item
    jobs = cat.get("jobQuests",[])
    playable = scenes
    story = snapshot.get("mainScenario") if snapshot.get("mainScenario") is Dictionary else {}
    career = snapshot.get("character",{}).get("career",{})
    available = story.get("availableQuestIds",[]).map(func(value): return int(value))
    completed = story.get("completedQuestIds",[]).map(func(value): return int(value))
    var sig = JSON.stringify([story,career.get("jobQuests",{}),career.get("progress",{}),career.get("selectedJobId",""),career.get("studyJobId"),career.get("unlockedJobs",[]),career.get("qualifiedJobs",[]),career.get("unlockFlags",[])])
    if sig != last_state:
        last_state = sig
        if visible: _render()

func reset_character() -> void:
    last_state = ""
    selected = 0
    contact = 0
    chapter_index = -1
    meeting_open = false
    hide()

func open_journal(id: int = 0,station_npc: int = 0) -> void:
    contact = station_npc
    meeting_open = station_npc != 0
    tab = "main"
    chapter_index = -1
    selected = id if id else _integer(story.get("activeQuestId"))
    if selected == 0 and not available.is_empty(): selected = int(available[0])
    if station_npc and id == 0:
        for q in jobs:
            var p = _job_person(q)
            if _id(p)==station_npc and _job_valid(q):
                tab = "job"
                selected = int(q.questId)
                break
    show()
    _render()

func tracked_text() -> String:
    var id = _integer(story.get("activeQuestId"))
    if id and entries.has(id): return str(entries[id].title)+"　"+str(story.get("objectiveText",""))
    if not available.is_empty() and entries.has(int(available[0])): return "可接主線　"+str(entries[int(available[0])].title)
    return ""

func station_quest(npc: int) -> int:
    var active = _integer(story.get("activeQuestId"))
    if active and entries.has(active) and _same_npc(_id(entries[active].get("target",{})),npc): return active
    for i in available:
        if entries.has(int(i)) and _same_npc(_id(entries[int(i)].get("issuer",{})),npc): return int(i)
    for q in jobs:
        if _job_valid(q) and _id(_job_person(q)) == npc: return -int(q.questId)
    return 0

func open_station(npc: int,id: int) -> void:
    open_journal(absi(id),npc)
    if id < 0:
        tab = "job"
        _render()

func open_job(id: int) -> void:
    open_journal()
    tab="job"
    selected=id
    _render()

func _render() -> void:
    for old in body.get_children():
        body.remove_child(old)
        old.queue_free()
    var tabs := HBoxContainer.new()
    body.add_child(tabs)
    for key in ["main","job","archive"]:
        var btn = Style.button({"main":"主線","job":"職業任務","archive":"已完成"}[key],Style.GOLD if tab==key else Style.MUTED)
        btn.name = "JournalTab"+key.capitalize()
        btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
        btn.pressed.connect(_switch_tab.bind(key))
        tabs.add_child(btn)
    var list: Array = []
    if tab == "job":
        var job_filter=OptionButton.new()
        job_filter.name="JobQuestFilter"
        job_filter.add_item("目前職業與可跨職修習")
        job_filter.add_item("全部職業")
        job_filter.select(1 if all_jobs else 0)
        job_filter.item_selected.connect(func(i): all_jobs=i==1; selected=0; meeting_open=false; _render())
        body.add_child(job_filter)
        for q in jobs:
            if all_jobs or _job_valid(q): list.append(q)
    elif tab == "archive":
        for i in completed:
            if entries.has(int(i)): list.append(entries[int(i)])
        for q in jobs:
            if _job_status(q) == "completed": list.append(q)
    else:
        var filter := OptionButton.new()
        filter.name = "ChapterFilter"
        filter.add_item("目前進度",0)
        for i in range(chapters.size()): filter.add_item(str(chapters[i].get("title",""))+"　"+str(chapters[i].get("patch","")),i+1)
        filter.select(chapter_index+1)
        filter.item_selected.connect(func(idx): chapter_index=idx-1; selected=0; meeting_open=false; _render())
        body.add_child(filter)
        if chapter_index >= 0:
            list = chapters[chapter_index].get("quests",[])
        else:
            var active = _integer(story.get("activeQuestId"))
            if active and entries.has(active): list.append(entries[active])
            for i in available:
                if entries.has(int(i)) and int(i)!=active: list.append(entries[int(i)])
    if list.is_empty():
        _line("目前沒有可顯示的任務。",16,Style.MUTED)
        return
    var picker := OptionButton.new()
    picker.name = "QuestPicker"
    picker.fit_to_longest_item = false
    var found := -1
    for i in range(list.size()):
        var row: Dictionary = list[i]
        var id = int(row.get("questId",row.get("id",0)))
        picker.add_item(str(row.get("name",row.get("title",""))),id)
        if id==selected: found=i
    if found<0: found=0; meeting_open=false
    picker.select(found)
    selected=picker.get_item_id(found)
    picker.item_selected.connect(func(idx): selected=picker.get_item_id(idx); meeting_open=false; contact=0; _render())
    body.add_child(picker)
    _detail(list[found])

func _switch_tab(key: String) -> void:
    tab=key
    selected=0
    meeting_open=false
    contact=0
    _render()

func _detail(q: Dictionary) -> void:
    var job = q.has("questId")
    var id = int(q.get("questId",q.get("id",0)))
    var main_active = _integer(story.get("activeQuestId"))==id
    var done = _job_status(q)=="completed" if job else id in completed
    var active = _job_status(q) in ["active","ready"] if job else main_active
    var ready = _job_status(q)=="ready" if job else main_active and bool(story.get("canComplete",false))
    var can_accept = _can_accept_job(q) if job else id in available
    var person = _job_person(q) if job else q.get("target" if active or done else "issuer",{})
    if not person is Dictionary: person={}
    var status = "已完成" if done else "可交付" if ready else "進行中" if active else "可接取" if can_accept else "尚未開放"
    _line(str(q.get("name",q.get("title",""))),21,Style.GOLD)
    _line("%s　·　Lv.%d" % [status,int(q.get("requiredLevel",1))],14,Style.MUTED)
    if not job and (main_active or can_accept):
        _line("任務報酬　職業經驗 +%d" % int(story.get("rewardCareerExperience",0)),15,Style.GOLD)
    var objective = q.get("objective" if job else "objectiveText","")
    if main_active and not str(story.get("objectiveText","")).is_empty(): objective = story.objectiveText
    var summary = str(q.get("summary",""))
    if not summary.is_empty(): _line(summary,16)
    if objective is String and not objective.is_empty() and objective != summary: _line(objective,16)
    if job and int(q.get("rewardActionId",0))>0:
        for skill in catalogue.get("abilities",[]):
            if not skill.get("sourceActionIds",[]).any(func(source):return int(source)==int(q.rewardActionId)): continue
            var unlock=HBoxContainer.new()
            unlock.name="JobSkillReward"
            var icon: Texture2D=skills.icon(str(skill.id))
            if icon: unlock.add_child(Style.icon(icon,30,Style.GOLD))
            unlock.add_child(Style.label("習得技能　"+str(skill.name),16,Style.GOLD))
            body.add_child(unlock)
            break
    _reward_preview(id)
    if job and active and int(q.get("requiredActions",0))>0:
        _line("職業練習　%d / %d" % [int(career.get("jobQuests",{}).get(str(id),{}).get("actions",0)),int(q.requiredActions)],15)
    if job and q.get("qualificationOnly",false) and not q.get("anyCombatClass",false) and career.get("progress",{}).has(q.baseJobId):
        if career.get("studyJobId")==q.baseJobId:
            _line("修習中　"+str(q.baseJobId),14,Style.GOLD)
        elif _enrolled(str(q.baseJobId)):
            _button("恢復行會修習","ResumeJobStudy",func(): command_requested.emit("job-study-select",{"jobId":q.baseJobId},0))
    if job and not active and not done and not can_accept:
        var pre = _integer(q.get("requiredClassQuestId"))
        var pre_msq = _integer(q.get("requiredMsqId"))
        var alternative=_integer(q.get("alternativeRequiredClassQuestId"))
        if q.get("requiresArmoury",false) and not _armoury_unlocked():
            _line("先完成起始職業的 Lv.10 行會任務，開放兵裝系統。",14,Style.MUTED)
        if pre and not _quest_finished(pre) and not _quest_finished(alternative):
            for row in jobs:
                if int(row.questId)==pre or int(row.questId)==alternative: _line(("可選前置　" if alternative else "前置職業任務　")+str(row.name),14,Style.MUTED)
        if pre_msq and not _msq_gate(pre_msq):
            _line("前置主線　"+str(entries.get(pre_msq,{}).get("title",str(pre_msq))),14,Style.MUTED)
    if job and q.get("qualificationOnly",false) and q.get("kind","")=="promotion":
        _line("報酬　永久職業資格、職業水晶",14,Style.GOLD)
    var who := str(person.get("name",""))
    var territory := _integer(person.get("territoryId"))
    var place := str(person.get("territoryName",person.get("placeName",place_names.get(str(territory),""))))
    if not who.is_empty(): _line(("交付對象　" if active or done else "派任者　")+who,16,Style.GOLD)
    if not place.is_empty(): _line("會面地點　"+place,14,Style.MUTED)
    if not job and (active or done or can_accept) and not q.get("dialogue",[]).is_empty():
        var transcript=VBoxContainer.new()
        var toggle=Style.button("展開任務原文",Style.MUTED)
        toggle.name="ReadQuestDialogue"
        toggle.toggle_mode=true
        toggle.toggled.connect(func(open): transcript.visible=open; toggle.text="收合任務原文" if open else "展開任務原文")
        body.add_child(toggle)
        body.add_child(transcript)
        for line in q.dialogue:
            var label=Style.label(QuestText.fill_entry(line).strip_edges(),15)
            label.custom_minimum_size.x=400
            label.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
            transcript.add_child(label)
        transcript.hide()
    var cut_id = _playable_cut(id,q)
    if not job and (done or active) and not q.get("cutscenes",[]).is_empty() and not cut_id:
        _line("原過場檔已確認，此任務的動作尚待轉製。",14,Style.MUTED)
    if done and cut_id:
        _button("重看過場節錄","ReplayQuestScene",func(): replay_requested.emit(cut_id))
    if done: return
    if not active and not can_accept: return
    if active and not ready:
        if job and q.get("objectiveSteps") is Array:
            var step_index=int(career.get("jobQuests",{}).get(str(id),{}).get("stepIndex",0))
            if step_index>=0 and step_index<q.objectiveSteps.size():
                var step:Dictionary=q.objectiveSteps[step_index]
                _line("目前目標　%d / %d　%s"%[step_index+1,q.objectiveSteps.size(),step.label],16,Style.GOLD)
                var where=str(place_names.get(str(int(step.territoryId)),""))
                if where!="": _line("目的地　"+where,14,Style.MUTED)
                if int(career.jobQuests[str(id)].get("heldEventItemId",0))>0: _line("持有任務物品　"+str(q.get("eventItemName","")),14)
                _button(str(step.label),"AdvanceJobObjective",func(): command_requested.emit("job-quest-step",{"questId":id,"stepId":step.id,"objectId":int(step.objectId)},0))
                return
        var route=q.get("requiredRouteId") if job else story.get("requiredRouteId")
        if route is String and not route.is_empty():
            for build in catalogue.get("builds",[]):
                var equipped=career.get("selectedJobId","")
                if equipped in build.get("jobIds",[]) or build.get("jobId")==equipped:
                    _button("前往職業試煉" if job else "前往主線目的地","EnterJobTrial" if job else "EnterStoryRoute",func(): command_requested.emit("enter",{"routeId":route,"buildId":build.id},0))
                    break
        if cut_id: _button("觀看過場節錄","PreviewQuestScene",func(): replay_requested.emit(cut_id))
        return
    if not meeting_open:
        _button("前往會面 · "+who if not who.is_empty() else "查看任務","MeetContact",func(): meeting_open=true; contact=_id(person); _render())
        return
    if _id(person) > 0 and not _same_npc(_id(person),contact):
        meeting_open=false
        _render()
        return
    var portrait_path = root_dir+"/state/conversion-cache/story/portraits/%d.png" % int(QUEST_RESIDENTS.get(_id(person),_id(person)))
    if FileAccess.file_exists(portrait_path):
        var portrait = TextureRect.new()
        portrait.name="ContactPortrait"
        portrait.texture=ImageTexture.create_from_image(Image.load_from_file(portrait_path))
        portrait.custom_minimum_size=Vector2(160,132)
        portrait.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
        portrait.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_CENTERED
        body.add_child(portrait)
    var kind = ("job-quest-turn-in" if active else "job-quest-accept") if job else ("msq-complete" if active else "msq-accept")
    var args := {"questId":id}
    if _id(person)>0: args["npcId"]=_id(person)
    _button("觀看對話並交付" if active and cut_id else "交付任務" if active else "接受任務","CompleteQuest" if active else "AcceptQuest",func(): command_requested.emit(kind,args,cut_id if active else 0))

func _playable_cut(quest_id: int,q: Dictionary) -> int:
    for c in q.get("cutscenes",[]):
        var id = _integer(c.get("id",c.get("cutsceneId",0))) if c is Dictionary else _integer(c)
        if playable.has(str(id)): return id
    for key in playable:
        if int(playable[key].get("questId",0))==quest_id: return int(key)
    return 0

func _job_status(q: Dictionary) -> String:
    return str(career.get("jobQuests",{}).get(str(int(q.questId)),{}).get("status","")).to_lower()

func _job_person(q: Dictionary) -> Dictionary:
    var person = q.get("receiver" if _job_status(q) in ["active","ready","completed"] else "issuer",{})
    return person if person is Dictionary else {}

func _job_valid(q: Dictionary) -> bool:
    if _job_status(q) in ["active","ready"] or q.get("anyCombatClass",false) or q.get("qualificationOnly",false) and q.get("baseJobId")==career.get("studyJobId"): return true
    var job = Career.job(catalogue,career.get("selectedJobId",""))
    return q.get("baseJobId","")==str(job.get("baseJobId",career.get("selectedJobId",""))) or q.get("baseJobId","")==career.get("selectedJobId")

func _can_accept_job(q: Dictionary) -> bool:
    var base=str(q.get("baseJobId",""))
    var current=str(career.get("selectedJobId",""))
    var origin_job=career.get("originalClass")==base
    if q.get("kind")=="enrollment" and origin_job: return false
    if q.get("kind")=="class" and not q.get("qualificationOnly",false) and int(q.get("requiredLevel",0))==1 and not origin_job: return false
    if q.get("requiresArmoury",false) and not _armoury_unlocked(): return false
    if not q.get("anyCombatClass",false) and not q.get("qualificationOnly",false) and current!=base: return false
    if q.get("kind")=="promotion" and (q.targetJobId in career.get("qualifiedJobs",[]) or q.targetJobId in career.get("unlockedJobs",[])): return false
    var level=Career.level(career,catalogue,current if q.get("anyCombatClass",false) else base)
    if level<int(q.get("requiredLevel",1)): return false
    var pre = _integer(q.get("requiredClassQuestId"))
    if pre and not _quest_finished(pre) and not _quest_finished(_integer(q.get("alternativeRequiredClassQuestId"))): return false
    var msq = _integer(q.get("requiredMsqId"))
    return msq==0 or _msq_gate(msq)

func _msq_gate(id:int)->bool:
    return ("msq."+str(id)) in career.get("unlockFlags",[])

func _quest_finished(id: int) -> bool:
    return str(career.get("jobQuests",{}).get(str(id),{}).get("status","")).to_lower()=="completed"

func _armoury_unlocked() -> bool:
    if "armoury" in career.get("unlockFlags",[]): return true
    for q in jobs:
        if q.get("kind")=="class" and not q.get("qualificationOnly",false) and int(q.requiredLevel)==10 and _quest_finished(int(q.questId)): return true
    return false

func _enrolled(base: String) -> bool:
    for q in jobs:
        if q.get("baseJobId")==base and q.get("qualificationOnly",false) and not q.get("anyCombatClass",false) and not _job_status(q).is_empty(): return true
    return false

func _id(person: Dictionary) -> int:
    return _integer(person.get("baseId",person.get("id")))

func _same_npc(first: int,second: int) -> bool:
    return QUEST_RESIDENTS.get(first,first)==QUEST_RESIDENTS.get(second,second)

func _integer(value) -> int:
    return int(value) if value!=null else 0

func _reward_preview(id: int) -> void:
    var reward: Dictionary=rewards_by_quest.get(id,{})
    if reward.is_empty(): return
    var gil=int(reward.get("gil",0))
    if gil==0 and reward.fixed.is_empty() and reward.options.is_empty(): return
    var toggle=Style.button("查看任務報酬",Style.GOLD)
    toggle.name="QuestRewardPreview"
    toggle.toggle_mode=true
    body.add_child(toggle)
    var box=VBoxContainer.new()
    box.name="QuestRewardItems"
    box.hide()
    body.add_child(box)
    toggle.toggled.connect(func(open): box.visible=open; toggle.text="收合任務報酬" if open else "查看任務報酬")
    if gil>0: box.add_child(Style.label("金幣　%d"%gil,15,Style.GOLD))
    for group in ["fixed","options"]:
        if reward[group].is_empty(): continue
        box.add_child(Style.journal_section("固定獎勵" if group=="fixed" else "任選一項"))
        for grant in reward[group]:
            var item: Dictionary=reward_items.get(grant.itemKey,{})
            if item.is_empty(): continue
            var row=HBoxContainer.new()
            var texture=preload("GearRoom.gd").item_icon(item)
            if texture:
                var image=TextureRect.new()
                image.texture=texture
                image.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
                image.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_CENTERED
                image.custom_minimum_size=Vector2(28,28)
                row.add_child(image)
            row.add_child(Style.label("%s　×%d"%[item.name,grant.quantity],15,Style.TEXT))
            box.add_child(row)

func _line(text: String,font: int,color: Color=Style.TEXT) -> void:
    var item=Style.label(text,font,color)
    item.custom_minimum_size.x=405
    item.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
    body.add_child(item)

func _button(text: String,node_name: String,callback: Callable) -> void:
    var action=Style.button(text,Style.GOLD,true)
    action.name=node_name
    action.pressed.connect(callback)
    body.add_child(action)
