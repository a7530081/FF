"""Quest index for every quest, and the class/job quest chains (docs/job-quests.md). Engineering data only.

Inputs (all local, derived from the installed TC data; nothing here reads the nj4h96 pack):
  data/story/quests/quests/<id>.json   per-quest record of EVERY quest (tools/story/build_msq.py --all-quests, same shape as data/story/msq/quests)
  data/story/scenes/index*.json, scene-hints*.json    decoded client scripts (tools/story/build_quest_scenes.py [--all-nonmsq])
  data/story/quests/scene-map.json, enemy-bindings.json   (build_scene_map.py --all, build_enemy_bindings.py --quests-dir ...)
  data/jobs/generated/index.json (+ <job>/actions.json, traits.json)   verified unlock joins of the 31 combat jobs
  TC sheets via tools/story/_msq_schema (ClassJob, TerritoryType) and tools/job_audit (Action.UnlockLink, Trait.Quest)
  data/territories/served-index.json, state/conversion-cache/territories/*/spawns/spawns.json   served territories and placed monsters
  data/jobs/job-quests.json, data/jobs/reference/acquisition-audit.json   the job-quest data the server loads today and the gate audit

Outputs:
  data/story/quests-index.json          one row per quest
  data/story/jobquests/<ABBR>.json      ordered chain per class/job, + index.json
  evidence/story/job-quests-build.json  counts, checks, calibration

The runnable classification is a Python MIRROR of the blocking rules in src/Reimagined.Runs/StoryQuests.cs (StoryBook.Compile); it
is not the server's output. It is calibrated against the published main-scenario coverage table (docs/main-scenario.md 6.6).
Usage: py -3 -B tools/story/build_class_job_quests.py
"""
from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "tools/story"))
sys.path.insert(0, str(PROJECT / "tools/job_audit"))
import build_msq as M  # noqa: E402  (sheet readers only)

QUESTS = PROJECT / "data/story/quests/quests"
SCENES = PROJECT / "data/story/scenes"
OUT_INDEX = PROJECT / "data/story/quests-index.json"
OUT_JOB = PROJECT / "data/story/jobquests"
EVID = PROJECT / "evidence/story/job-quests-build.json"
JOB_GENRE_RANGE = range(154, 196)  # combat class/job genres 劍術士任務 .. 青魔道士任務 (checked against the quests' own class columns)
DOH_DOL_GENRES = range(163, 174)
ROLE_QUEST_GENRES = range(214, 231)
SOUL_CRYSTAL = re.compile(r"魂晶")
KILL_KINDS = {"BNpcBase"}


def jload(p):
    with open(p, encoding="utf8") as f:
        return json.load(f)


def main():
    # ---------------------------------------------------------------- sheets
    cjob = M.rd("ClassJob", schema=False, want={"Column0", "Column1"})
    tt = M.rd("TerritoryType")
    jg = M.rd("JournalGenre", schema=False)
    from _skilldefs_sheets import DEFAULT_SCHEMAS, DEFAULT_TABLES, load as load_sheet
    actions = load_sheet(DEFAULT_TABLES, "Action", DEFAULT_SCHEMAS)
    traits = load_sheet(DEFAULT_TABLES, "Trait", DEFAULT_SCHEMAS)
    item_names = M.rd("Item", schema=False, want={"Column9"})
    abbr_of = {i: r["Column1"] for i, r in cjob.items()}
    name_of = {i: r["Column0"] for i, r in cjob.items()}
    id_of_abbr = {v: k for k, v in abbr_of.items() if v}

    # ---------------------------------------------------------------- records
    records = {}
    for p in sorted(QUESTS.glob("*.json"), key=lambda x: int(x.stem)):
        d = jload(p)
        records[d["id"]] = d
    print("records", len(records), file=sys.stderr)

    # ---------------------------------------------------------------- unlock joins (Action.UnlockLink, Trait.Quest)
    act_unlock = collections.defaultdict(list)   # questId -> actions
    act_unlock_unresolved = collections.Counter()
    for aid, r in actions.rows.items():
        link = r.get("UnlockLink") or 0
        cj = r.get("ClassJob") or 0
        if link <= 0 or r.get("IsPvP") or cj not in abbr_of or not (1 <= cj <= 42):
            continue
        if link in records:
            act_unlock[link].append({"id": aid, "name": r.get("Name"), "classJob": abbr_of[cj], "level": r.get("ClassJobLevel"),
                                     "isPlayerAction": bool(r.get("IsPlayerAction"))})
        else:
            act_unlock_unresolved[abbr_of[cj]] += 1
    trait_unlock = collections.defaultdict(list)
    trait_unlock_unresolved = 0
    for tid, r in traits.rows.items():
        qid = r.get("Quest") or 0
        if qid <= 0:
            continue
        cj = r.get("ClassJob") or 0
        if qid in records:
            trait_unlock[qid].append({"id": tid, "name": r.get("Name"), "classJob": abbr_of.get(cj), "level": r.get("Level")})
        else:
            trait_unlock_unresolved += 1
    gen = jload(PROJECT / "data/jobs/generated/index.json")["jobs"]
    gen_by_abbr = {j["abbr"]: j for j in gen}
    # cross-check against the verified generated catalogs (combat jobs): every generated unlockQuest link is in the sheet join
    gen_pairs, gen_trait_pairs = set(), set()
    for j in gen:
        base = PROJECT / "data/jobs/generated" / j["abbr"]
        if (base / "actions.json").exists():
            for a in jload(base / "actions.json")["actions"]:
                uq = a["sheet"].get("unlockQuest")
                if uq:
                    gen_pairs.add((a["id"], uq["id"]))
        if (base / "traits.json").exists():
            for t in jload(base / "traits.json")["traits"]:
                if t["sheet"].get("quest"):
                    gen_trait_pairs.add((t["id"], t["sheet"]["quest"]["id"]))
    sheet_pairs = {(a["id"], q) for q, lst in act_unlock.items() for a in lst}
    # actions whose Action.ClassJob is 0/-1 (replacement or result actions such as ninjutsu) are in the verified generated catalogs only
    gen_only = 0
    for j in gen:
        base = PROJECT / "data/jobs/generated" / j["abbr"]
        if not (base / "actions.json").exists():
            continue
        for a in jload(base / "actions.json")["actions"]:
            uq = a["sheet"].get("unlockQuest")
            if uq and (a["id"], uq["id"]) not in sheet_pairs and uq["id"] in records and not any(x["id"] == a["id"] for x in act_unlock[uq["id"]]):
                act_unlock[uq["id"]].append({"id": a["id"], "name": a["name"], "classJob": j["abbr"], "level": a["sheet"].get("unlockLevel"), "isPlayerAction": bool(a["flags"].get("isPlayerAction")),
                                             "basis": "generated catalog (Action.ClassJob 0/-1 in the sheet)"})
                gen_only += 1
    sheet_trait_pairs = {(t["id"], q) for q, lst in trait_unlock.items() for t in lst}

    # ---------------------------------------------------------------- scene facts
    manifests = {}
    for name in ("index.json", "index-nonmsq.json"):
        for m in jload(SCENES / name)["quests"]:
            manifests[m["id"]] = m
    cut_calls = {}
    for name in ("scene-hints.json", "scene-hints-nonmsq.json"):
        for h in jload(SCENES / name)["quests"]:
            cut_calls[h["id"]] = sum(s.get("kinds", {}).get("cutscene", 0) for s in h["scenes"])
    smap = jload(PROJECT / "data/story/quests/scene-map.json")["quests"]
    ebind = jload(PROJECT / "data/story/quests/enemy-bindings.json")["quests"]
    adapted = {b["questId"]: b for b in jload(PROJECT / "data/story/msq/quest-battle-adaptations.json")["battles"]}

    # ---------------------------------------------------------------- served territories and placed monsters
    served_idx = jload(PROJECT / "data/territories/served-index.json")["territories"]
    served_ids = {v["territoryId"] for v in served_idx.values() if v.get("served")}
    served_bg = {k: v["territoryId"] for k, v in served_idx.items() if v.get("served")}
    placed = collections.defaultdict(set)  # served territory -> BNpcName ids placed by the baked spawn tables
    spawn_files = 0
    for sf in (PROJECT / "state/conversion-cache/territories").glob("*/spawns/spawns.json"):
        sd = jload(sf)
        spawn_files += 1
        for g in sd.get("groups", []):
            placed[sd["territory"]["territoryType"]].add(g["bnpcName"]["id"])

    def serve(territory):
        if territory in served_ids:
            return territory
        r = tt.get(territory)
        if not r or not r.get("Bg") or r.get("TerritoryIntendedUse") == 9:
            return None
        return served_bg.get(r["Bg"].rsplit("/", 1)[-1])

    # ---------------------------------------------------------------- classification (mirror of StoryBook.Compile blocking rules)
    def bound_status(b, todo_text):
        """Policy status of one enemy-bindings.json entry: strict / drift / presumed / unbound."""
        st = b.get("status")
        if st == "name-bound-reference":
            return "strict"
        if st == "name-bound-reference-position-drift":
            return "drift"
        if st == "unresolved" and b.get("candidateKind") == "single-consistent":
            cands = [c for c in b.get("candidates", []) if c.get("bnpcNameId") is not None]
            if len({c["bnpcNameId"] for c in cands}) == 1 and cands[0]["name"] and cands[0]["name"] in todo_text:
                return "presumed"
        return "unbound"

    def classify(q):
        """-> (category, reason, kills) ; category 'runnable' when no rule blocks the quest."""
        qid = q["id"]
        obj = q["objectives"]
        issuer, target = q["issuer"], q["target"]
        kills = []
        content_notes = [f"QuestBattle {b['questBattleId']}" for b in q["content"]["questBattles"]] + \
                        [f"instance {c.get('name', '')}" for c in q["content"]["instanceContent"]]
        enemies = q["enemies"]
        bfile = (ebind.get(str(qid)) or {}).get("enemies", {})
        first = None

        def note(cat, reason):
            nonlocal first
            if first is None:
                first = (cat, reason)

        if "placement" not in issuer or serve(issuer["placement"]["territoryId"]) is None:
            note("territory", f"issuer {issuer.get('name')} stands in a territory that is not built on the server")
        steps_255 = any(t["completesSeq"] == 255 for t in obj["todos"])
        if "placement" not in target and not steps_255:
            note("territory", "turn-in target has no served placement")
        for todo in obj["todos"]:
            levels = todo["levelDetails"]
            targets = todo["targets"]
            kinds = {t["kind"] for t in targets}
            miss = next((l for l in levels if serve(l["territoryId"]) is None), None)
            text = todo.get("text", "")
            if "special" in kinds:
                pseudo = next(t["id"] for t in targets if t["kind"] == "special")
                if pseudo == 5020000 and not content_notes and any(serve(l["territoryId"]) for l in levels):
                    continue  # territory entry: a travel step
                if pseudo == 5020000 and qid in adapted and adapted[qid]["resultTodoIndex"] == todo["index"]:
                    continue  # qb-adapt-v1: adapted quest battle (the 3 main-scenario battles)
                if pseudo == 5020000 and not content_notes:
                    note("territory", "territory entry: territory not built")
                elif pseudo == 5020000:
                    note("quest-battle", "instanced battle " + ", ".join(content_notes) + ": no run route (adaptation present only for the 3 MSQ battles)")
                elif pseudo == 5010000:
                    note("instance", "instance " + ", ".join(content_notes) + ": territory not built")
                else:  # 5000000 enemy group: needs every ENEMY# instance bound with a served position
                    ok = bool(enemies)
                    for e in enemies:
                        li = e.get("layoutInstanceId")
                        if not li:
                            continue
                        b = bfile.get(e["instruction"])
                        src_t = e.get("territory") or ((b or {}).get("territory") or {}).get("id")
                        if (e.get("bnpcNameId") or (b and bound_status(b, text) != "unbound")) and (not src_t or serve(src_t) is None):
                            note("enemy-not-placed", f"ENEMY# instance {li} has no position on a served territory")
                        if e.get("bnpcNameId"):
                            kills.append({"todo": todo["index"], "instruction": e["instruction"], "status": "strict", "basis": "record: exact layout instance in a baked spawn list", "name": e.get("name")})
                        elif b and bound_status(b, text) != "unbound":
                            kills.append({"todo": todo["index"], "instruction": e["instruction"], "status": bound_status(b, text), "name": b.get("tcName")})
                        else:
                            kills.append({"todo": todo["index"], "instruction": e["instruction"], "status": "unbound"})
                            ok = False
                    if not ok:
                        note("kill-unbound", "quest enemy group: ENEMY# instances have no BNpcName binding")
                continue
            if "BNpcBase" in kinds:
                base_ids = {t["id"] for t in targets if t["kind"] == "BNpcBase"}
                cands = [c for e in enemies if e.get("bnpcBaseId") in base_ids for c in e.get("bnpcNameCandidates", [])]
                # kills of one ToDo: record statuses
                ext = [b for b in bfile.values() if bound_status(b, text) != "unbound" and (b.get("bnpcBaseId") in (0, None) or b.get("bnpcBaseId") in base_ids)]
                inst = [e for e in enemies if e.get("layoutInstanceId")]
                territory = next((serve(l["territoryId"]) for l in levels if serve(l["territoryId"]) is not None), None)
                kill = {"todo": todo["index"], "baseIds": sorted(base_ids), "text": text}
                if "EObj" in kinds and inst:
                    ok = True
                    for e in inst:
                        b = bfile.get(e["instruction"])
                        if e.get("bnpcNameId"):
                            kill.setdefault("instances", []).append({"instruction": e["instruction"], "status": "strict", "name": e.get("name")})
                        elif b and bound_status(b, text) != "unbound":
                            kill.setdefault("instances", []).append({"instruction": e["instruction"], "status": bound_status(b, text), "name": b.get("tcName")})
                        else:
                            kill.setdefault("instances", []).append({"instruction": e["instruction"], "status": "unbound"})
                            ok = False
                    kill["status"] = "spawn-on-arrival-" + ("bound" if ok else "unbound")
                    if not ok:
                        note("kill-unbound", f"kill target unbound: ENEMY# layout instances (BNpcBase {sorted(base_ids)}) have no BNpcName (quest LGB layer)")
                elif miss is not None:
                    kill["status"] = "territory-not-built"
                    note("territory", f"territory {miss['territoryId']} ({miss['territoryName']}) is not built on the server")
                elif ext:
                    def b_name(b):
                        if bound_status(b, text) == "presumed":
                            c = next(c for c in b["candidates"] if c.get("bnpcNameId") is not None)
                            return (c["bnpcNameId"], c["name"])
                        return (b.get("bnpcNameId"), b.get("tcName"))
                    names = {b_name(b) for b in ext}
                    kill["status"] = bound_status(ext[0], text)
                    kill["name"] = b_name(ext[0])[1]
                    if len(names) != 1:
                        kill["status"] = "unbound"
                        note("kill-unbound", f"kill target ambiguous in enemy-bindings: {len(names)} BNpcNames")
                    elif territory is None or next(iter(names))[0] not in placed.get(territory, ()):
                        note("enemy-not-placed", f"BNpcName {next(iter(names))[0]} is not placed in the served field")
                elif len(cands) != 1 or cands[0]["name"] not in text:
                    kill["status"] = "unbound"
                    kill["candidates"] = len(cands)
                    note("kill-unbound", f"kill target unbound: BNpcBase {sorted(base_ids)} has {len(cands)} BNpcName candidates, none confirmed by the ToDo text")
                else:
                    kill["status"] = "presumed"
                    kill["name"] = cands[0]["name"]
                    kill["bnpcName"] = cands[0]["bnpcNameId"]
                    if territory is None or cands[0]["bnpcNameId"] not in placed.get(territory, ()):
                        note("enemy-not-placed", f"BNpcName {cands[0]['bnpcNameId']} {cands[0]['name']} is not placed in the served field")
                kills.append(kill)
                continue
            if not (kinds & {"ENpcResident", "EObj", "Aetheryte"}) and not levels:
                note("other", "no ToDo target or Level placement in local data")
                continue
            if miss is not None:
                note("territory", f"territory {miss['territoryId']} ({miss['territoryName']}) is not built on the server")
            elif any(not any(l["object"] == t["id"] for l in levels) and len(levels) != 1 for t in targets if t["kind"] in ("ENpcResident", "EObj", "Aetheryte")):
                note("other", "a target has no Level placement")
        return (first or ("runnable", None)) + (kills,)

    # ---------------------------------------------------------------- index rows
    class_genre_of = {}
    for g, r in jg.items():
        n = r.get("Column3", "")
        if n.endswith("任務") and g in JOB_GENRE_RANGE or g in DOH_DOL_GENRES:
            class_genre_of[g] = n
    index_rows = []
    cls_cache = {}
    for qid, q in records.items():
        rq = q["requirements"]
        rw = q["rewards"]
        iss = q["issuer"]
        ip = iss.get("placement") or {}
        row = {
            "id": qid, "nativeId": q["nativeId"], "name": q["name"],
            "genreId": q["journal"]["genreId"], "genre": q["journal"]["genre"], "category": q["journal"]["category"], "section": q["journal"]["section"],
            "expansion": q["expansion"]["name"], "inMsq": bool(q.get("inMsq")),
            "level": rq["classJobLevel"],
            "classJob": {"category": rq["classJobCategory"]["name"], "category1": (rq["classJobCategory1"] or {}).get("name"),
                         "required": ({"id": rq["classJobRequired"], "abbr": abbr_of.get(rq["classJobRequired"])} if rq["classJobRequired"] else None),
                         "startClassVariant": (rq["startClassVariant"] or {}).get("name")},
            "previousQuests": [p["id"] for p in rq["previousQuests"]], "previousQuestJoin": rq["previousQuestJoinMeaning"],
            "questLock": rq["questLock"],
            "issuer": {"id": iss["id"], "name": iss["name"], "territoryId": ip.get("territoryId"), "territoryName": ip.get("territoryName"), "levelId": ip.get("levelId")},
            "reward": {"gil": rw["gil"], "expFactor": rw["expFactor"], "expNote": "ExpFactor only; the EXP amount needs the ParamGrow formula (not mapped)",
                       "items": [{"itemId": i.get("itemId"), "name": i.get("name"), "count": i.get("count")} for i in rw["items"] if "itemId" in i],
                       "optionalItems": [{"itemId": i["itemId"], "name": i["name"], "count": i["count"]} for i in rw["optionalItems"]],
                       "action": rw["action"], "emote": rw["emote"], "generalActions": rw["generalActions"], "unlocks": [u.get("name") or u.get("instruction") for u in rw["unlocks"]]},
            "unlocks": {"actions": act_unlock.get(qid, []), "traits": trait_unlock.get(qid, [])},
            "script": qid in manifests, "scenes": manifests[qid]["scenes"] if qid in manifests else 0,
            "cutsceneCalls": cut_calls.get(qid, 0), "cutsceneParams": len(q["cutscenes"]),
            "questBattles": [b["questBattleId"] for b in q["content"]["questBattles"]],
            "instances": [{"instanceContentId": c["instanceContentId"], "name": c.get("name")} for c in q["content"]["instanceContent"]],
            "sceneMap": (smap.get(str(qid)) or {}).get("basis") if (smap.get(str(qid)) or {}).get("complete") else ("incomplete" if str(qid) in smap else None),
        }
        index_rows.append(row)
    for r in index_rows:
        r["unlocks"]["job"] = next((j["abbr"] for j in gen if j.get("unlockQuestId") == r["id"]), None)
        r["unlocks"]["soulCrystalItemId"] = next((j["soulCrystalItemId"] for j in gen if j.get("unlockQuestId") == r["id"] and j.get("soulCrystalItemId")), None)

    # ---------------------------------------------------------------- calibration on the main scenario
    calib, calib_route = collections.Counter(), collections.Counter()
    route = set(jload(PROJECT / "data/story/msq/chain.json")["routes"]["uldah"])
    for qid, q in records.items():
        if q.get("inMsq"):
            c = classify(q)[0]
            calib[c] += 1
            if qid in route:
                calib_route[c] += 1
    # ---------------------------------------------------------------- chains
    by_genre = collections.defaultdict(list)
    for qid, q in records.items():
        by_genre[q["journal"]["genreId"]].append(qid)
    genre_name = {g: jg[g]["Column3"] for g in jg}
    genre_of_class = {}
    for g in list(JOB_GENRE_RANGE):
        n = genre_name.get(g, "")
        cid = next((i for i, nm in name_of.items() if n == nm + "任務"), None)
        if cid:
            genre_of_class[cid] = g
    # verify genre -> class from the quests' own class columns
    verify = {}
    for cid, g in genre_of_class.items():
        cats = collections.Counter(records[q]["requirements"]["classJobRequired"] for q in by_genre[g])
        want = {cid, None, gen_by_abbr.get(abbr_of[cid], {}).get("parentId")}
        names = collections.Counter(records[q]["requirements"]["classJobCategory"]["name"] for q in by_genre[g])
        verify[abbr_of[cid]] = {"genre": g, "quests": len(by_genre[g]), "classJobRequired": dict(cats), "categoryNames": dict(names),
                                "ok": set(cats) <= {cid, None, gen_by_abbr.get(abbr_of[cid], {}).get("parentId")}
                                and (name_of[cid] in names or 0)}
    audit = jload(PROJECT / "data/jobs/reference/acquisition-audit.json")
    jq_old = {q["questId"]: q for q in jload(PROJECT / "data/jobs/job-quests.json")["jobQuests"]}
    gate_rows = collections.defaultdict(set)
    for ab, e in audit["entities"].items():
        for r in e["rows"]:
            bq = r.get("boundQuest")
            if isinstance(bq, dict):
                gate_rows[bq["id"]].add(ab)

    job_files = {}
    chain_summary = []
    for cid in sorted(genre_of_class):
        abbr = abbr_of[cid]
        g = genre_of_class[cid]
        gj = gen_by_abbr.get(abbr)
        parent_abbr = gj.get("parentAbbr") if gj else None
        parent_id = id_of_abbr.get(parent_abbr) if parent_abbr else None
        phases = []
        if parent_id and parent_id in genre_of_class:
            phases.append(("class", genre_of_class[parent_id]))
        phases.append(("job" if parent_id else "class", g))
        members = []
        for ph, gg in phases:
            members += [(ph, gg, q) for q in by_genre[gg]]
        member_ids = {q for _, _, q in members}
        # topological order inside the chain (edges: previous quests that are chain members), tie-break (level, id)
        indeg = {q: [p for p in [pp["id"] for pp in records[q]["requirements"]["previousQuests"]] if p in member_ids] for _, _, q in members}
        phase_of = {q: ph for ph, _, q in members}
        order, left = [], set(member_ids)
        while left:
            ready = sorted((q for q in left if all(p not in left for p in indeg[q])), key=lambda q: (records[q]["requirements"]["classJobLevel"], q))
            if not ready:
                ready = sorted(left, key=lambda q: (records[q]["requirements"]["classJobLevel"], q))[:1]
            order.append(ready[0])
            left.discard(ready[0])
        unlock_q = gj.get("unlockQuestId") if gj else None
        crystal = gj.get("soulCrystalItemId") if gj else None
        chain = []
        counts = collections.Counter()
        for n, qid in enumerate(order):
            q = records[qid]
            rq = q["requirements"]
            cat, reason, kills = classify(q)
            counts[cat] += 1
            kind = "unlock" if qid == unlock_q else ("class" if phase_of[qid] == "class" else "job")
            ip, tp = q["issuer"].get("placement") or {}, q["target"].get("placement") or {}
            sm = smap.get(str(qid)) or {}
            same = [x for x in order if x != qid and records[x]["name"] == q["name"] and records[x]["requirements"]["classJobLevel"] == rq["classJobLevel"]]
            chain.append({
                "alternatives": same,
                "order": n, "phase": phase_of[qid], "kind": kind, "id": qid, "nativeId": q["nativeId"], "name": q["name"], "level": rq["classJobLevel"],
                "genre": q["journal"]["genre"], "previousQuests": [{"id": p["id"], "name": p["name"], "inChain": p["id"] in member_ids, "isMsq": p["isMsq"]} for p in rq["previousQuests"]],
                "previousQuestJoin": rq["previousQuestJoinMeaning"],
                "issuer": {"id": q["issuer"]["id"], "name": q["issuer"]["name"], "territoryId": ip.get("territoryId"), "territoryName": ip.get("territoryName"), "levelId": ip.get("levelId"), "position": ip.get("position"), "served": serve(ip["territoryId"]) if ip else None},
                "target": {"id": q["target"]["id"], "name": q["target"]["name"], "territoryId": tp.get("territoryId"), "territoryName": tp.get("territoryName"), "levelId": tp.get("levelId"), "position": tp.get("position"), "served": serve(tp["territoryId"]) if tp else None},
                "reward": {"gil": q["rewards"]["gil"], "expFactor": q["rewards"]["expFactor"], "items": [i for i in q["rewards"]["items"] if "itemId" in i], "optionalItems": q["rewards"]["optionalItems"], "action": q["rewards"]["action"]},
                "unlocks": {"actions": act_unlock.get(qid, []), "traits": trait_unlock.get(qid, []),
                            "job": abbr if qid == unlock_q else None,
                            "soulCrystal": ({"itemId": crystal, "name": item_names.get(crystal, {}).get("Column9"),
                                             "basis": "ClassJob soul crystal id (data/jobs/generated/index.json) for the job this quest unlocks; the Quest row grants it through otherReward (QuestRewardOther), not through Reward[]"}
                                            if crystal and qid == unlock_q else None),
                            "jobCertificate": q["rewards"]["otherReward"] if qid == unlock_q else None},
                "gatesInProjectJobQuests": qid in jq_old, "auditBoundBy": sorted(gate_rows.get(qid, [])),
                "objectives": q["objectives"], "kills": kills,
                "questBattles": q["content"]["questBattles"], "instances": [{"instanceContentId": c["instanceContentId"], "name": c.get("name"), "territoryId": c.get("territoryId")} for c in q["content"]["instanceContent"]],
                "enemies": q["enemies"], "itemsUsed": q["itemsUsed"], "cutscenes": q["cutscenes"], "questParams": q["questParams"],
                "scene": {"script": f"data/story/scenes/{qid}.json" if qid in manifests else None, "scenes": manifests[qid]["scenes"] if qid in manifests else 0,
                          "cutsceneCalls": cut_calls.get(qid, 0),
                          "map": {k: sm.get(k) for k in ("complete", "basis", "accept", "turnIn", "steps", "unassignedScenes")} if sm else None},
                "runnable": {"ok": cat == "runnable", "category": cat, "reason": reason, "basis": "python mirror of StoryBook.Compile blocking rules (not the server's output)"},
                "record": f"data/story/quests/quests/{qid}.json",
            })
        # gating quests of this class/job (audit bound quests whose owner is this entity) that are not in the chain
        doc = {"schemaVersion": 1, "generatedBy": "tools/story/build_class_job_quests.py",
               "classJob": {"id": cid, "abbr": abbr, "name": name_of[cid], "family": ("crafter" if 8 <= cid <= 15 else "gatherer" if 16 <= cid <= 18 else ("combat-class" if not parent_id and (not gj or gj["isBaseClass"]) else "combat-job")),
                            "parent": {"id": parent_id, "abbr": parent_abbr} if parent_id else None, "unlockQuestId": unlock_q, "soulCrystalItemId": crystal,
                            "genres": [{"id": gg, "name": genre_name[gg], "phase": ph} for ph, gg in phases]},
               "summary": {"quests": len(chain), "runnable": counts.get("runnable", 0), "blocked": {k: v for k, v in counts.items() if k != "runnable"},
                           "withKills": sum(1 for c in chain if c["kills"]), "withQuestBattle": sum(1 for c in chain if c["questBattles"] or c["instances"]),
                           "unlockingActions": sum(len(c["unlocks"]["actions"]) for c in chain), "unlockingTraits": sum(len(c["unlocks"]["traits"]) for c in chain),
                           "sceneMapComplete": sum(1 for c in chain if (c["scene"]["map"] or {}).get("complete")),
                           "scriptPresent": sum(1 for c in chain if c["scene"]["script"]),
                           "killObjectives": dict(collections.Counter(st for c in chain for k in c["kills"] for st in ([i["status"] for i in k["instances"]] if k.get("instances") else [k["status"]]))),
                           "alternativeQuests": sum(1 for c in chain if c["alternatives"])},
               "chain": chain}
        job_files[abbr] = doc
    OUT_JOB.mkdir(parents=True, exist_ok=True)
    for abbr, doc in job_files.items():
        (OUT_JOB / f"{abbr}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), "utf8")
        s = doc["summary"]
        chain_summary.append({"abbr": abbr, "name": doc["classJob"]["name"], "family": doc["classJob"]["family"], "parent": (doc["classJob"]["parent"] or {}).get("abbr"), **{k: s[k] for k in s}})
    (OUT_JOB / "index.json").write_text(json.dumps({"schemaVersion": 1, "jobs": chain_summary, "roleQuestGenres": [genre_name[g] for g in ROLE_QUEST_GENRES if g in genre_name]}, ensure_ascii=False, indent=1), "utf8")
    OUT_INDEX.write_text(json.dumps({"schemaVersion": 1, "generatedBy": "tools/story/build_class_job_quests.py", "quests": index_rows}, ensure_ascii=False, separators=(",", ":")), "utf8")

    # ---------------------------------------------------------------- gate coverage
    all_chain_ids = {c["id"] for d in job_files.values() for c in d["chain"]}
    gating = set(gate_rows)
    ev = {
        "records": len(records), "indexRows": len(index_rows), "withScript": sum(1 for r in index_rows if r["script"]),
        "unlockJoin": {"actionLinksResolved": len(sheet_pairs), "actionQuestsWithAction": len(act_unlock), "actionLinksUnresolvedByJob": dict(act_unlock_unresolved),
                       "traitLinksResolved": len(sheet_trait_pairs), "traitQuests": len(trait_unlock), "traitLinksUnresolved": trait_unlock_unresolved,
                       "generatedActionPairs": len(gen_pairs), "generatedPairsNotInSheetClassJobJoin": len(gen_pairs - sheet_pairs), "addedFromGeneratedCatalog": gen_only,
                       "generatedTraitPairs": len(gen_trait_pairs), "generatedTraitPairsMissingFromSheetJoin": sorted(gen_trait_pairs - sheet_trait_pairs)[:20]},
        "genreToClassVerification": verify,
        "gatingQuests": {"auditBoundDistinct": len(gating), "inJobQuestsJson": len(gating & set(jq_old)), "absentFromJobQuestsJson": len(gating - set(jq_old)),
                         "absentButInAClassJobChain": len((gating - set(jq_old)) & all_chain_ids), "absentAndNotInAnyChain": sorted((gating - set(jq_old)) - all_chain_ids),
                         "jobQuestsJsonQuests": len(jq_old), "jobQuestsJsonInChains": len(set(jq_old) & all_chain_ids), "jobQuestsJsonNotInChains": sorted(set(jq_old) - all_chain_ids)},
        "servedTerritories": sorted(served_ids), "spawnFiles": spawn_files,
        "calibrationMainScenario": {"allMsq1035": dict(calib), "uldahRoute": dict(calib_route), "uldahRouteQuests": len(route),
                                    "published (docs/main-scenario.md 6.6, server check output)": {"runnable": 250, "territory": 646, "quest-battle": 18, "kill-unbound": 34, "enemy-not-placed": 7, "instance": 21, "other": 7}}, "classJobChains": chain_summary,
    }
    EVID.parent.mkdir(parents=True, exist_ok=True)
    EVID.write_text(json.dumps(ev, ensure_ascii=False, indent=1), "utf8")
    print(json.dumps({k: ev[k] for k in ("records", "indexRows", "withScript", "unlockJoin", "gatingQuests", "calibrationMainScenario")}, ensure_ascii=False)[:3000])


if __name__ == "__main__":
    main()
