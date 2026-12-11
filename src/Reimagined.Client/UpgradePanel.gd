extends PanelContainer

signal command_requested(kind: String,args: Dictionary)
signal auto_pick_toggled(enabled: bool)

# No-chore choices (docs/run-system-v31.md, "免雜務預設"): with the career's automatic choice on (the default) the
# drawer is a compact strip with a countdown. When it ends the client sends `resolve-choices` once and the
# recommended build takes the choice; keys 1-3 (or a click) take that option at once; "展開詳細" opens the cards
# and pauses the countdown. The compact strip never blocks movement, jumping or targeting.
const COUNTDOWN_SECONDS := 8.0
const RESOLVE_RETRY_SECONDS := 3.0
const Style = preload("BattleUiStyle.gd")
var auto_pick := true
var started_ms: Dictionary = {}       # offer id -> local time its countdown began
var paused := false
var resolve_sent: Dictionary = {}     # offer id -> [attempts, last attempt ms]
var countdown_label: Label
var countdown_bar: ProgressBar
var quick_row: HBoxContainer
var option_ids: Array = []
var option_replacement: Array = []
var presentation: RefCounted
var catalog: Dictionary = {}
var signature = ""
var content = VBoxContainer.new()
var collapsed = false
var reroll_button: Button
var offer_scroll: ScrollContainer
var cards_height := 0.0
var art: Dictionary = {}
const INK = Color("30251f")
const CAPTION = Color("55483e")
const BRONZE = Color("68431a")

func _ready() -> void:
    position = Vector2(944,38)
    var folder = ProjectSettings.globalize_path("res://../../state/conversion-cache/ui/upgrade")
    for part in ["paper","charcoal","evolution-frame","divider"]:
        var path = folder.path_join(part+".png")
        if FileAccess.file_exists(path):
            var bitmap = Image.load_from_file(path)
            if bitmap != null: art[part] = ImageTexture.create_from_image(bitmap)
    custom_minimum_size.x = 466
    var style = Style.panel(Color(0.042,0.069,0.114,0.98),Color("655945"),12,16)
    style.shadow_color = Color(0,0,0,0.44)
    style.shadow_size = 11
    style.shadow_offset = Vector2(0,5)
    add_theme_stylebox_override("panel",style)
    if art.has("charcoal"):
        var cover = StyleBoxTexture.new()
        cover.texture = art.charcoal
        cover.modulate_color = Color("8c969f")
        for edge in [SIDE_LEFT,SIDE_RIGHT,SIDE_TOP,SIDE_BOTTOM]:
            cover.set_texture_margin(edge,16)
            cover.set_content_margin(edge,16)
        add_theme_stylebox_override("panel",cover)
    content.add_theme_constant_override("separation",10)
    add_child(content)
    hide()

func set_offer(run) -> void:
    var offer = run.get("offers") if run is Dictionary else null
    var next_id = str(offer.get("id","")) if offer is Dictionary else ""
    if next_id == signature:
        if run is Dictionary and is_instance_valid(reroll_button):
            _refresh_rerolls(int(run.get("rerollsRemaining",0)),bool(offer.get("hasRerollAlternatives",true)))
        return
    signature = next_id
    reroll_button = null
    offer_scroll = null
    for child in content.get_children():
        content.remove_child(child)
        child.queue_free()
    visible = not signature.is_empty()
    if not visible: return
    collapsed = auto_pick
    paused = false
    option_ids = []
    option_replacement = []
    countdown_label = null
    countdown_bar = null
    quick_row = null
    if not started_ms.has(signature): started_ms[signature] = Time.get_ticks_msec()
    custom_minimum_size.x = 340 if auto_pick else 466

    var header = HBoxContainer.new()
    var title = Style.label("選擇能力",26)
    title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    header.add_child(title)
    header.add_child(Style.chip("局內 Lv.%d" % run.get("level",1),Style.GOLD))
    content.add_child(header)
    var note = Style.label("選 1 項加入本局構築",15,Style.MUTED)
    content.add_child(note)
    note.visible = not collapsed
    if auto_pick:
        countdown_label = Style.label("",15,Style.GOLD)
        countdown_label.name = "ChoiceCountdown"
        countdown_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
        countdown_label.custom_minimum_size.x = 300
        content.add_child(countdown_label)
        countdown_bar = ProgressBar.new()
        countdown_bar.name = "ChoiceCountdownBar"
        countdown_bar.show_percentage = false
        countdown_bar.max_value = COUNTDOWN_SECONDS
        countdown_bar.custom_minimum_size = Vector2(0,6)
        countdown_bar.add_theme_stylebox_override("background",Style.panel(Color("233049"),Color.TRANSPARENT,3))
        countdown_bar.add_theme_stylebox_override("fill",Style.panel(Style.GOLD,Color.TRANSPARENT,3))
        content.add_child(countdown_bar)
        quick_row = HBoxContainer.new()
        quick_row.name = "QuickChoices"
        quick_row.add_theme_constant_override("separation",5)
        content.add_child(quick_row)
        var quick_offer: Array = offer.get("options",[])
        for index in range(quick_offer.size()):
            var quick: Dictionary = quick_offer[index]
            var quick_id = str(quick.abilityId)
            var quick_ability = catalog.get(quick_id,{"id":quick_id,"name":quick_id})
            var quick_needs_slot = bool(quick.get("replacementRequired",false))
            var key_button = Style.button("%d　%s" % [index+1,str(quick_ability.get("name",quick_id))],presentation.color(quick_ability))
            key_button.name = "QuickChoice%d" % (index+1)
            key_button.icon = presentation.icon(quick_id)
            key_button.add_theme_constant_override("icon_max_width",22)
            key_button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
            key_button.clip_text = true
            key_button.disabled = quick_needs_slot
            key_button.tooltip_text = "按 %d 或點選立即取得" % (index+1) if not quick_needs_slot else "需要騰出欄位：展開詳細後選擇要取代的能力"
            var quick_offer_id = signature
            key_button.pressed.connect(func(): _quick_select(quick_offer_id,quick_id))
            quick_row.add_child(key_button)
            option_ids.append(quick_id)
            option_replacement.append(quick_needs_slot)
        _update_countdown()
    if art.has("divider"):
        var rule = TextureRect.new()
        rule.texture = art.divider
        rule.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
        rule.custom_minimum_size.y = 3
        rule.mouse_filter = Control.MOUSE_FILTER_IGNORE
        content.add_child(rule)

    var scroll = ScrollContainer.new()
    offer_scroll = scroll
    scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
    scroll.follow_focus = true
    scroll.visible = not collapsed
    content.add_child(scroll)
    var cards = VBoxContainer.new()
    cards.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    cards.add_theme_constant_override("separation",9)
    scroll.add_child(cards)
    var options: Array = offer.get("options",[])
    for option in options:
        _card(cards,option,run,signature)
    # Let longer descriptions and replacement choices scroll inside the drawer.
    cards_height = cards.get_combined_minimum_size().y
    reserve_intermission_space(false)

    var footer = HBoxContainer.new()
    footer.add_theme_constant_override("separation",8)
    content.add_child(footer)
    var offer_id = signature
    reroll_button = Style.button("",Style.GOLD)
    _refresh_rerolls(int(run.get("rerollsRemaining",0)),bool(offer.get("hasRerollAlternatives",true)))
    reroll_button.pressed.connect(func(): command_requested.emit("reroll",{"offerId":offer_id}))
    footer.add_child(reroll_button)
    var fold = Style.button("展開詳細" if collapsed else "收起選單",Style.MUTED)
    fold.name = "FoldChoices"
    fold.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    fold.pressed.connect(func():
        collapsed = not collapsed
        scroll.visible = not collapsed
        note.visible = not collapsed
        if quick_row != null: quick_row.visible = collapsed
        # Reading the cards pauses the countdown; folding the drawer again resumes the automatic choice.
        if auto_pick:
            paused = not collapsed
            if not paused: started_ms[signature] = Time.get_ticks_msec()
        fold.text = ("展開詳細" if auto_pick else "展開選擇") if collapsed else "收起選單"
        _update_countdown()
        reset_size())
    footer.add_child(fold)
    var auto_toggle = Style.button("自動選擇 · 開" if auto_pick else "自動選擇 · 關",Style.GOLD if auto_pick else Style.MUTED)
    auto_toggle.name = "AutoPickToggle"
    auto_toggle.tooltip_text = "開啟時倒數結束後由推薦構築代選" if auto_pick else "關閉時需要自己選擇"
    auto_toggle.pressed.connect(func(): auto_pick_toggled.emit(not auto_pick))
    footer.add_child(auto_toggle)
    reset_size()

# Career setting (state.character.career.autoPickEnabled). A change rebuilds the open drawer in the other layout.
func set_auto_pick(enabled: bool) -> void:
    if enabled == auto_pick: return
    auto_pick = enabled
    var offer_open = not signature.is_empty()
    if offer_open: signature = ""

# The compact strip leaves movement, jumping and targeting alone; the open cards (and a manual-choice drawer) block them.
func blocks_play() -> bool:
    return visible and not collapsed

func _quick_select(offer_id: String,ability_id: String) -> void:
    if offer_id != signature: return
    command_requested.emit("select",{"offerId":offer_id,"abilityId":ability_id})

func _update_countdown() -> void:
    if countdown_label == null or not is_instance_valid(countdown_label): return
    if paused or not collapsed:
        countdown_label.text = "已暫停自動選擇　請自行選擇"
        countdown_bar.value = 0
        return
    var left = maxf(0.0,COUNTDOWN_SECONDS-(Time.get_ticks_msec()-int(started_ms.get(signature,Time.get_ticks_msec())))/1000.0)
    countdown_bar.value = left
    countdown_label.text = "%d 秒後由推薦構築代選　按 1・2・3 改選" % ceili(left) if left > 0.0 else "推薦構築代選中…"

func _process(_delta: float) -> void:
    if not visible or signature.is_empty() or not auto_pick: return
    _update_countdown()
    if paused or not collapsed: return
    if Time.get_ticks_msec()-int(started_ms.get(signature,Time.get_ticks_msec())) < int(COUNTDOWN_SECONDS*1000): return
    # One resolve-choices per offer; a lost or refused reply is retried a few seconds later, at most three times.
    var sent: Array = resolve_sent.get(signature,[0,-100000])
    if int(sent[0]) >= 3 or Time.get_ticks_msec()-int(sent[1]) < int(RESOLVE_RETRY_SECONDS*1000): return
    resolve_sent[signature] = [int(sent[0])+1,Time.get_ticks_msec()]
    command_requested.emit("resolve-choices",{"includeNewest":true})

func _unhandled_input(event: InputEvent) -> void:
    if not visible or not auto_pick or not collapsed or signature.is_empty(): return
    if not (event is InputEventKey) or not event.pressed or event.echo: return
    var index: int = int(event.physical_keycode)-int(KEY_1)
    if index < 0 or index >= option_ids.size() or option_replacement[index]: return
    if get_viewport().gui_get_focus_owner() is LineEdit: return
    _quick_select(signature,str(option_ids[index]))
    get_viewport().set_input_as_handled()

func _refresh_rerolls(count: int,has_alternatives: bool) -> void:
    reroll_button.text = "重抽 · 剩 %d 次" % count
    reroll_button.disabled = count <= 0 or not has_alternatives
    reroll_button.tooltip_text = "優先抽出本次選單以外的能力" if has_alternatives else "目前可選的能力已全部列出"

func reserve_intermission_space(reserve: bool) -> void:
    if not is_instance_valid(offer_scroll): return
    var height = minf(520.0 if reserve else 595.0,cards_height)
    if not is_equal_approx(offer_scroll.custom_minimum_size.y,height):
        offer_scroll.custom_minimum_size.y = height
        reset_size()

func _card(parent: Node, option: Dictionary, run: Dictionary, offer_id: String) -> void:
    var id = str(option.abilityId)
    var ability = catalog.get(id,{"id":id,"name":id})
    var rank = int(run.get("abilities",{}).get(id,0))
    var accent: Color = presentation.color(ability)
    var frame = PanelContainer.new()
    frame.add_theme_stylebox_override("panel",_card_stock())
    parent.add_child(frame)
    var body = VBoxContainer.new()
    body.add_theme_constant_override("separation",6)
    frame.add_child(body)

    var heading = HBoxContainer.new()
    heading.add_theme_constant_override("separation",10)
    body.add_child(heading)
    var name_text = str(ability.get("name",id))
    var evolves = not ability.get("replaces",[]).is_empty()
    var illustration = Style.icon(presentation.icon(id),54,accent,name_text.left(1))
    heading.add_child(illustration)
    if evolves and art.has("evolution-frame"):
        var engraving = NinePatchRect.new()
        engraving.texture = art["evolution-frame"]
        for edge in [SIDE_LEFT,SIDE_RIGHT,SIDE_TOP,SIDE_BOTTOM]: engraving.set_patch_margin(edge,12)
        engraving.mouse_filter = Control.MOUSE_FILTER_IGNORE
        illustration.add_child(engraving)
    var identity = VBoxContainer.new()
    identity.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    identity.alignment = BoxContainer.ALIGNMENT_CENTER
    heading.add_child(identity)
    identity.add_child(Style.label(name_text,21,INK))
    identity.add_child(Style.label(str(presentation.CATEGORIES.get(ability.get("category",""),"能力")),13,CAPTION))
    var replacement_required = bool(option.get("replacementRequired",false))
    var rank_label = "Lv.%d → %d" % [rank,rank+1] if rank > 0 else "技能進化" if evolves else "需騰出欄位" if replacement_required else "新能力"
    var rank_tag = Style.label(rank_label,14,BRONZE)
    rank_tag.size_flags_vertical = Control.SIZE_SHRINK_CENTER
    heading.add_child(rank_tag)

    var description = presentation.describe(ability,rank,int(run.get("permanentLevelAtEntry",0)))
    var lines: PackedStringArray = description.split("\n",false)
    if not lines.is_empty():
        var effect = Style.label(lines[0],17,INK)
        effect.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
        effect.custom_minimum_size.x = 395
        body.add_child(effect)
        if lines.size() > 1:
            var details = Style.label("　·　".join(lines.slice(1)),14,CAPTION)
            details.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
            details.custom_minimum_size.x = 395
            body.add_child(details)

    var context: String = presentation.build_effect(ability,run.get("abilities",{}),catalog)
    if not context.is_empty():
        var relation = Style.label(context,14,BRONZE)
        relation.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
        relation.custom_minimum_size.x = 395
        body.add_child(relation)

    var replacement: OptionButton
    if replacement_required:
        replacement = OptionButton.new()
        replacement.custom_minimum_size.y = 32
        for old in option.get("replaceableAbilityIds",[]):
            replacement.add_item("取代 " + str(catalog.get(old,{}).get("name",old)))
            replacement.set_item_metadata(replacement.item_count-1,old)
        body.add_child(replacement)
    var actions = HBoxContainer.new()
    actions.add_theme_constant_override("separation",7)
    body.add_child(actions)
    var action = "進化能力" if evolves else "替換能力" if replacement_required else "升階" if rank > 0 else "取得能力"
    var select = Style.button(action,accent,true)
    select.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    select.disabled = replacement_required and replacement.item_count == 0
    select.pressed.connect(func():
        var args = {"offerId":offer_id,"abilityId":id}
        if replacement_required: args.replacementAbilityId = replacement.get_item_metadata(replacement.selected)
        command_requested.emit("select",args))
    actions.add_child(select)
    var remain = int(run.get("exclusionsRemaining",0))
    var exclude = Style.button("排除 · %d" % remain,Style.MUTED)
    exclude.disabled = remain <= 0 or rank > 0
    exclude.tooltip_text = "已取得的能力無法排除" if rank > 0 else "本局不再抽到這項能力"
    exclude.pressed.connect(func(): command_requested.emit("exclude",{"offerId":offer_id,"abilityId":id}))
    actions.add_child(exclude)

func _card_stock() -> StyleBox:
    if not art.has("paper"): return Style.panel(Color("e6dac3"),Color("88775c"),5,10)
    var stock = StyleBoxTexture.new()
    stock.texture = art.paper
    for edge in [SIDE_LEFT,SIDE_RIGHT,SIDE_TOP,SIDE_BOTTOM]:
        stock.set_texture_margin(edge,16)
        stock.set_content_margin(edge,11)
    return stock
