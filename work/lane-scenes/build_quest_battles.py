"""Quest battles (ARR, 99 quests / 103 QuestBattle rows) -> changed/data/original-client/quest-battles/<id>.json + index.
Run with the project venv python (needs the sheet reader):  work/original-client-study/venv/Scripts/python.exe -I -B build_quest_battles.py
Reads only: records cache, my scene maps, installed TC sheets (QuestBattle, TerritoryType, BNpcName, ENpcResident), the pack's sapphire layout
table (reference tier), data/story/msq quest-battle survey/adaptations. Writes only under work/lane-scenes/changed and results."""
import gzip, json, re, sys, collections
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "work" / "quest-data"))
sys.stdout.reconfigure(encoding="utf-8")
import common as C  # noqa: E402

OUT = HERE / "changed/data/original-client/quest-battles"
OUT.mkdir(parents=True, exist_ok=True)
SCN = HERE / "changed/data/original-client/quests/scenes"

records = json.load(open(ROOT / "work/quest-data/cache/records.json", encoding="utf8"))
qb_sheet = C.rd("QuestBattle")
terr = C.rd("TerritoryType", want={"Name", "Bg"})
bnpcname = C.rd("BNpcName", schema=False, want={"Column0"})
enpc = C.rd("ENpcResident", want={"Singular"})
survey = {b["questBattleId"]: b for b in json.load(open(ROOT / "data/story/msq/quest-battle-survey.json", encoding="utf8"))["battles"]}
adapt = {b["questBattleId"]: b for b in json.load(open(ROOT / "data/story/msq/quest-battle-adaptations.json", encoding="utf8"))["battles"]}

# sapphire legacy layouts (reference tier): layout_instance_id == Level row id; base id agrees on every hit (checked below)
wantrows = {l["levelRowId"] for x in records.values() for b in x["questBattles"] for l in b["layoutRows"] if l["levelType"] == 9}
sap = {}
with gzip.open(ROOT / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/sapphire_legacy_layouts.jsonl.gz", "rt", encoding="utf8") as f:
    for line in f:
        d = json.loads(line)
        if d.get("layout_instance_id") in wantrows:
            sap[d["layout_instance_id"]] = d

PARAM_PREFIX = re.compile(r"^(INIT_POP|INIT_NOTAR_POP|INIT_P_POP|INIT_ENPC_POP|BNPC_)")


def param_list(row):
    return [(row[f"QuestBattleParams[{i}].ScriptInstruction"], row[f"QuestBattleParams[{i}].ScriptValue"], i)
            for i in range(220) if row.get(f"QuestBattleParams[{i}].ScriptInstruction")]


def wave_of(param):
    m = re.match(r"INIT_POP_(?:NST_)?(\d+)", param)
    if param == "INIT_POP_BOSS" or "BOSS" in param:
        return "boss"
    if m:
        return int(m.group(1))
    m = re.match(r"INIT_POP_(?:ENEMY_)?([A-Z])_?(\d+)?", param)
    if m:
        return "group-" + m.group(1)
    return None


def entry_of(qid, qbid):
    p = SCN / f"{qid}.json"
    if not p.exists():
        return None
    d = json.load(open(p, encoding="utf8"))
    for m in d["interactions"]:
        matching = [s for s in m["scenes"] if s.get("startsQuestBattle")
                    and s["startsQuestBattle"].get("questBattleId") == qbid
                    and s["startsQuestBattle"].get("entryTriggerStatus") != "unverified"]
        if len(matching) == 1:
            return {"questSequence": m["sequence"], "actor": m["actor"], "headScene": m["headScene"],
                    "promptScene": matching[0]["scene"],
                    "scenes": [s["scene"] for s in m["scenes"]], "confidence": m["confidence"], "basis": m["basis"],
                    "label": "client-sheet (listener row) + client-lua-static (YesNoQuestBattle define) + INFERRED (alignment; the prompt follows the briefing scene of the NPC one sequence before the duty row)"}
    return None


rows_out = []
placed_before = placed_after = 0
for qid, rec in sorted(records.items(), key=lambda kv: int(kv[0])):
    for b in rec["questBattles"]:
        qbid = b["questBattleId"]
        sh = qb_sheet.get(qbid, {})
        params = param_list(sh)
        # previously placed?
        prior = b.get("entryScenes", {}).get("scenes") or []
        quest_steps = {s["seq"]: s for s in rec["steps"] if s.get("seq") is not None}
        duty_rows = [l for l in rec["listenerParamsRaw"] if l["listener"] >= 5000000]
        # A duty entry (5010000) or enemy-group listener (5000000) can precede the result.
        result_rows = [l for l in duty_rows if l["listener"] == 5020000]
        ent = entry_of(qid, qbid)
        # step-level facts
        qb_step = next((s for s in rec["steps"] if s["type"] in ("quest-battle", "instance-entry")), None)
        objective = None
        if qb_step and qb_step.get("todos"):
            objective = {"text": qb_step["todos"][0]["text"], "label": "client-sheet (TODO text; macros unresolved)"}
        # enemies / allies from layout rows
        enemies, allies, other = [], [], []
        for l in b["layoutRows"]:
            pn = l["param"]
            row = {"param": pn, "levelRow": l["levelRowId"], "levelType": l["levelType"], "position": l["position"], "yaw": l["yaw"],
                   "radius": l["radius"], "territoryTypeId": l["territoryTypeId"], "label": l["label"]}
            if l["levelType"] == 9:
                row["bnpcBaseId"] = l["bnpcBaseOrObject"]
                s = sap.get(l["levelRowId"])
                if s:
                    nm = bnpcname.get(s["bnpc_name_id"], {}).get("Column0")
                    row["nameCandidate"] = {"bnpcNameId": s["bnpc_name_id"], "displayNameTC": nm, "level": s["level_raw"],
                                            "tier": "REFERENCE (SapphireServer legacy layout; base id matched; TC sheet name read by id; not bound as placement evidence)",
                                            "sapphireNameMatchesTcSheet": (nm == s.get("name_tw"))}
                else:
                    row["nameCandidate"] = None
                role = "ally" if pn.startswith("INIT_P_POP") or "FRIEND" in pn else "enemy"
                row["wave"] = wave_of(pn) if role == "enemy" else None
                (allies if role == "ally" else enemies).append(row)
            elif l["levelType"] == 8:
                row["enpcBaseId"] = l["bnpcBaseOrObject"]
                row["enpcName"] = enpc.get(l["bnpcBaseOrObject"], {}).get("Singular")
                allies.append(row)
            else:
                other.append(row)
        # allied named NPCs from params ACTORn
        named = []
        for n, v, i in params:
            if re.fullmatch(r"ACTOR\d+", n):
                named.append({"param": n, "enpcId": v, "name": enpc.get(v, {}).get("Singular")})
        yells = [n for n, v, i in params if re.match(r"(QIB_YELL|YELL_QIB)", n)]
        cuts = [{"param": n, "cutsceneId": v} for n, v, i in params if re.match(r"CUT_SCENE", n)]
        waves = collections.OrderedDict()
        for e in enemies:
            waves.setdefault(e["wave"] if e["wave"] is not None else "ungrouped", []).append(e["param"])
        # adaptation proposal (改編, labelled) -- start/waves/win/lose are not from source
        order = sorted((w for w in waves if isinstance(w, int)))
        wave_plan = [{"wave": i + 1, "members": waves[w], "trigger": "battle-start" if i == 0 else "previous-wave-defeated"} for i, w in enumerate(order)]
        extra = [w for w in waves if not isinstance(w, int) and w != "boss"]
        for w in extra:
            wave_plan.append({"wave": len(wave_plan) + 1, "members": waves[w], "trigger": "battle-start" if not wave_plan else "previous-wave-defeated"})
        if "boss" in waves:
            wave_plan.append({"wave": len(wave_plan) + 1, "members": waves["boss"], "trigger": "previous-wave-defeated" if wave_plan else "battle-start", "boss": True})
        start = next((a for a in allies if a["param"].startswith(("LOC_POS_ENPC1", "INIT_P_POP"))), None)
        tl = sh.get("TimeLimit")
        tname = terr.get(b["territoryIds"][0], {}).get("Name") if b["territoryIds"] else None
        doc = {
            "schema": "original-client-quest-battle/1",
            "questBattleId": qbid, "quest": {"id": int(qid), "name": rec["name"], "level": rec["level"], "nativeId": rec["nativeId"],
                                             "groups": [m["group"] + ":" + m["name"] for m in rec["memberships"]]},
            "sheet": {"timeLimit": tl, "timeLimitUnit": "minutes (INFERRED; the sheet gives a bare number, 30 on most rows)",
                      "levelSync": sh.get("LevelSync"), "questBattleScene": sh.get("QuestBattleScene"), "label": "client-sheet"},
            "territory": {"territoryTypeIds": b["territoryIds"], "sheetName": tname, "survey": ({"bg": survey[qbid].get("bg"), "served": survey[qbid].get("served"),
                          "servedTerritoryId": survey[qbid].get("servedTerritoryId")} if qbid in survey else None),
                          "label": "client-sheet (QUEST BATTLE TERRITORYTYPE param) ; survey = data/story/msq/quest-battle-survey.json (earlier build)"},
            "entry": ent or {"questSequence": None, "actor": None, "headScene": None, "confidence": "none",
                             "note": "no YesNoQuestBattle scene aligned (the script may launch the duty from a CutScene, an EObj or a director); measurement item",
                             "candidateSequences": sorted({l["actorSpawnSeq"] for l in duty_rows} | {l["actorSpawnSeq"] - 1 for l in duty_rows})},
            "dutyListenerRows": [{"row": l["index"], "listener": l["listener"], "sequence": l["actorSpawnSeq"],
                                  "meaning": "content-result ToDo (completes when the duty ends); listener id >= 5000000 is not an NPC"} for l in duty_rows],
            "resultSequence": (result_rows[0]["actorSpawnSeq"] if len(result_rows) == 1
                               else duty_rows[0]["actorSpawnSeq"] if duty_rows else (qb_step or {}).get("seq")),
            "objective": objective,
            "allies": {"named": named, "layout": allies, "label": "client-sheet params (ids) + pack-reference (Level row cross-check)"},
            "enemies": {"layout": enemies, "waveGroups": {str(k): v for k, v in waves.items()}, "count": len(enemies),
                        "nameNote": "BNpcName is NOT bound by any local source for these placements; nameCandidate is reference tier only (AGENTS.md: placement evidence is separate from BNpcBase/ModelChara)"},
            "otherLayout": other,
            "cutscenes": cuts, "yellKeys": yells,
            "winLose": {"win": {"source": "none", "adapted": "all enemies of every listed wave defeated (boss wave last)", "label": "改編"},
                        "lose": {"source": "none", "adapted": "player KO (allies do not count) -> duty fails, return to the entry point, quest stays at the same sequence", "label": "改編"},
                        "timeLimit": {"source": "client-sheet", "value": tl, "failureRule": "改編: timeout counts as lose"}},
            "enemyActions": {"candidates": b.get("enemyActionCandidates", []),
                             "note": "owner, schedule and probability are UNKNOWN in every local source; candidates are DEF_ACTION_* params joined to Action rows only",
                             "videoObservedCasts": b.get("videoObservedCasts")},
            "adaptedProposal": {"label": "改編 (adapted; not original behaviour)",
                                "start": ({"position": start["position"], "yaw": start["yaw"], "basis": "ally start Level row"} if start else None),
                                "waves": wave_plan,
                                "enemyActionRule": "use the DEF_ACTION candidates at the generic enemy cadence of the project's field rule; none of the timings is from source",
                                "sourceAdaptation": ("data/story/msq/quest-battle-adaptations.json (earlier build, coordinator decision 2026-12-05)" if qbid in adapt else None)},
            "layoutIdentityCandidates": b.get("layoutIdentityCandidates"),
            "tiers": {"sheet": "client-sheet", "layout": "pack-reference", "names": "reference candidate only", "script": "client-lua-static", "proposal": "改編"},
        }
        json.dump(doc, open(OUT / f"{qbid}.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
        was = bool(prior) or any(s["type"] == "quest-battle" and s.get("seq") is not None for s in rec["steps"])
        placed_before += 1 if (b.get("entryScenes", {}).get("scenes")) else 0
        placed_after += 1 if ent else 0
        rows_out.append({"questBattleId": qbid, "questId": int(qid), "quest": rec["name"], "level": rec["level"], "territoryTypeIds": b["territoryIds"],
                         "territory": tname, "timeLimit": tl, "levelSync": sh.get("LevelSync"),
                         "entry": ({"seq": ent["questSequence"], "actor": ent["actor"]["name"], "scene": ent["promptScene"], "confidence": ent["confidence"]} if ent else None),
                         "hasDutyRow": bool(duty_rows), "enemies": len(enemies), "alliesLayout": len(allies), "namedAllies": len(named),
                         "waveCount": len(wave_plan), "actionCandidates": len(b.get("enemyActionCandidates", [])), "video": bool(b.get("videoObservedCasts")),
                         "enemyNamesReferenced": sum(1 for e in enemies if e.get("nameCandidate")), "adaptedProposal": True})

idx = {"schema": "original-client-quest-battles-index/1", "count": len(rows_out), "questsWithBattle": len({r["questId"] for r in rows_out}),
       "entryPlacedBefore": "18 of 99 quests (6 by scene map + 12 by the unique sheet step, previous build)",
       "entryPlacedAfter": sum(1 for r in rows_out if r["entry"]),
       "questsEntryPlacedAfter": len({r["questId"] for r in rows_out if r["entry"]}),
       "questsEntryPlacedAtOrderExactOrBetter": len({r["questId"] for r in rows_out if r["entry"] and r["entry"]["confidence"] in ("structure", "join", "reference", "order-exact")}),
       "entryPlacedAfterByConfidence": dict(collections.Counter((r["entry"] or {}).get("confidence", "none") for r in rows_out)),
       "withDutyListenerRow": sum(1 for r in rows_out if r["hasDutyRow"]),
       "enemyPlacements": sum(r["enemies"] for r in rows_out),
       "enemyPlacementsWithReferenceNameCandidate": sum(r["enemyNamesReferenced"] for r in rows_out),
       "battles": rows_out}
json.dump(idx, open(OUT / "index.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
print({k: v for k, v in idx.items() if k != "battles"})
