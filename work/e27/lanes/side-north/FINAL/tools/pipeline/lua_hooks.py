"""Static reading of the decoded client quest Lua (data/story/scenes/<id>.json). Nothing is executed.

The decode stores each hook (IsAcceptEvent, GetTodoArgs, IsTodoChecked, GetEventItems, GetNpcTradeItemInfo ...) as a list of
`return` steps with a textual `condition`. These helpers pull (sequence, actor define, counter variable, threshold) tuples out of
those condition strings. Evidence label for everything produced here: client-lua-static.
"""
# E27 lane side-north: vendored copy of work/quest-data/lua_hooks.py (repo working tree); only the marked lines differ (see PIPELINE-DIFF.txt). Paths come from E27SN_REPO / E27SN_OUT.
from __future__ import annotations
import re


def strip_not(cond: str) -> str:
    """Remove every `not ( ... )` group (balanced parentheses) so that only the positive conjuncts of a chain remain."""
    out = []
    i = 0
    while i < len(cond):
        if cond.startswith("not (", i):
            depth = 0
            j = i + 4
            while j < len(cond):
                if cond[j] == "(":
                    depth += 1
                elif cond[j] == ")":
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            i = j + 1
            continue
        out.append(cond[i])
        i += 1
    return "".join(out)


def _seq(tok: str):
    if tok.isdigit():
        return int(tok)
    if tok == "SEQ_FINISH":
        return 255
    m = re.fullmatch(r"SEQ_(\d+)", tok)
    return int(m.group(1)) if m else tok


SEQ_RE = re.compile(r"GetQuestSequence\(p0:GetQuestId\(\)\)\s*==\s*(SEQ_\w+|\d+)")
THR_RE = re.compile(r"(\d+)\s*<=\s*p1:GetQuestUI8(\w\w)\(")
THR2_RE = re.compile(r"p1:GetQuestUI8(\w\w)\(p0:GetQuestId\(\)\)\s*>=\s*(\d+)")
VAR_RE = re.compile(r"GetQuestUI8(\w\w)\(")


def _define_value(defines, name):
    d = defines.get(name)
    return d.get("value") if d else None


def parse_hooks(scene):
    """Return dict with isAcceptEvent / todoArgs / isTodoChecked / eventItems / tradeItems lists (client-lua-static)."""
    out = {"isAcceptEvent": [], "isAnnounce": [], "todoArgs": [], "isTodoChecked": [], "eventItems": [], "tradeItems": [], "seqNames": {}}
    if not scene:
        return out
    defines = scene.get("defines", {})
    hooks = scene.get("hooks", {})
    for hname in ("IsAcceptEvent", "IsAnnounce"):
        for st in hooks.get(hname, {}).get("steps", []):
            cond = st.get("condition")
            if not cond or st.get("kind") != "return" or not st.get("args"):
                continue
            pos = strip_not(cond)
            seqs = [_seq(s) for s in SEQ_RE.findall(pos)]
            actors = re.findall(r"p3 == (\w+)", pos)
            thr = [(int(n), v) for n, v in THR_RE.findall(pos)] + [(int(n), v) for v, n in THR2_RE.findall(pos)]
            ret = st["args"][0]
            if not actors and not seqs:
                continue
            out["isAcceptEvent" if hname == "IsAcceptEvent" else "isAnnounce"].append({
                "seq": seqs[0] if seqs else None,
                "actorDefine": actors[0] if actors else None,
                "actorValue": _define_value(defines, actors[0]) if actors else None,
                "counterVar": ("UI8" + thr[0][1]) if thr else None,
                "thresholdAtLeast": thr[0][0] if thr else None,
                "returns": ret,
                "meaning": (f"returns {ret} once {'UI8'+thr[0][1]} >= {thr[0][0]}" if thr else f"returns {ret} for this sequence/actor (no counter condition)"),
                "condition": cond[:240],
            })
    for st in hooks.get("GetTodoArgs", {}).get("steps", []):
        cond = st.get("condition")
        if st.get("kind") != "return" or not st.get("args"):
            continue
        a = st["args"]
        if not cond:
            continue
        pos = strip_not(cond)
        seqs = [_seq(s) for s in SEQ_RE.findall(pos)]
        idx = re.findall(r"p2 == (\d+)", pos)
        if len(a) >= 2 and isinstance(a[0], dict) and "expr" in a[0]:
            v = VAR_RE.search(a[0]["expr"])
            out["todoArgs"].append({"seq": seqs[0] if seqs else None, "todoIndex": int(idx[0]) if idx else None,
                                    "counterVar": ("UI8" + v.group(1)) if v else None, "max": a[1] if isinstance(a[1], int) else None,
                                    "condition": cond[:160]})
        elif len(a) >= 2 and a == [0, 0] and seqs:
            out["todoArgs"].append({"seq": seqs[0], "todoIndex": None, "counterVar": None, "max": 0, "condition": cond[:160], "note": "no counter in this sequence"})
    for st in hooks.get("IsTodoChecked", {}).get("steps", []):
        cond = st.get("condition")
        if st.get("kind") != "return" or not st.get("args") or not cond:
            continue
        pos = strip_not(cond)
        seqs = [_seq(s) for s in SEQ_RE.findall(pos)]
        idx = re.findall(r"p2 == (\d+)", pos)
        out["isTodoChecked"].append({"seq": seqs[0] if seqs else None, "todoIndex": int(idx[0]) if idx else None, "returns": st["args"][0], "condition": cond[:200]})
    for st in hooks.get("GetEventItems", {}).get("steps", []):
        cond = st.get("condition") or ""
        if st.get("kind") != "return" or not st.get("args"):
            continue
        pos = strip_not(cond)
        seqs = [_seq(s) for s in SEQ_RE.findall(pos)]
        items = []
        for a in st["args"]:
            if isinstance(a, dict) and "define" in a and a["define"].startswith("ITEM"):
                items.append({"define": a["define"], "eventItemId": _define_value(defines, a["define"])})
        if items:
            out["eventItems"].append({"seq": seqs[0] if seqs else None, "items": items})
    for st in hooks.get("GetNpcTradeItemInfo", {}).get("steps", []):
        cond = st.get("condition") or ""
        pos = strip_not(cond)
        seqs = [_seq(s) for s in SEQ_RE.findall(pos)]
        actors = re.findall(r"p3 == (\w+)", pos) or re.findall(r"p2:GetBaseId\(\)\s*==\s*(\w+)", pos)
        blob = " ".join(str(a) for a in st.get("args", []))
        items = sorted(set(re.findall(r"ITEM\d+", blob)))
        if items:
            out["tradeItems"].append({"seq": seqs[0] if seqs else None, "actorDefine": actors[0] if actors else None,
                                      "items": [{"define": i, "eventItemId": _define_value(defines, i)} for i in items],
                                      "condition": cond[:200]})
    return out


def scene_summary(scene_obj, defines):
    """Compact call summary of one decoded scene: counts + the calls that matter for dispatch (client-lua-static)."""
    kinds = {}
    cut = []
    qb = []
    yn = []
    learn = []
    trade = 0
    created = []
    howto = 0
    tutorial = 0
    ui = []
    speakers = set()
    tkeys = []
    mounts = False
    battle_mode = False
    reward = quest_offer = accepted = completed = False
    for st in scene_obj.get("steps", []):
        k = st["kind"]
        kinds[k] = kinds.get(k, 0) + 1
        if k == "cutscene":
            for cid, path in zip(st.get("cutsceneIds", []), st.get("cutsceneFiles", [])):
                cut.append({"cutsceneId": cid, "file": path})
            if not st.get("cutsceneIds"):
                a = st.get("args", [{}])
                cut.append({"define": a[0].get("define") if a and isinstance(a[0], dict) else None, "cutsceneId": None})
        elif k == "yes_no_battle":
            a = st["args"][0] if st.get("args") else {}
            dn = a.get("define") if isinstance(a, dict) else None
            qb.append({"define": dn, "questBattleId": (defines.get(dn) or {}).get("value")})
        elif k == "yes_no":
            yn.append({"args": [x.get("define") if isinstance(x, dict) and "define" in x else (x if isinstance(x, (str, int)) else None) for x in st.get("args", [])][:3]})
        elif k == "trade":
            trade += 1 if st["method"] == "NpcTrade" else 0
        elif k == "learn":
            learn.append(st.get("args"))
        elif k == "spawn" and st.get("method") == "CreateCharacter":
            a = st.get("args", [])
            if a and isinstance(a[0], dict) and "define" in a[0]:
                d = defines.get(a[0]["define"], {})
                created.append({"define": a[0]["define"], "value": d.get("value")})
        elif k == "howto":
            howto += 1
        elif k == "tutorial":
            tutorial += 1
        elif k == "ui":
            ui.append(st["method"])
        elif k == "mount":
            mounts = True
        elif k == "battle_mode":
            battle_mode = True
        elif k in ("talk", "short_talk", "system_talk") and st.get("textKey"):
            mk = re.search(r"_(\d{3})_(\d{1,3})$", st["textKey"])
            if mk:
                tkeys.append(int(mk.group(2)))
            m = re.match(r"TEXT_[A-Z0-9]+_(?:[0-9]+_)?([A-Z][A-Z0-9]+?)_\d{3}_\d{3}$", st["textKey"])
            if m and k == "talk":
                speakers.add(re.sub(r"_?\d+$", "", m.group(1)))
        elif k == "quest_offer":
            quest_offer = True
        elif k == "quest_accepted":
            accepted = True
        elif k == "quest_reward":
            reward = True
        elif k == "quest_completed":
            completed = True
    s = {"scene": scene_obj["scene"], "talkLines": kinds.get("talk", 0) + kinds.get("short_talk", 0), "systemTalk": kinds.get("system_talk", 0),
         "speakers": sorted(speakers)}
    if tkeys:
        s["textKeyIndexRange"] = [min(tkeys), max(tkeys)]
    for key, val in (("cutscenes", cut), ("yesNo", yn), ("questBattleEntry", qb), ("learn", learn), ("createdActors", created), ("ui", sorted(set(ui)))):
        if val:
            s[key] = val
    for key, val in (("npcTrade", trade), ("howTo", howto), ("tutorial", tutorial)):
        if val:
            s[key] = val
    for key, val in (("mountOrFlying", mounts), ("battleMode", battle_mode), ("questOffer", quest_offer), ("questAccepted", accepted), ("questReward", reward), ("questCompleted", completed)):
        if val:
            s[key] = True
    return s
