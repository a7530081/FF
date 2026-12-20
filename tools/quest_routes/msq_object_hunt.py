"""Reviewed TC eobj hunts. A type-51 hint never grants a spawn or a kill.

An object's index in triggers is its one-based quest flag minus one. The
enemy range key references that object's layout, not a proximity trigger.
The client scripts read progress. Neither their timing nor the server's
write order can be recovered from the reads alone.
"""
import msq_area_evidence as area
import msq_batch as batch
import msq_hunt as hunt
import msq_landing as landing
from msq_area_evidence import _check, _one
from msq_landing import _digest
from msq_sites import validate_site

# Sequence, first empty handler per group, TC BNpcName, source and neighbor
# seals. Source includes every hook/scene, Quest, XDEF, dispatch, Level and
# BNpcBase records, and the reviewed native listener PCs in verified.json.
_REVIEW = {
    67120: (2, (4, 10, 18), 3893, "冰柱元精",
            "b9f9faaca3a210bcbd0eb3c9cb3764da2c8dfb955fc6c4b83844a35b6fa7e2ea",
            "538578c92cb9f71c390d81be2343fb7396b7cce6544cde56fb71129a24a4094b"),
    67195: (2, (5,), 3908, "陷阱智蛙",
            "5a98461f8e414e24bb48fb62a2c5f475e63187da81fd58039202c26e73189bce",
            "3cb46be5644de328b0b7ff30a2c3e7f5b439600b68d68a2837fea3e387454474"),
    67771: (1, (8, 21), 4712, "幽狼",
            "e2c273293102afc3860de43d68344b287baf5057cfb4fa1a9a4a40d02d5e2782",
            "32b641f3ab0cd8a737f108577a62dedcf8d4fc75465d09a3470f01821454ba29"),
}
_ERRORS = (ValueError, KeyError, TypeError, AttributeError, IndexError, OSError, OverflowError)


def _evidence(ctx):
    q = ctx["id"]
    folder = "encounter-routes" if q == 67195 else "patrol-search"
    path = f"work/codex/hw-base/{folder}/verified.json"
    return batch.read(ctx["root"], path)["placements"][str(q)]


def _objective(ctx, step, groups, name_id, name):
    raw, story, seq = ctx["raw"], ctx["story"], step["seq"]
    todo = _one(v for v in story["objectives"]["todos"] if v["completesSeq"] == seq)
    local = _one(step["todos"])
    index, qty = todo["index"], todo["qty"]
    by_site = len(groups) > 1
    _check(all(local[k] == todo[k] for k in ("index", "qty", "text"))
           and qty == (len(groups) if by_site else len(groups[0]["enemies"]))
           and [v["eobjId"] for v in step["targetEobj"]] == [g["actor"] for g in groups])
    args = [{"expr": "p1:GetQuestUI8AH(p0:GetQuestId())"}, qty] if by_site else [0, 0]
    cond = " and ".join([f"not (p2 == {i})" for i in range(index)] + [f"p2 == {index}"])
    for key, want in (("GetTodoArgs", args), ("IsTodoChecked", [True])):
        op = _one(v for v in raw["hooks"][key]["steps"] if v.get("condition") == cond)
        _check(op["method"] == "return" and op["args"] == want)

    # The HW-3 ToDo only names the object. SEQ_03 identifies the attacking
    # BNpcName directly, independently of the candidate in the XDEF.
    rows, key = ("todo", f"TODO_{index:02d}") if by_site else ("journal", "SEQ_03")
    text = _one(v["rawHex"] for v in story["text"][rows] if v["key"] == key)
    obj = f"02280cff05454f626af6{groups[0]['actor']:06x}0103"
    npc = f"02280fff09424e70634e616d65f2{name_id:04x}0103"
    _check(text.count(obj) == text.count(npc) == 1 and text.index(obj) < text.index(npc))
    for kill in step["kills"]:
        _check(kill["todoIndex"] == index)
        if by_site:
            _check(kill["names"] == [dict(bnpcNameId=name_id, name=name)]
                   and kill["nameStatus"] == "bound-text-macro")
        else:
            binding = kill["binding"]
            _check((binding["candidateNameId"], binding["candidateName"]) == (name_id, name))
    return todo


def _listeners(ctx, seq, todo):
    from msq_steps import _NEGATED, _SEQUENCES
    raw, story = ctx["raw"], ctx["story"]
    sequences = story["objectives"]["sequences"]
    start = sum(len(v["listeners"]) for v in sequences if v["seq"] < seq)
    listeners = _one(v["listeners"] for v in sequences if v["seq"] == seq)
    active = [v for v in listeners if v["role"] != "present"]

    def identity(v):
        return v["kind"], v["role"], v["id"], v.get("layoutInstanceId")

    _check(list(map(identity, active)) == list(map(identity, todo["targets"])))
    for hook in ("IsAcceptEvent", "IsAnnounce"):
        calls = []
        for op in raw["hooks"][hook]["steps"]:
            cond = _NEGATED.sub("", op.get("condition", ""))
            if str(seq) in _SEQUENCES.findall(cond):
                calls.append((cond.split(" and ")[-1], op["args"]))
        for v, (term, args) in zip(listeners, calls, strict=True):
            who, symbol = term.split(" == ")
            enemy = v["role"] == "enemy"
            _check(who == ("p4" if enemy else "p3")
                   and raw["defines"][symbol]["value"] == (v["layoutInstanceId"] if enemy else v["id"])
                   and args == [hook == "IsAcceptEvent" or v["role"] != "present"])
    return {i: v for i, v in enumerate(listeners, start) if v["role"] != "present"}


def _handlers(raw, groups, heads):
    # Assign whole contiguous runs by listener order. The guessed dispatch
    # heads in 67771 also assign two identical pop handlers to ambient NPCs.
    # Neither guess is needed. Every object AND enemy has the same pair.
    scenes = raw["scenes"]
    _check(raw["defines"]["LOG_MSG_EVENT_POP_MESSAGE"]["value"] == 3240
           and all(s["scene"] == i and s["handler"] == f"OnScene{i:05d}"
                   for i, s in enumerate(scenes)))
    logs = [head + 1 + 2 * i for g, head in zip(groups, heads, strict=True)
            for i in range(1 + len(g["enemies"]))]
    _check([s["scene"] for s in scenes if s["steps"] == hunt._POP] == logs
           and all(scenes[n - 1]["steps"] == hunt._EMPTY for n in logs))


def _trigger(ctx, group, symbol, head, markers):
    actor, row, zone = group["actor"], group["instance"], group["area"]
    marker = _one(v for v in markers if v["InstanceId"] == row)
    _check(marker["type"] == "EventObject" and marker["layerFile"] == "planevent"
           and marker["layer"] == "QST_" + ctx["story"]["nativeId"].split("_")[0]
           and marker["effectiveTemporary"] is False and marker["effectiveFestivalId"] == 0
           and marker["nativeData"]["ParentData"]["BaseId"] == actor
           and ctx["raw"]["defines"][symbol]["value"] == actor)
    site = validate_site(ctx, "eobj", actor, row, zone, marker["position"], [head, head + 1])
    _check(not site["clips"] and not site["fade"] and site["scenes"] == [head, head + 1])
    return site


def _enemy(record, todo, base, row, trigger, counter, name_id, name):
    model, zone = record["identityEvidence"], trigger["territory"]
    _check(record["levelRowType"] == 9 and record["territory"]["id"] == zone
           and record["layoutInstanceId"] == record["placementEvidence"]["levelRow"] == row
           and record["bnpcBaseId"] == record["bNpcBaseId"] == model["bnpcBaseRow"] == base
           and record.get("bnpcNameId") in (None, name_id)
           and record["todo"] == {k: todo[k] for k in ("index", "qty", "text")})
    data = dict(nameId=name_id, name=name, model=model["modelCharaId"], scale=float(model["scale"]),
                yaw=float(record["yaw"]), range=trigger["instance"], center=list(trigger["position"]),
                radius=float(record["radius"]), counter=counter, scene=trigger["scenes"][-1], wave=1)
    return dict(kind="enemy", actor=base, instance=row, territory=zone,
                position=list(record["position"]), scenes=[], clips=[], fade=False, enemy=data)


def _resolve(ctx, step, following):
    from msq_steps import _qualification
    q = ctx["id"]
    seq, heads, name_id, name, seal, _ = _REVIEW[q]
    raw, story, definition = ctx["raw"], ctx["story"], ctx["definition"]
    rows = definition["steps"]
    _check(step is rows[seq] and step["type"] == "kill" and step["seq"] == seq
           and type(following) is int and following == rows[seq + 1]["seq"])
    data = _evidence(ctx)
    binding = hunt._bindings(ctx["root"])[str(q)]
    _check(_digest([raw, story, definition, ctx["dispatch"], binding, data]) == seal)
    _qualification(ctx, seq)
    groups = data["groups"]
    todo = _objective(ctx, step, groups, name_id, name)
    slots = _listeners(ctx, seq, todo)
    _handlers(raw, groups, heads)
    records = binding["enemies"]
    zone = groups[0]["area"]
    bg = {397: "r2f1", 399: "d2f2"}[zone]
    geo = batch.read(ctx["root"], f"state/conversion-cache/territories/{bg}/scene/markers.json", 32 << 20)
    _check(zone in geo["territoryTypes"])
    sites, triggers, terms = [], [], []
    for i, (g, head) in enumerate(zip(groups, heads, strict=True)):
        listener = slots.pop(g["slot"])
        actor, symbol = g["actor"], f"EOBJECT{i}"
        _check(g["area"] == zone and g["flag"] == i + 1 and listener["id"] == actor
               and listener["kind"] == "EObj" and listener["todoIndex"] == todo["index"])
        trigger = _trigger(ctx, g, symbol, head, geo["markers"]["eventObjects"])
        if q == 67195:
            point = _one(step["targetEobj"])
            _check(point["levelType"] == 45 and point["levelRow"] == g["instance"]
                   and trigger["position"] == point["position"])
        else:
            point = data["sites"][str(actor)]
            _check(point["type"] == 45 and point["instance"] == g["instance"]
                   and trigger["position"] == [round(v, 4) for v in point["pos"]])
        triggers.append(trigger)
        terms.append((symbol, actor))
        for j, (row, base, index, read, limit, pc) in enumerate(g["enemies"], 1):
            enemy = slots.pop(index)
            key = f"ENEMY{len(sites)}"
            counter = read.removeprefix("GetQuest")
            _check(index == g["slot"] + j and pc == g["pc"] + 13 * j and limit == len(g["enemies"])
                   and counter in ("UI8AL", "UI8BH", "UI8BL") and read == g["enemies"][0][3]
                   and enemy["id"] == base and enemy["kind"] == "BNpcBase" and enemy["role"] == "enemy"
                   and enemy["uint8A"] == 5 and enemy["todoIndex"] == 255 and enemy["layoutInstanceId"] == row
                   and raw["defines"][key]["value"] == row and records[key]["instruction"] == key)
            terms.append((key, row))
            sites.append(_enemy(records[key], todo, base, row, trigger, counter, name_id, name))
    _check(not slots and len(sites) == len(records) == len({s["instance"] for s in sites})
           and [(v["instruction"], v["value"]) for v in story["questParams"]
                if v["instruction"].startswith(("EOBJECT", "ENEMY"))] == terms
           and [(v["instruction"], v["layoutInstanceId"]) for v in story["enemies"]]
           == [(k, n) for k, n in terms if k.startswith("ENEMY")])
    # HW-4 lists only the first placement per base. All five instances
    # above must independently join the Quest listener and Level records.
    projected = [(k["bnpcBaseId"], p["levelRow"]) for k in step["kills"]
                 for p in ([k] if "levelRow" in k else k["placement"]["levelRows"])]
    actual = [(v["actor"], v["instance"]) for v in sites]
    if q == 67771:
        first = {}
        for actor, instance in actual:
            first.setdefault(actor, instance)
        actual = list(first.items())
    _check(projected == actual)
    stage = dict(seq=seq, op="kill", block="", sites=sites, triggers=triggers)
    if len(groups) > 1:
        stage["huntGroupCounter"] = "UI8AH"
    return stage


def resolve(ctx, step, following):
    """Compile a kill stage independently, without enabling the quest."""
    try:
        return _resolve(ctx, step, following)
    except _ERRORS:
        return None


def matches(ctx, stage):
    """Reconstruct from source, including omitted XDEF rows. Never compile recursively."""
    try:
        seq = _REVIEW[ctx["id"]][0]
        rows = ctx["definition"]["steps"]
        expected = _resolve(ctx, rows[seq], rows[seq + 1]["seq"])
        return expected == stage and _digest(expected) == _digest(stage)
    except _ERRORS:
        return False


def _cave(ctx):
    # The single native pop is inside the cave after the closing films.
    # Pin the next issuer there as an independent destination witness.
    raw = ctx["raw"]
    calls = raw["scenes"][16]["steps"]
    _check(raw["defines"]["POPRANGE0"]["value"] == 5860263
           and [x["cutsceneIds"] for x in calls if x["method"] == "PlayCutScene"] == [[882], [911]]
           and calls[-3]["method"] == "QuestCompleted")
    pop = _one(landing.review_pops(ctx).values())
    zone, row, _, position, yaw = pop["pin"]
    _check(pop["pin"] == (463, 5860263, "QST_HeaVna610", (19.541, 38.436, 9.769), -0.0306817))
    next_story = batch.read(ctx["root"], batch.STORY / "msq/quests/67196.json")
    npc = next_story["issuer"]
    place = npc["placement"]
    _check(next_story["id"] == 67196 and [v["id"] for v in next_story["requirements"]["previousQuests"]] == [67195]
           and npc["id"] == place["object"] == 1012138 and place["levelId"] == 5851082
           and place["levelType"] == 8 and place["territoryId"] == zone and place["mapId"] == pop["level"]["mapId"]
           and place["position"] == [19.281, 38.43, 15.861])
    return dict(territory=zone, pop=row, position=list(position), yaw=yaw)


def bind(ctx, stages):
    """Replace only reviewed gaps when all adjacent contacts and movies agree."""
    if ctx.get("id") not in _REVIEW:
        return None
    try:
        q, rows = ctx["id"], ctx["definition"]["steps"]
        seq, *_, neighbors = _REVIEW[q]
        result = list(stages)
        _check(result[seq] == batch.blocked(seq, "kill"))
        result[seq] = _resolve(ctx, rows[seq], rows[seq + 1]["seq"])
        if q == 67120:
            # Ross is a standing quest handler, not the type-51 search hint.
            contact = area.resolve(ctx, rows[1], 2, "special-objective")
            _check(contact and result[1] in (batch.blocked(1, "special-objective"), contact))
            result[1] = contact
        _check(_digest(result[:seq] + result[seq + 1:]) == neighbors)
        if q == 67195:
            report = result[-1]
            site = _one(report["sites"])
            result[-1] = dict(report, sites=[dict(site, move=_cave(ctx))])
        _check(not batch.unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None
