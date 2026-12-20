"""Prove scene-local menu effects. The client still runs the whole handler."""
import hashlib
import json
import re

from msq_sites import validate_site


# Only reviewed call streams are eligible. The jump destination and the menu
# loop are especially sensitive to edits outside of the conditional lines.
# (quest, sequence): refusal, next, scene, digest of the handler's steps
_REVIEW = {
    (70425, 3): ("scene-choice", 4, 15, "c116d2610ad68823b4fbcca356f1c72fa1efb354ef35911833a233901794ee8c"),
    (70477, 2): ("scene-choice", 3, 6, "68cfd950bc97313ad8be6a6647e66b5063ee05303cad47b3d5e290bd548815d1"),
    (69994, 1): ("scene-branch", 2, 6, "61b1544fa484948ce7b20f1321b399747bc67b4ad29c1c47af2a3398d97e24dc"),
    (70841, 2): ("scene-action", 3, 10, "0c90479ce4a2a677c168bfcd68c4275e9f25b1ecc8d3d692631df8df4b061409"),
}
_ERRORS = (ValueError, TypeError, KeyError, IndexError, OSError, AttributeError, OverflowError)


def guard_line(ctx, scene_number, op):
    """A bare $N speaker must bind a unique present NPC at this objective."""
    try:
        raw, story = ctx["raw"], ctx["story"]
        handler, = (h for h in raw["scenes"] if h["scene"] == scene_number)
        match = re.fullmatch(r"\$(\d+)", op["actor"])
        if (not match or op["kind"] != "talk" or op["method"] != "Talk"
                or handler["steps"][op["i"]] != op or op.get("condition")):
            return False
        bind, = (v for v in handler["steps"] if v.get("id") == int(match[1]))
        if not (bind["i"] < op["i"] and bind["method"] == "BindCharacter" and
                bind["kind"] == "bind" and bind["actor"] == "quest" and not bind.get("condition")):
            return False
        arg, = bind["args"]
        key = arg["define"]
        level = raw["defines"][key]["value"]
        if not key.startswith("BIND_ACTOR_") or [v["value"] for v in story["questParams"]
                                                if v["instruction"] == key] != [level]:
            return False
        step, = (s for s in ctx["definition"]["steps"] for v in s["interactions"]
                 if v["completesStep"] and v["headScene"] == scene_number)
        lead, = step["targetEnpc"]
        (actor, point), = ((v, p) for v in story["scriptActors"] for p in v.get("placementCandidates", [])
                           if p["levelId"] == level)
        resident = actor["id"]
        listener, = (v for s in story["objectives"]["sequences"] if s["seq"] == step["seq"]
                     for v in s["listeners"] if v["id"] == resident)
        ambient, = (v for v in ctx["dispatch"]["interactions"] if v["sequence"] == step["seq"]
                    and v["actor"]["id"] == resident)
        ref = raw["defines"][ambient["actor"]["define"]]
        if not (point["object"] == resident and point["levelType"] == 8 and
                point["territoryId"] == lead["territoryId"] and listener["role"] == "present"
                and listener["kind"] == "ENpcResident" and listener["todoIndex"] == 255
                and ref["kind"] == listener["kind"] and ref["value"] == resident
                and ambient["completesStep"] is False and ambient["actor"]["condition"] == [0, 0]
                and actor["name"] == listener["name"] == ref["name"] == ambient["actor"]["name"]
                and actor["name"] and op.get("speaker", actor["name"]) == actor["name"]):
            return False
        return validate_site(ctx, "npc", resident, level, point["territoryId"],
                             point["position"], [scene_number])["instance"] == level
    except _ERRORS:
        return False


def _contacts(calls, menu, prefix):
    """Each remaining contact selects one distinct branch and removes just itself."""
    inserts = [v for v in calls if v["method"] == "table.insert"]
    removes = [v for v in calls if v["method"] == "table.remove"]
    if not (len(inserts) == len(removes) == 4 and menu["condition"] == "for loop"
            and menu["args"] == [{"define": menu["textKey"]}, {"expr": "unpack({})"}]
            and menu["textKey"].startswith(prefix + "Q1_") and menu["text"].strip()
            and [v["method"] for v in calls if v["kind"] == "script_function"] ==
            ["table.insert"] * 4 + ["unpack"] + ["table.remove"] * 4):
        return False
    reject, start = [], menu["i"] + 1
    for index, (added, removed) in enumerate(zip(inserts, removes), 1):
        key = prefix + f"A1_000_{index:03d}"
        test = "{}[ret#" + str(menu["id"]) + "] == " + key
        condition = " and ".join(["for loop", *reject, test])
        branch = calls[start:removed["i"]]
        lines = [v for v in branch if v["kind"] == "talk"]
        if not (added["i"] < menu["i"] and not added.get("condition")
                and added["args"] == [{"expr": "{}"}, {"define": key}]
                and added["textKey"] == key and added["text"].strip()
                and removed["args"] == [{"expr": "{}"}, {"result": menu["id"]}]
                and removed["condition"] == condition and lines
                and all(v["condition"] == condition and v["text"].strip()
                        and v["speaker"] == added["text"] for v in lines)
                and all(v["condition"] in ("for loop", condition) for v in branch)):
            return False
        reject.append("not (" + test + ")")
        start = removed["i"] + 1
    return all(not v.get("condition") for v in calls[start:])


def _menu(ctx, handler, reason):
    import msq_steps as st

    calls = handler["steps"]
    menu, = (v for v in calls if v["kind"] == "menu")
    m = menu["id"]
    if not (menu["method"] == "Menu" and menu["actor"] == "quest" and type(m) is int and
            [v["i"] for v in calls] == list(range(len(calls))) and
            [v for v in calls if v["method"] == "return"] == [calls[-1]]
            and calls[-1]["args"] == [] and not calls[-1].get("condition")):
        return False
    prefix = "TEXT_" + ctx["raw"]["nativeId"].upper() + "_"
    local = {"menu"}
    if reason == "scene-action":
        if not _contacts(calls, menu, prefix):
            return False
        local.add("script_function")
    elif reason == "scene-branch":
        jump, = (v for v in calls if v["kind"] == "jmp")
        # Only a forward race/camera branch in the prologue. The menu is
        # later even by the lower bound of one instruction per decoded call.
        if not (handler["structureFlags"] == ["jmp"] and jump["raw"]["dir"] == "forward"
                and jump["i"] < jump["raw"]["target"] < menu["i"]
                and jump["condition"] == "not (not p1:GetRace() == RACE_ROEGADYN)"):
            return False
        st._cosmetic_menu(ctx, calls)
        local.add("jmp")
    else:
        keys = menu["textKeys"]
        if not (len(keys) == len(set(keys)) == len(menu["texts"]) == 3
                and not menu.get("condition") and all(t.strip() for t in menu["texts"])
                and menu["args"] == [{"define": key} for key in keys]
                and keys[0].startswith(prefix + "Q1_")
                and all(key.startswith(prefix + "A1_") for key in keys[1:])):
            return False
        uses = [v for v in calls if "ret#" in v.get("condition", "")]
        conditions = {v["condition"] for v in uses}
        if not (conditions in ({f"ret#{m} == 2", f"not (ret#{m} == 2)"},
                               {f"not ret#{m} == 1", f"not (not ret#{m} == 1)"})
                and all(v["i"] > menu["i"] and v["kind"] in
                        {"turn", "wait", "animation", "talk", "camera"} for v in uses)):
            return False
    return all(v["kind"] in st._PRESENTATION | local and
               v["method"] not in ("LoadMovePosition", "ContinueEventBGMUntilWarp") and
               (not st._uses_result(v.get("args"), m) or v["method"] == "table.remove")
               for v in calls)


def resolve(ctx, step, following, reason):
    """Recover a whole original scene only at a verified single interior gap."""
    import msq_steps as st

    try:
        seq, raw, dispatch = step["seq"], ctx["raw"], ctx["dispatch"]
        why, nxt, n, digest = _REVIEW[ctx["id"], seq]
        steps = ctx["definition"]["steps"]
        typ = step["type"]
        if (why != reason or type(seq) is not int or type(following) is not int
                or not (ctx["id"] == ctx["story"]["id"] == ctx["definition"]["questId"]
                        == raw["questId"] == dispatch["questId"])
                or not (ctx["story"]["nativeId"] == ctx["definition"]["nativeId"]
                        == raw["nativeId"] == dispatch["nativeId"])
                or nxt != following or steps[seq] is not step or
                steps[seq + 1]["seq"] != nxt or typ not in ("talk", "interact-eobj")
                or step["kinds"] != [typ] or step["alsoTypes"] or any(step.get(k) for k in (
                    "kills", "areaRows", "followAreas", "attunes", "emotes", "eventActionId",
                    "eventActions", "actionIds", "emoteIds", "tradeItems", "questBattleId",
                    "eventItem", "dutyClearCfcId", "standingBy", "special"))):
            return None
        st._qualification(ctx, seq)
        kind = "npc" if typ == "talk" else "eobj"
        target = st._target(ctx, step, kind)
        if st._witness(ctx, step, kind, target[0], following) != [n]:
            return None
        entry, = (v for v in dispatch["interactions"] if v["sequence"] == seq and v["completesStep"])
        link, = (v for v in step["interactions"] if v["completesStep"])
        cross = dispatch["e28"]["crossCheck"]
        listeners = st._objective_listeners(ctx, seq, entry)
        names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
        if (not names or names[0] != entry["actor"]["define"] or
                not (listeners[0]["name"] == link["actorName"] == entry["actor"]["name"]
                     == raw["defines"][names[0]]["name"]) or
                [raw["defines"][k]["value"] for k in names] != [v["id"] for v in listeners]
                or not cross["readable"] or not cross["orderConsistent"] or cross["violations"]
                or cross.get("conflicts") or dispatch.get("override") or dispatch.get("previousBuildDisagreements")
                or any(v["needsFadeOrZoneMove"] or v["hasCutscene"] for v in (entry, link))
                or any(entry["scenes"][0][k] for k in ("offer", "accepted", "reward", "completed"))):
            return None
        st._verify_hook(raw, seq, names)
        handler, = (v for v in raw["scenes"] if v["scene"] == n)
        data = json.dumps(handler["steps"], sort_keys=True, ensure_ascii=False,
                          separators=(",", ":"), allow_nan=False)
        if (handler["handler"] != f"OnScene{n:05d}" or
                hashlib.sha256(data.encode("utf-8")).hexdigest() != digest or
                not _menu(ctx, handler, reason)):
            return None
        site = validate_site(ctx, kind, *target, [n])
        if site["clips"] or not site["fade"]:
            return None
        return dict(seq=seq, op="talk" if kind == "npc" else "interact", sites=[site], block="")
    except _ERRORS:
        return None
