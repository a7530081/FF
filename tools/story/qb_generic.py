"""Generic quest-battle adaptation (rule qb-adapt-v1) for battles that have no hand-curated entry in build_quest_battles.py.

Input: one row of data/story/msq/quest-battle-survey.json (QuestBattle params resolved to Level rows) plus the quest data and
installed TC sheets. Output: one battle entry of data/story/msq/quest-battle-adaptations.json (same schema as the three hand-curated
battles) or an `unresolved` record that names what is missing. Nothing is invented:

- enemies are exactly the INIT_POP_* params whose Level row is a BNpc (Type 9) of the battle's own TerritoryType; INIT_NOTAR_* (not
  targetable), WARP_*, LOC_* and every other param are listed under notUsed;
- waves come from the param names only (see wave_key); a boss param joins the last wave of its phase; no timing from source;
- names: a BNpcName row is bound only by the duty's own objective text (exact row text; the 推定 rule of the earlier battles). The boss
  param takes it; so does a battle whose enemies share one BNpcBase. Every other placement shows the TC row 750 「？？？？」 (the
  client's own unknown-name row) with nameStatus "unnamed-row-750"; there is no BNpcBase -> BNpcName link in local data
  (docs/main-scenario.md section 10; the baked LGB layers hold no BattleNPC with these instance ids, see the survey's lgbLayerHits);
- allies: INIT_P_POP_* (not NOTAR), named only when the BNpcBase identity equals a known party NPC base, else row 750.
"""
import json
import math
import re
from pathlib import Path

PLACEHOLDER_ROW = 750
THANCRED_BASE = 883  # QB37 INIT_P_POP_01 (the party NPC 桑克瑞德 of the first adapted battle)
THANCRED_NAME_ROWS = [713, 9348, 11424, 12808]
ALLY_CAP = 6
ORD = re.compile(r"^(\d+)(ST|ND|RD|TH)$")
BOSS_WORDS = {"BOSS", "TOP"}
LABEL = ("改編 (adapted): placements, models and objective text from local data; waves, start point, timer (none), AI and "
         "lose/retry rule are not from source")


def parts_of(param):
    """Tokens of INIT_POP_<body>: ('n', value, is_ordinal) for numbers (a single letter A/B counts as a group number), ('a', word) otherwise."""
    out = []
    for t in param.split("_")[2:]:
        for piece in re.findall(r"[A-Z]+|\d+", t):
            if piece.isdigit():
                out.append(("n", int(piece), False))
            elif ORD.match(t) and piece in ("ST", "ND", "RD", "TH"):
                continue
            elif len(piece) == 1:
                out.append(("n", ord(piece) - 64, False))
            else:
                out.append(("a", piece, False))
    # mark ordinal tokens (1ST, 2ND ...) by re-reading: they are the first token when it matches
    first = param.split("_")[2:3]
    if first and ORD.match(first[0]) and out and out[0][0] == "n":
        out[0] = ("n", out[0][1], True)
    return out


def wave_key(param):
    """(key, is_boss, has_member_index): key = phase/group numbers of the param name, without the trailing member index."""
    parts = parts_of(param)
    nums = [p[1] for p in parts if p[0] == "n"]
    words = {p[1] for p in parts if p[0] == "a"}
    last_numeric = bool(parts) and parts[-1][0] == "n"
    boss = bool(words & BOSS_WORDS) or any(w.startswith("BOSS") for w in words)
    if last_numeric and len(nums) >= 2:
        return tuple(nums[:-1]), boss, True
    if last_numeric:
        return (), boss, True
    return tuple(nums), boss, False


def objective_noun(text):
    t = (text or "").strip().rstrip("！!。")
    for pre in ("打倒", "殲滅", "擊敗"):
        if t.startswith(pre):
            t = t[len(pre):]
            break
    t = t.strip("「」")
    variants = [t]
    for suf in ("一夥", "們", "一行"):
        if t.endswith(suf) and len(t) > len(suf):
            variants.append(t[:-len(suf)])
    return variants


def is_defeat_text(text):
    return any(w in (text or "") for w in ("打倒", "殲滅", "擊敗"))


def build(row, ctx, quest, scenes, text):
    """Return (entry, None) or (None, reason)."""
    qid, qb, terr = row["questId"], row["questBattleId"], row["territoryTypeId"]
    pl = row["placements"]
    enemies_in = [e for e in pl["enemy"] if e["resolved"]]
    if not enemies_in:
        return None, "no INIT_POP* placement tied to a BNpc Level row of its own territory"
    todos = quest["objectives"]["todos"]
    result = next((t for t in todos if any(x.get("id") == 5020000 for x in t["targets"])), None)
    if result is None:
        special = sorted({x["id"] for t in todos for x in t["targets"] if x.get("kind") == "special"})
        areas = [t["index"] for t in todos if any(x.get("role") == "area-target" for x in t["targets"])]
        inst = quest["content"].get("instanceContent") or []
        why = ["the quest has no content-result ToDo (listener 5020000): no ToDo of the step machine completes with this duty"]
        if 5010000 in special:
            why.append("listener 5010000 (duty or battle entry) with InstanceContent %s: the quest names an instance duty too, not representable here" %
                       ", ".join("%s %s" % (i["instanceContentId"], i["name"]) for i in inst))
        if areas:
            why.append("ToDo(s) %s are area-target steps (Level type 51): the data does not say they start the duty" % areas)
        if not special and not areas:
            why.append("its ToDos are talk/interact/report steps only: the duty is entered inside a conversation scene and the quest completes by talk")
        return None, "; ".join(why)
    yes_no = next((s for s in scenes["scenes"] if any(st.get("method") == "YesNoQuestBattle" for st in s["steps"])), None)
    if yes_no is None:
        return None, "no YesNoQuestBattle scene in the decoded quest Lua"
    obj_texts = [v for k, v in sorted(row["objectiveTexts"].items()) if k.startswith("QIB_TODO")]
    win_text = obj_texts[-1] if obj_texts else None
    if win_text is None:
        win_text = "打倒所有敵人"
        text_basis = ("adapted label: the quest text has no QIB_TODO objective for this duty (the result ToDo reads 「%s」, a report step, not a duty "
                      "objective); the label is not TC text" % (result.get("text") or ""))
    else:
        text_basis = "the duty's own objective text (QIB_TODO)"
    if obj_texts and not is_defeat_text(win_text):
        return None, "the last in-duty objective is not a defeat objective (「%s」); win condition not representable as 'enemies fall'" % win_text
    if not obj_texts:
        pass  # win by the placements; named by position only
    # launch: the ToDo before the result ToDo. NPC target: talk (YesNo scene); else the result ToDo's own area marker; else the EObj of the previous ToDo.
    prev = todos[result["index"] - 1] if result["index"] > 0 else None
    if prev is not None and any(x.get("kind") == "ENpcResident" for x in prev["targets"]) and prev.get("levelDetails"):
        launch_kind, launch_index = "npc", prev["index"]
    elif result.get("levelDetails"):
        launch_kind, launch_index = "area", prev["index"] if prev else result["index"]
    elif prev is not None and any(x.get("kind") == "EObj" for x in prev["targets"]) and prev.get("levelDetails"):
        launch_kind, launch_index = "eobj", prev["index"]
    else:
        return None, "no launch point: the ToDo before the result has no NPC or object target with a Level row and the result ToDo has no Level row"

    # ---- enemies, waves
    keyed = [(e,) + wave_key(e["param"]) for e in enemies_in]
    base_keys = sorted({k for e, k, boss, member in keyed if not boss and k})
    assign = {}
    for e, k, boss, member in keyed:
        if not boss:
            assign[e["param"]] = k if k else ((base_keys[0] if member else base_keys[-1]) if base_keys else ())
    for e, k, boss, member in keyed:
        if boss:
            sib = [w for w in base_keys if k and len(w) > len(k) and w[:len(k)] == k]
            assign[e["param"]] = (sib[-1] if sib else k) if k else (base_keys[-1] if base_keys else ())
    final_keys = sorted(set(assign.values()))
    wave_of_param = {p: final_keys.index(kk) + 1 for p, kk in assign.items()}
    phase_of_wave = {i + 1: (kk[0] if kk else 0) for i, kk in enumerate(final_keys)}
    phases = sorted(set(phase_of_wave.values()))

    # ---- names
    names, bases = ctx["names"], ctx["bases"]
    noun_variants = []
    for t in obj_texts or [win_text]:
        noun_variants.append(objective_noun(t))
    distinct_bases = {e["bNpcBaseId"] for e in enemies_in}
    single_kind = len(distinct_bases) == 1

    def exact_rows(vs):
        for v in vs:
            rows = sorted(i for i, r in names.rows.items() if r.get("Column0") == v and v)
            if rows:
                return rows, v
        return [], None

    enemies = []
    for e, k, boss, member in keyed:
        p = e["param"]
        w = wave_of_param[p]
        k = assign[p]
        phase_index = max(0, min(len(noun_variants) - 1, (k[0] - 1) if k else 0)) if len(noun_variants) > 1 else 0
        rows, noun = exact_rows(noun_variants[phase_index]) if (boss or single_kind) and obj_texts else ([], None)
        if rows:
            if len(rows) == 1:
                name_id, status = rows[0], "presumed"
                basis = "presumed: the only BNpcName row whose text equals the duty's own objective text 「%s」 (%s)" % (obj_texts[phase_index if phase_index < len(obj_texts) else -1], noun)
            else:
                name_id, status = rows[0], "presumed-row-ambiguous"
                basis = ("presumed: rows %s all read 「%s」, the duty's objective text; displayed text is the same for every row, row not determined "
                         "(lowest id carried)" % ("/".join(map(str, rows)), noun))
            display = noun
            if boss:
                basis += "; applied to the boss placement"
            else:
                basis += "; applied because every placement shares BNpcBase %d" % e["bNpcBaseId"]
        else:
            name_id, display, status = PLACEHOLDER_ROW, names.rows[PLACEHOLDER_ROW]["Column0"], "unnamed-row-750"
            basis = ("名稱未確認: no BNpcName row is tied to BNpcBase %d (no base->name link in local data; no objective-text row for this "
                     "placement); shown as the TC row %d 「%s」" % (e["bNpcBaseId"], PLACEHOLDER_ROW, display))
        b = bases.rows[e["bNpcBaseId"]]
        enemies.append({"param": p, "levelId": e["levelId"], "bNpcBaseId": e["bNpcBaseId"], "bNpcNameId": name_id, "displayName": display,
                        "nameStatus": status, "nameBasis": basis, "wave": w, "boss": boss, "position": e["position"], "yaw": e["yaw"],
                        "modelChara": b["Column3"], "scale": b["Column0"], "bnpcCustomize": b["Column4"], "npcEquip": b["Column5"],
                        "placementBasis": "local-sheet: QuestBattle %d %s -> Level %d (Type 9, Object = BNpcBase)" % (qb, p, e["levelId"])})
    enemies.sort(key=lambda x: (x["wave"], x["param"]))
    wave_list = []
    for w in sorted({x["wave"] for x in enemies}):
        ks = sorted({wave_key(x["param"])[0] for x in enemies if x["wave"] == w and not x["boss"]})
        wave_list.append({"wave": w, "trigger": "battle-start" if w == 1 else "previous-wave-defeated",
                          "members": [x["param"] for x in enemies if x["wave"] == w],
                          "basis": "param-name group %s (phase/group numbers of INIT_POP_*; a BOSS param joins the last wave of its phase)" %
                                   ("/".join("-".join(map(str, kk)) or "ungrouped" for kk in ks) or "boss only")})

    # ---- win
    last_wave = wave_list[-1]["wave"]
    boss_enemies = [x for x in enemies if x["boss"]]
    if boss_enemies and any(x["wave"] == last_wave for x in boss_enemies):
        win_params = [x["param"] for x in boss_enemies if x["wave"] == last_wave]
        win_basis = "the boss placement falls (the objective text names the target); it joins the last wave"
    elif len(phases) > 1:
        final_phase = phases[-1]
        win_params = [x["param"] for x in enemies if phase_of_wave[x["wave"]] == final_phase]
        win_basis = "every placement of the final phase (%d) falls; the last objective text names it (adapted)" % final_phase
    else:
        win_params = [x["param"] for x in enemies]
        win_basis = "every placement must fall (adapted); the objective text names the target"

    # ---- allies
    allies = []
    thancred = bases.rows[THANCRED_BASE]
    excess = []
    for a in [x for x in pl["party"] if x["resolved"]]:
        if len(allies) >= ALLY_CAP:
            excess.append(a["param"])
            continue
        b = bases.rows[a["bNpcBaseId"]]
        same = (b["Column4"], b["Column5"], b["Column6"]) == (thancred["Column4"], thancred["Column5"], thancred["Column6"])
        if same:
            name_id, display, status = THANCRED_NAME_ROWS[0], names.rows[THANCRED_NAME_ROWS[0]]["Column0"], "presumed-identity"
            basis = ("rows %s all read the same text; BNpcBase %d has the same customize/equip/NpcEquip as BNpcBase %d (the party NPC of QB37, "
                     "named by its FACE_GRAPHIC and battle-talk keys); BNpcName row not determined" % ("/".join(map(str, THANCRED_NAME_ROWS)), a["bNpcBaseId"], THANCRED_BASE))
            cands = THANCRED_NAME_ROWS
        else:
            name_id, display, status = PLACEHOLDER_ROW, names.rows[PLACEHOLDER_ROW]["Column0"], "unnamed-row-750"
            basis = ("名稱未確認: no BNpcName row is tied to BNpcBase %d (no base->name link in local data); shown as the TC row %d 「%s」" %
                     (a["bNpcBaseId"], PLACEHOLDER_ROW, display))
            cands = []
        join = 1
        if ORD.match(a["param"].split("_")[3] if len(a["param"].split("_")) > 3 else ""):
            n = int(ORD.match(a["param"].split("_")[3]).group(1))
            join = next((w["wave"] for w in wave_list if (phase_of_wave[w["wave"]] or 1) >= n), 1) if n > 1 else 1
        allies.append({"param": a["param"], "levelId": a["levelId"], "bNpcBaseId": a["bNpcBaseId"], "displayName": display, "bNpcNameId": name_id,
                       "bNpcNameCandidates": cands, "nameStatus": status, "nameBasis": basis, "position": a["position"], "yaw": a["yaw"],
                       "bnpcCustomize": b["Column4"], "npcEquip": b["Column5"], "role": "damage", "wave": join,
                       "kit": "plain attacker: the QuestBattle params hold no action row for the party NPC",
                       "rules": "companion rules (same auto-cast and AI movement as the field companions; job picked by CompanionPlanner for role damage, not from source)"})

    # ---- start
    first = [x for x in enemies if x["wave"] == 1]
    cx = sum(x["position"][0] for x in first) / len(first)
    cy = sum(x["position"][1] for x in first) / len(first)
    cz = sum(x["position"][2] for x in first) / len(first)
    warps = [w for w in pl["warp"] if w.get("territory") == terr]
    markers = [m for m in pl["marker"] if m.get("territory") == terr and m.get("type") == 5]
    if warps:
        w0 = warps[0]
        start = {"position": w0["position"], "yaw": w0["yaw"], "kind": "warp-param",
                 "basis": "adapted: QuestBattle param %s (Level %d, type %s) read as the warp-in point of the duty (the name only; its use is not in local data)" %
                          (w0["param"], w0["levelId"], w0.get("type"))}
    elif allies:
        a0 = allies[0]
        start = {"position": a0["position"], "yaw": a0["yaw"], "kind": "ally-level",
                 "basis": "adapted: no start position in the data; the player starts at the first party NPC's Level row %d" % a0["levelId"]}
    else:
        mk = min(markers, key=lambda m: (m["position"][0] - cx) ** 2 + (m["position"][2] - cz) ** 2) if markers else None
        dx, dz = ((mk["position"][0] - cx), (mk["position"][2] - cz)) if mk else (0.0, 1.0)
        d = math.hypot(dx, dz) or 1.0
        reach = min(12.0, d / 2.0) if mk else 12.0
        start = {"position": [round(cx + dx / d * reach, 3), round(cy, 3), round(cz + dz / d * reach, 3)], "yaw": round(math.atan2(-dx, -dz), 4),
                 "kind": "marker-offset",
                 "basis": "adapted: no start position in the data; %s m from the first group towards %s%s" %
                          (("12" if reach == 12.0 else "%.1f" % reach), ("type-5 marker Level %d" % mk["levelId"] if mk else "+Z"),
                           "" if reach == 12.0 else " (halfway to the marker, which is %.1f m away)" % d)}

    # ---- talk, cutscenes, notUsed
    talk, not_emitted = [], []
    for k, v in text.items():
        if "BATTLETALK" not in k and "_ENTER" not in k and "_DEAD" not in k and "PLAYER_ALMOST" not in k:
            continue
        if k.endswith("PLAYER_ALMOST_DOWN"):
            talk.append({"key": k, "text": v, "speaker": None, "trigger": "player-hp:0.25"})
        else:
            not_emitted.append({"key": k, "text": v, "reason": "the key gives no trigger the data can evaluate (timing, speaker and HP owner are in the QuestBattle script, not in local data)"})
    cuts = []
    for k, v in sorted(row["cutscenes"].items()):
        n = int(k.rsplit("_", 1)[1])
        cuts.append({"define": k, "cutsceneId": v, "path": ctx["cut"].rows[v]["Column0"], "play": "battle-start" if n == 1 else "after-win",
                     "basis": "inferred from the define number (QuestBattle script not in local data); no subtitle export"})
    not_used = []
    for c, label in (("enemy-untargetable", "INIT_NOTAR_POP_* (not targetable background placements)"),
                     ("party-untargetable", "INIT_NOTAR_P_POP_* (not targetable background placements)")):
        if pl[c]:
            not_used.append("%d %s: placements exist but their role is not in local data; not spawned" % (len(pl[c]), label))
    for w in warps[1:]:
        not_used.append("%s: extra warp point, not used" % w["param"])
    if warps:
        not_used.append("%s read only as the player's start (name only)" % warps[0]["param"])
    if excess:
        not_used.append("party placements beyond the cap of %d allies: %s" % (ALLY_CAP, ", ".join(excess)))
    other = [k for k in row["otherParams"]]
    if other:
        not_used.append("params with no use in this adaptation: " + ", ".join(other))
    for t in obj_texts[:-1]:
        not_used.append("earlier objective text 「%s」: shown as the phase of the duty only; the win is the last objective" % t)
    if row.get("header"):
        not_used.append("QuestBattle header values %s (time limit? level sync?) are unverified and not used" % row["header"][1:])
    not_used.append("the QuestBattle script (waves, triggers, win/lose, timer, protect/pick-up objectives) is not in local data")
    qlevel = max(1, quest["requirements"].get("classJobLevel") or 1)
    entry = {
        "questId": qid, "questName": row["questName"], "questBattleId": qb, "territoryTypeId": terr, "territoryTypeName": row["territoryName"],
        "hostBg": row["bgKey"], "launchTodoIndex": launch_index, "launchKind": launch_kind, "resultTodoIndex": result["index"],
        "yesNoScene": yes_no["scene"],
        "yesNoTitle": next((v for k, v in text.items() if k.endswith("INSTANCE_BATTLE_YESNO_TITLE")), None),
        "launchNote": ("ToDo %d: talk to its NPC; the YesNoQuestBattle scene %d of the decoded quest Lua asks for the duty" % (launch_index, yes_no["scene"])
                       if launch_kind == "npc" else
                       "ToDo %d targets an event object (Level %d); the duty is started there by arriving (adapted); YesNoQuestBattle scene %d" %
                       (launch_index, prev["levelDetails"][0]["levelId"], yes_no["scene"]) if launch_kind == "eobj" else
                       "ToDo %d has no NPC; the duty is started at the result ToDo's own area marker (Level %d, type %s, radius %s) by arriving (adapted); "
                       "YesNoQuestBattle scene %d" % (launch_index, result["levelDetails"][0]["levelId"], result["levelDetails"][0].get("levelType"),
                                                       result["levelDetails"][0].get("radius"), yes_no["scene"])),
        "level": qlevel,
        "levelBasis": "quest level %d with the field monster rule (FieldMonsterRules, reference-derived scaling); QuestBattle header value %s (level sync?) unverified and not used" %
                      (qlevel, row["header"][3] if row.get("header") else "?"),
        "adapted": True, "label": LABEL, "start": start, "waves": wave_list, "enemies": enemies,
        "win": {"params": win_params, "text": win_text, "textKey": "QIB_TODO", "basis": win_basis + "; text from " + text_basis},
        "lose": {"kind": "player-ko", "retry": "talk to the launch NPC again (area launch: arrive again); no penalty (no-chore)",
                 "basis": "adapted (lose rule not in local data)"},
        "timeLimitSeconds": None,
        "timeLimitNote": "QuestBattle header value %s may be a limit (unit unverified); no timer is shown or enforced" % (row["header"][2] if row.get("header") else "?"),
        "ally": allies[0] if allies else None, "allies": allies, "talk": talk, "talkNotEmitted": not_emitted, "cutscenes": cuts, "notUsed": not_used,
        "sources": ["data/story/msq/quest-battle-survey.json (QuestBattle %d params, Level rows, quest text)" % qb,
                    "data/story/scenes/%d.json (YesNoQuestBattle scene %d)" % (qid, yes_no["scene"]),
                    "TC sheets QuestBattle, Level, BNpcBase, BNpcName, Cutscene (installed, read-only)"],
    }
    return entry, None
