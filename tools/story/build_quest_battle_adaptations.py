"""Labelled adaptations (改編) of the instanced quest battles on the Ul'dah route (coordinator decision 2026-12-05).

Input:  data/story/msq/quest-battles.json (local research: QuestBattle params -> Level rows, quest text, scenes),
        data/story/msq/quests/<id>.json (quest level), installed TC sheets Cutscene and BNpcName (read-only).
Output: data/story/msq/quest-battle-adaptations.json, read by the server (StoryBook.LoadBattles, rule qb-adapt-v1).

Only what the local data gives is used:
- placements, BNpcBase and model identity: QuestBattle INIT_POP_* / INIT_P_POP_* -> Level rows;
- wave grouping: the param names (INIT_POP_01_* before INIT_POP_02_* + INIT_POP_BOSS); nothing else is spawned;
- win: the in-duty objective text (QIB_TODO*) names the target; lose = player KO (adaptation, retry with no penalty);
- battle talk: only lines whose key states their trigger (SQ_0n wave group, HP15, PLAYER_ALMOST_DOWN);
- cutscenes: CUT_SCENE_* params with their Cutscene sheet path; when they play is inferred (no QuestBattle script locally).
Everything else (timer, level sync, AI, the third group of QB37, Sand Breath timing, ...) is listed under notUsed.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "tools/job_audit"))
sys.path.insert(0, str(PROJECT / "tools/story"))
from local_excel import read_sheet  # noqa: E402
import qb_generic  # noqa: E402

EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SRC = PROJECT / "data/story/msq/quest-battles.json"
SURVEY = PROJECT / "data/story/msq/quest-battle-survey.json"
SERVED = PROJECT / "data/territories/served-index.json"
QUESTS = PROJECT / "data/story/msq/quests"
OUT = PROJECT / "data/story/msq/quest-battle-adaptations.json"
RULE = "qb-adapt-v1"
ALMOST_DOWN = 0.25  # project threshold for PLAYER_ALMOST_DOWN (the key names the trigger, not the value)
HP_LINE = 0.15      # HP15 in the key name


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def objective_target(text):
    t = text.strip()
    if t.startswith("打倒"):
        t = t[2:]
    return t.rstrip("！!").strip()


def main():
    src = json.loads(SRC.read_text(encoding="utf-8"))
    battles = [b for b in src["battles"] if b["kind"] == "quest-battle"]
    cut_ids = {v for b in battles for k, v in b["otherParams"].items() if k.startswith("CUT_SCENE_")}
    cut = read_sheet(EXD, "Cutscene", row_ids=cut_ids, source_columns={0})
    names = read_sheet(EXD, "BNpcName", source_columns={0})
    names_all = names
    by_text = {}
    for rid, row in names.rows.items():
        by_text.setdefault(row.get("Column0"), []).append(rid)
    out = []
    for b in battles:
        qid = b["questId"]
        quest = json.loads((QUESTS / f"{qid}.json").read_text(encoding="utf-8"))
        level = max(1, quest["requirements"].get("classJobLevel") or 1)
        target = objective_target(b["win"]["text"])
        rows_with_target = sorted(by_text.get(target, []))
        enemies = []
        for e in b["enemies"]:
            p = e["param"]
            boss = p == "INIT_POP_BOSS"
            if p.startswith("INIT_POP_01_") or p == "INIT_POP_01":
                wave = 1
            elif p.startswith("INIT_POP_02_") or boss:
                wave = 2
            else:
                wave = 1  # INIT_POP_A/B/C: no group in the name -> one group
            if e["bNpcNameId"]:
                name_id, display = e["bNpcNameId"], e["tcName"]
                basis = "presumed: the only BNpcName row whose text equals the duty's own objective text 「%s」 (%s)" % (b["win"]["text"], e["evidence"])
                status = "presumed"
            elif len({c["tcName"] for c in e["bNpcNameCandidates"]}) == 1 and e["bNpcNameCandidates"] and \
                    e["bNpcNameCandidates"][0]["tcName"] == target:
                ids = sorted(c["bNpcNameId"] for c in e["bNpcNameCandidates"])
                name_id, display = ids[0], target
                basis = ("presumed: rows %s all read 「%s」, the duty's objective text; displayed text is the same for every row, "
                         "row not determined (lowest id carried)" % ("/".join(map(str, ids)), target))
                status = "presumed-row-ambiguous"
            elif e["bNpcNameCandidates"]:
                c = e["bNpcNameCandidates"][0]
                name_id, display = c["bNpcNameId"], c["tcName"]
                basis = "名稱未確認: candidate only (%s); shown as the candidate with this label, not as fact" % e["evidence"]
                status = "unconfirmed-candidate"
            else:
                rows = [r for r in rows_with_target]
                name_id, display = (rows[0] if rows else 0), target
                basis = ("名稱未確認: no BNpcName link for BNpcBase %d; the duty's objective text 「%s」 names them; %d BNpcName rows read 「%s」 (%s), "
                         "row not determined (lowest id carried)" % (e["bNpcBaseId"], b["win"]["text"], len(rows), target,
                                                                      "/".join(map(str, rows[:12])) + ("..." if len(rows) > 12 else "")))
                status = "unconfirmed-objective-text"
            if name_id:
                assert names.rows[name_id]["Column0"] == display, (qid, p, name_id, display)
            enemies.append({"param": p, "levelId": e["levelId"], "bNpcBaseId": e["bNpcBaseId"], "bNpcNameId": name_id,
                            "displayName": display, "nameStatus": status, "nameBasis": basis, "wave": wave, "boss": boss,
                            "position": e["position"], "yaw": e["yaw"], "modelChara": e["identity"]["modelChara"],
                            "scale": e["identity"]["scale"], "bnpcCustomize": e["identity"]["bnpcCustomize"],
                            "npcEquip": e["identity"]["npcEquip"], "placementBasis": e["placementBasis"]})
        waves = sorted({e["wave"] for e in enemies})
        wave_list = [{"wave": w, "trigger": "battle-start" if w == waves[0] else "previous-wave-defeated",
                      "members": [e["param"] for e in enemies if e["wave"] == w],
                      "basis": "param name group (INIT_POP_%02d_*)" % w if any(e["param"].startswith("INIT_POP_0") for e in enemies)
                      else "no group in the param names: all placements in one group"} for w in waves]
        # Win: the objective names one target; when the boss carries that name it is the boss, else every placement.
        win_params = [e["param"] for e in enemies if e["boss"]] or [e["param"] for e in enemies]
        ally = None
        if b["allies"]:
            a = b["allies"][0]
            ally_names = {c["tcName"] for c in a["bNpcNameCandidates"]}
            ally = {"param": a["param"], "levelId": a["levelId"], "bNpcBaseId": a["bNpcBaseId"],
                    "displayName": next(iter(ally_names)) if len(ally_names) == 1 else None,
                    "nameBasis": "rows %s all read the same text; FACE_GRAPHIC/BATTLETALK keys name him; BNpcName row not determined" %
                                 "/".join(str(c["bNpcNameId"]) for c in a["bNpcNameCandidates"]),
                    "position": a["position"], "yaw": a["yaw"], "bnpcCustomize": a["identity"]["bnpcCustomize"],
                    "npcEquip": a["identity"]["npcEquip"], "role": "damage",
                    "kit": "plain attacker: the QuestBattle params hold no action row for him (the battle talk SQ_02_03 says he heals; "
                           "no heal row exists in the params, so no heal is given)",
                    "rules": "companion rules (same auto-cast and AI movement as the field companions; job picked by CompanionPlanner for role damage, not from source)"}
        talk = []
        not_emitted = []
        speaker = "桑克瑞德" if any(t["key"].startswith("THANCRED") for t in b["battleTalk"]) else None
        boss_param = next((e["param"] for e in enemies if e["boss"]), None)
        for t in b["battleTalk"]:
            k = t["key"]
            trig = None
            if "_SQ_01_" in k:
                trig = "wave:1"
            elif "_SQ_02_" in k:
                trig = "wave:2"
            elif k.endswith("_SQ_HP15") and boss_param:
                trig = "hp:%s:%s" % (boss_param, HP_LINE)
            elif k.endswith("PLAYER_ALMOST_DOWN"):
                trig = "player-hp:%s" % ALMOST_DOWN
            if trig:
                talk.append({"key": k, "text": t["text"], "speaker": speaker, "trigger": trig})
            else:
                why = ("its group (SQ_03, 「增援」) has no placement in the data, so it is never spawned" if "_SQ_03_" in k
                       else "the key gives no trigger (numbered line only); timing not in local data")
                not_emitted.append({"key": k, "text": t["text"], "reason": why})
        cuts = []
        for k, v in sorted(b["otherParams"].items()):
            if not k.startswith("CUT_SCENE_"):
                continue
            n = int(k.rsplit("_", 1)[1])
            cuts.append({"define": k, "cutsceneId": v, "path": cut.rows[v]["Column0"], "play": "battle-start" if n == 1 else "after-win",
                         "basis": "inferred from the define number (QuestBattle script not in local data; scripts index has no questbattle Lua); "
                                  "no subtitle export (data/story/cutscenes has no file for this id)"})
        # Start: beside the ally; else 12 m from the first wave towards the nearest type-5 marker of the battle territory.
        first = [e for e in enemies if e["wave"] == waves[0]]
        cx = sum(e["position"][0] for e in first) / len(first)
        cy = sum(e["position"][1] for e in first) / len(first)
        cz = sum(e["position"][2] for e in first) / len(first)
        if ally:
            start = {"position": ally["position"], "yaw": ally["yaw"], "kind": "ally-level",
                     "basis": "adapted: no start position in the data; the player starts at the party NPC's Level row %d" % ally["levelId"]}
        else:
            markers = [m for m in b["markerLevels"].values() if m.get("type") == 5 and m.get("territory") == b["territoryTypeId"]]
            mk = min(markers, key=lambda m: (m["x"] - cx) ** 2 + (m["z"] - cz) ** 2) if markers else None
            dx, dz = ((mk["x"] - cx), (mk["z"] - cz)) if mk else (0.0, 1.0)
            d = math.hypot(dx, dz) or 1.0
            # Never at or past the marker (2026-12-05, QB18): Level 4163982 is 8.1 m from the golem and sits on a rock; 12 m put the
            # start 3.9 m beyond it in a closed 116-cell pocket (no walk route to the golem, no chest-height sight), so the duty stalled.
            # Go at most halfway to the marker (2 m short of it was tried first: 6.1 m still grounded on the same rock, since the server
            # stands a start on the highest floor up to 3 m above). Checked by the story check (floods both ways between start and group).
            reach = min(12.0, d / 2.0) if mk else 12.0
            pos = [round(cx + dx / d * reach, 3), round(cy, 3), round(cz + dz / d * reach, 3)]
            start = {"position": pos, "yaw": round(math.atan2(-dx, -dz), 4), "kind": "marker-offset",
                     "basis": "adapted: no start position in the data; %s m from the first group towards %s%s" %
                              (("12" if reach == 12.0 else "%.1f" % reach), ("type-5 marker Level %d" % mk["levelId"] if mk else "+Z"),
                               "" if reach == 12.0 else " (halfway to the marker, which is %.1f m away)" % d)}
        not_used = list(b["missing"])
        for m, v in b["mechanics"].items():
            not_used.append("%s (%s %d %s): defined in the QuestBattle params, but when it is used is not in local data; not given to the enemy" %
                            (m, v["sheet"], v["id"], v["tcName"]))
        out.append({
            "questId": qid, "questName": b["questName"], "questBattleId": b["questBattleId"], "territoryTypeId": b["territoryTypeId"],
            "territoryTypeName": b["territoryTypeName"], "hostBg": b["bakedScene"], "launchTodoIndex": b["launchTodoIndex"],
            "resultTodoIndex": b["todoIndex"], "yesNoScene": b["launch"]["yesNoScene"], "yesNoTitle": b["launch"]["yesNoTitle"],
            "launchNote": b["launch"]["note"],
            "level": level, "levelBasis": "quest level %d with the field monster rule (FieldMonsterRules, reference-derived scaling); "
                                          "QuestBattle header value %s (level sync?) unverified and not used" % (level, b["questBattleHeader"]["values"][2]),
            "adapted": True,
            "label": "改編 (adapted): placements, models and objective text from local data; waves, start point, timer (none), AI and "
                     "lose/retry rule are not from source",
            "start": start, "waves": wave_list, "enemies": enemies,
            "win": {"params": win_params, "text": b["win"]["text"], "textKey": b["win"]["textKey"],
                    "basis": "objective text names the target" + (" (the boss)" if any(e["boss"] for e in enemies) else "; every placement must fall (adapted)")},
            "lose": {"kind": "player-ko", "retry": "talk to the launch NPC again; no penalty (no-chore)", "basis": "adapted (lose rule not in local data)"},
            "timeLimitSeconds": None,
            "timeLimitNote": "QuestBattle header value %s may be a limit (unit unverified); no timer is shown or enforced" % b["questBattleHeader"]["values"][1],
            "ally": ally, "talk": talk, "talkNotEmitted": not_emitted, "cutscenes": cuts, "notUsed": not_used,
            "sources": ["data/story/msq/quest-battles.json (QuestBattle %d params, Level rows, quest text)" % b["questBattleId"],
                        "data/story/scenes/%d.json (YesNoQuestBattle scene %d)" % (qid, b["launch"]["yesNoScene"]),
                        "TC sheets Cutscene, BNpcName (installed, read-only)"],
        })
    # ---- generic battles (tools/story/qb_generic.py): every other Realm Reborn QuestBattle whose placements resolve from local data
    survey = json.loads(SURVEY.read_text(encoding="utf-8"))
    served = {v["territoryId"]: v["served"] for v in json.loads(SERVED.read_text(encoding="utf-8"))["territories"].values()}
    done = {b["questBattleId"] for b in out}
    gen_rows = [r for r in survey["battles"] if r["questBattleId"] not in done]
    cut_ids = {v for r in gen_rows for v in r.get("cutscenes", {}).values()}
    cut_all = read_sheet(EXD, "Cutscene", row_ids=cut_ids | {0}, source_columns={0})
    bases_all = read_sheet(EXD, "BNpcBase")
    ctx = {"names": names_all, "bases": bases_all, "cut": cut_all}
    unresolved = []
    for r in gen_rows:
        head = {"questId": r["questId"], "questName": r["questName"], "order": r["order"], "questBattleId": r["questBattleId"],
                "territoryTypeId": r["territoryTypeId"], "expansion": r["expansion"]}
        if r["expansion"] != 0:
            unresolved.append({**head, "reason": "outside the A Realm Reborn scope of this pass (expansion %d)" % r["expansion"]})
            continue
        if r["territoryTypeId"] is None or "placements" not in r:
            unresolved.append({**head, "reason": "; ".join(r["missing"][:1])})
            continue
        if not r["baked"]:
            unresolved.append({**head, "reason": "bg pack %s is not baked" % r["bgKey"]})
            continue
        if served.get(r["territoryTypeId"]) != "field" and r["bgKey"] not in {k for k, v in
                json.loads(SERVED.read_text(encoding="utf-8"))["territories"].items() if v["served"] == "field"}:
            unresolved.append({**head, "reason": "host pack %s is not served as a field" % r["bgKey"]})
            continue
        quest = json.loads((QUESTS / f"{r['questId']}.json").read_text(encoding="utf-8"))
        scenes = json.loads((PROJECT / f"data/story/scenes/{r['questId']}.json").read_text(encoding="utf-8"))
        text = {e["key"]: e["text"] for v in quest["text"].values() if isinstance(v, list) for e in v if isinstance(e, dict) and "key" in e}
        entry, why = qb_generic.build(r, ctx, quest, scenes, text)
        if entry is None:
            unresolved.append({**head, "reason": why})
            continue
        entry["order"] = r["order"]
        out.append(entry)
    doc = {"schemaVersion": 1, "rule": RULE, "generatedBy": "tools/story/build_quest_battle_adaptations.py", "date": "2026-12-05",
           "decision": "coordinator 2026-12-05: implement the quest battles as labelled adaptations from local data only (AGENTS.md adaptation rule)",
           "inputs": {str(SRC.relative_to(PROJECT)).replace("\\", "/"): sha(SRC), str(SURVEY.relative_to(PROJECT)).replace("\\", "/"): sha(SURVEY)},
           "unresolved": unresolved, "battles": out}
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for b in out:
        print(b["questId"], b["questBattleId"], "waves", [len(w["members"]) for w in b["waves"]], "win", b["win"]["params"],
              "ally", (b["ally"] or {}).get("displayName"), "talk", len(b["talk"]), "start", b["start"]["kind"],
              [(e["param"], e["bNpcNameId"], e["displayName"], e["nameStatus"]) for e in b["enemies"]][:3])


if __name__ == "__main__":
    main()
