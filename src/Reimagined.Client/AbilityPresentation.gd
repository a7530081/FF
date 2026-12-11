extends RefCounted

var icons: Dictionary = {}
var textures: Dictionary = {}
var catalog: Dictionary = {}
const RESOURCE_TRAITS={"grantsUmbralHearts":"blm.umbral_hearts","grantsAstralSoul":"blm.astral_soul","grantsPolyglot":"blm.polyglot"}
const CATEGORIES = {"active":"主動技能","passive":"被動能力","evolution":"技能進化","innate":"職業能力","tactical":"戰術技能","limit":"極限技"}
const SPECIAL = {
    "caster.addle":"目標造成的物理傷害降低 5%，魔法傷害降低 10%。",
    "caster.sleep":"使目標與其周圍 5 公尺內的普通敵人睡眠，受到傷害時醒來。首領免疫。",
    "caster.lucid_dreaming":"每 3 秒恢復 550 MP，星極火期間停止恢復。",
    "caster.swiftcast":"下一次需要詠唱的魔法可立即施放。",
    "caster.surecast":"抵禦擊退與敵方攻擊造成的詠唱中斷。",
    "thm.transpose":"將目前的火／冰狀態切換為另一種屬性的一層。",
    "thm.aetherial_manipulation":"移動至指定隊友身邊，最遠 25 公尺。",
    "blm.between_lines":"返回自己展開的黑魔紋。",
    "blm.retrace":"將自己的黑魔紋重新部署到目前位置。",
    "blm.ice_shatter":"連續命中 3 次冰魔法使敵人脆化 15 秒；下一次基礎威力至少 300 的攻擊造成額外 50% 直接傷害。",
    "blm.storm_conduction":"命中自己的持續傷害目標時，向 8 公尺內最多 2 個同樣帶有持續傷害的敵人傳導 30% 傷害。",
    "blm.umbral_shelter":"每顆溢出的靈極心轉為最大生命 5% 的護盾，持續 10 秒，上限 30%。",
    "blm.mobile_weave":"成功施放瞬發魔法後，獲得 5 秒全速移動詠唱。",
    "blm.heart_economy":"消耗靈極心時有 20% 機率保留該顆心，仍享有本次節魔效果。",
    "blm.umbral_soul":"非戰鬥且處於冰狀態時，累積冰層數、靈極心並恢復魔力。"
}

func configure(project_root: String) -> void:
    for file in ["ability-icons.json","intermission-icons.json"]:
        var path = project_root + "/state/conversion-cache/ui/icons/" + file
        if not FileAccess.file_exists(path): continue
        var data = JSON.parse_string(FileAccess.get_file_as_string(path))
        if data is Dictionary:
            icons.merge(data.get("abilities",data),true)

func icon(id: String) -> Texture2D:
    if textures.has(id):
        return textures[id]
    var entry = icons.get(id,{})
    var path = entry.get("path",entry.get("png","")) if entry is Dictionary else str(entry)
    if not path.is_empty() and FileAccess.file_exists(path):
        var img = Image.load_from_file(path)
        if img != null:
            textures[id] = ImageTexture.create_from_image(img)
            return textures[id]
    return null

func describe(ability: Dictionary,current_rank: int,permanent_level: int=0,preview_upgrade: bool=true) -> String:
    var g = ability.get("gameplay",{})
    var lines: Array[String] = []
    if SPECIAL.has(ability.id):
        lines.append(SPECIAL[ability.id])
    if g.has("potency"):
        var base = int(g.potency)
        var increment = int(g.get("potencyPerRank",0))
        var current = base + increment*maxi(current_rank-1,0)
        var target = "範圍" if g.get("radiusMeters",0) > 0 else "單體"
        if preview_upgrade and increment!=0 and current_rank>0 and current_rank<int(ability.get("maxRank",1)):
            lines.append("%s基礎威力 %d → %d" % [target,current,current+increment])
        else:
            lines.append("%s基礎威力 %d" % [target,current])
        if g.has("secondaryTargetMultiplier"):
            lines.append("主目標周圍 %d 公尺內的其他敵人承受 %d%% 威力" % [g.radiusMeters,roundi(g.secondaryTargetMultiplier*100)])
    if g.has("dotPotency"):
        lines.append("持續傷害威力 %d，持續 %d 秒" % [g.dotPotency,g.get("dotSeconds",0)])
    if g.has("hawksEyeChance"):
        lines.append("有 %d%% 機率獲得鷹眼，持續 %d 秒" % [roundi(g.hawksEyeChance*100),g.hawksEyeSeconds])
    if g.get("requiresHawksEye",false): lines.append("消耗鷹眼施放")
    if g.has("outgoingDamageMultiplier"):
        lines.append("造成的傷害提高 %d%%，持續 %d 秒" % [roundi((g.outgoingDamageMultiplier-1)*100),g.durationSeconds])
    if g.get("areaCenteredOnCaster",false):
        lines.append("自身周圍 %d 公尺，提升仇恨" % g.radiusMeters)
    elif g.get("weaponskill",false) and g.has("rangeMeters"):
        lines.append("射程 %d 公尺" % g.rangeMeters)
    if g.get("cleanseOrWard",false):
        lines.append("解除自己或 %d 公尺內一名隊員身上的一項可解除弱化效果。"%g.rangeMeters)
        lines.append("若無可解除效果，%d 秒內抵擋下一項可解除的弱化效果。"%g.durationSeconds)
    if g.has("healPotency"):
        lines.append("恢復自己或一名隊友的生命，治療威力 %d" % g.healPotency)
    if g.has("comboPotency"):
        var previous: String=str(g.get("comboAfter",""))
        lines.append("接續%s時，連擊威力 %d" % [catalog.get(previous,{}).get("name",previous),g.comboPotency])
        if g.has("comboHeal"):
            lines.append("連擊命中時恢復自身 %d HP" % g.comboHeal)
    if g.has("enmityMultiplier"):
        lines.append("造成 %d 倍仇恨" % g.enmityMultiplier)
    if g.has("stanceEnmityMultiplier"):
        lines.append("啟用時，攻擊造成 %d 倍仇恨" % g.stanceEnmityMultiplier)
    if g.has("damageReduction"):
        lines.append("受到傷害降低 %d%%，持續 %d 秒" % [roundi(g.damageReduction*100),g.durationSeconds])
    if g.has("mitigationDurationMultiplier"):
        lines.append("減傷持續時間延長 %d%%" % roundi((g.mitigationDurationMultiplier-1)*100))
    if g.has("castTimeMultiplier"):
        lines.append("詠唱時間縮短 %d%%" % roundi((1-g.castTimeMultiplier)*100))
    if g.has("manaCostMultiplier"):
        lines.append("魔力消耗降低 %d%%" % roundi((1-g.manaCostMultiplier)*100))
    if g.has("potencyMultiplier"):
        var schools = {"ice":"冰魔法","earth":"土魔法","wind":"風魔法","physical":"物理攻擊"}
        lines.append("%s威力提升 %d%%" % [schools.get(g.get("elementFilter",""),"魔法"),roundi((g.potencyMultiplier-1)*100)])
    if g.has("stationaryFirePotencyMultiplier"):
        lines.append("站定完成詠唱時，火魔法威力提升 %d%%" % roundi((g.stationaryFirePotencyMultiplier-1)*100))
    if g.has("barrierFraction"):
        lines.append("產生最大生命 %d%% 的護盾，持續 %d 秒" % [roundi(g.barrierFraction*100),g.get("durationSeconds",0)])
    if g.has("instantSpellCharges"):
        lines.append("接下來 %d 次有詠唱時間的魔法變為瞬發" % g.instantSpellCharges)
    if g.has("restoreManaFraction"):
        lines.append("恢復最大魔力 %d%%" % roundi(g.restoreManaFraction*100))
    for field in ["grantsAstralFire","grantsUmbralIce","grantsUmbralHearts","grantsAstralSoul","grantsPolyglot"]:
        if g.has(field):
            var names = {"grantsAstralFire":"火層數","grantsUmbralIce":"冰層數","grantsUmbralHearts":"靈極心","grantsAstralSoul":"星極魂","grantsPolyglot":"通曉"}
            var resource_text="獲得 %d %s" % [g[field],names[field]]
            var unlock=int(catalog.get(RESOURCE_TRAITS.get(field,""),{}).get("minPermanentLevel",0))
            lines.append("職業等級 %d 起%s" % [unlock,resource_text] if permanent_level<unlock else resource_text)
    if g.has("polyglotCost"):
        lines.append("消耗 %d 層通曉" % g.polyglotCost)
    if g.has("astralSoulCost"):
        lines.append("消耗 %d 星極魂" % g.astralSoulCost)
    if g.get("requiresAstralFire",false):
        lines.append("需要火狀態")
    if g.get("requiresUmbralIce",false):
        lines.append("需要冰狀態")
    if g.get("requiresThunderhead",false):
        lines.append("需要雲砧，進入或切換火冰狀態時取得")
    if g.get("requiresParadoxMarker",false):
        lines.append("消耗悖論標記，冰狀態下不消耗魔力，火狀態下基礎消耗 1600 MP")
    if g.get("manaCostMode","") == "all":
        lines.append("消耗剩餘魔力，至少需 %d MP" % g.get("minimumMana",0))
        if g.has("allHeartsManaCostPercent"):
            var heart_level=int(catalog.get("blm.umbral_hearts",{}).get("minPermanentLevel",0))
            var heart_rule="持有靈極心時消耗全部靈極心，改為使用剩餘魔力的 %d%%" % g.allHeartsManaCostPercent
            lines.append("職業等級 %d 起，%s" % [heart_level,heart_rule] if permanent_level<heart_level else heart_rule)
    elif g.has("manaCost"):
        lines.append("基礎消耗 %d MP" % g.manaCost)
    if g.has("castSeconds") and not g.get("weaponskill",false):
        var trait_level=int(g.get("instantAtPermanentLevel",0))
        var instant=g.castSeconds==0 or (trait_level>0 and permanent_level>=trait_level)
        lines.append("瞬發" if instant else "基礎詠唱 %.1f 秒" % g.castSeconds)
        if trait_level>0 and not instant:
            lines.append("職業等級 %d 起改為瞬發" % g.instantAtPermanentLevel)
    var applicable_level=maxi(permanent_level,int(ability.get("minPermanentLevel",0)))
    if g.get("manualIntervention",false) and g.has("durationSeconds"):
        lines.append("持續 %s 秒" % seconds_at_level(g,"durationSeconds","durationByPermanentLevel",applicable_level))
    if g.has("cooldownSeconds"):
        lines.append("冷卻 %s 秒" % seconds_at_level(g,"cooldownSeconds","cooldownByPermanentLevel",applicable_level))
    return "\n".join(lines)

func seconds_at_level(rules: Dictionary, base_key: String, levels_key: String, level: int) -> String:
    var seconds=float(rules[base_key])
    var thresholds: Dictionary=rules.get(levels_key,{})
    var selected_level=-1
    for key in thresholds:
        var threshold=int(key)
        if threshold<=level and threshold>selected_level:
            selected_level=threshold
            seconds=float(thresholds[key])
    return str(seconds).trim_suffix(".0")

func build_effect(ability: Dictionary,owned: Dictionary,catalog: Dictionary) -> String:
    var replaced: Array = ability.get("replaces",[])
    if not replaced.is_empty():
        var names: Array[String] = []
        for id in replaced:
            if owned.has(id): names.append(str(catalog.get(id,{}).get("name",id)))
        if not names.is_empty(): return "進化後取代　" + "、".join(names)
    var rules: Dictionary = ability.get("gameplay",{})
    if rules.has("comboAfter") and owned.has(rules.comboAfter):
        return "自動連擊　%s → %s" % [catalog.get(rules.comboAfter,{}).get("name",rules.comboAfter),ability.name]
    if ability.get("category") != "passive": return ""
    var affected: Array[String] = []
    for id in owned:
        var learned: Dictionary = catalog.get(id,{})
        var effect: Dictionary = learned.get("gameplay",{})
        var element = str(effect.get("element",""))
        if element.is_empty():
            for key in ["fire","ice","thunder"]:
                if key in learned.get("tags",[]): element = key
        var applies = (rules.has("castTimeMultiplier") and effect.get("castSeconds",0)>0
            or rules.has("manaCostMultiplier") and effect.get("manaCost",0)>0
            or rules.has("potencyMultiplier") and effect.get("potency",0)>0 and rules.get("elementFilter",element)==element
            or rules.has("stationaryFirePotencyMultiplier") and element=="fire" and effect.get("potency",0)>0
            or rules.has("mitigationDurationMultiplier") and effect.has("damageReduction"))
        if applies: affected.append(str(learned.name))
    if affected.is_empty(): return ""
    var others = " 等 %d 項" % affected.size() if affected.size()>3 else ""
    return "本局受益技能　" + "、".join(affected.slice(0,3)) + others

func color(ability: Dictionary) -> Color:
    var element = ability.get("gameplay",{}).get("element","")
    if element == "fire" or "fire" in ability.get("tags",[]): return Color("eea16f")
    if element == "ice" or "ice" in ability.get("tags",[]): return Color("86d5f3")
    if element == "thunder" or "thunder" in ability.get("tags",[]): return Color("c5a1eb")
    if element == "earth": return Color("deb583")
    if element == "physical": return Color("aabfd7")
    if element == "wind" or ability.get("gameplay",{}).has("healPotency"): return Color("96d8ad")
    return Color("ddc88d")
