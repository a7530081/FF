"""Generator for data/original-client/duties/e27-2x-c (lane duty2x-c).
Reads only local data (catalog in the evidence pack, TC sheets via tools/job_audit/local_excel.py, quest projections).
Usage: python build_e27_2x_c.py <repo_root> <out_dir>
"""
import gzip, json, os, sys, glob, collections
from pathlib import Path

def main():
    if len(sys.argv) != 3:
        raise SystemExit("expected repository and empty scratch output folder")
    REPO = Path(sys.argv[1]).resolve()
    OUT = Path(sys.argv[2]).resolve()
    if OUT.exists() and any(OUT.iterdir()):
        raise SystemExit("output directory must be empty")
    sys.path.insert(0, str(REPO / "tools" / "job_audit"))
    from local_excel import read_sheet  # noqa: E402

    TC = Path(os.environ.get("E27_TC") or REPO.parent / "FINAL FANTASY XIV TC")
    TABLES = Path(os.environ.get("E27_EXD") or os.environ.get("TC_EXD") or TC / "素材提取/named_tables/exd").resolve()
    EV = REPO / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/"
    TRIALS = [63, 64, 65, 67, 68, 73, 74, 75, 76, 78, 80, 81, 82, 85]
    RAIDS = list(range(92, 112))
    OTHER_LANES = [6, 8, 11, 15, 16, 27, 32, 57, 58, 59, 60, 61, 72, 77, 79, 84, 830]
    EXISTING = [1, 2, 3, 4, 6, 8, 11, 15, 16, 27, 32, 56, 57, 58, 59, 60, 61, 66, 72, 77, 79, 84, 830]
    HELPER_MC = 480


    def rows(name):
        for line in gzip.open(EV / (name + ".jsonl.gz"), "rt", encoding="utf8"):
            yield json.loads(line)


    cat = {r["duty_id"]: r for r in rows("tw_duty_catalog")}
    cfc = read_sheet(TABLES, "ContentFinderCondition", row_ids=set(TRIALS + RAIDS))
    mem = read_sheet(TABLES, "ContentMemberType")
    names = read_sheet(TABLES, "BNpcName", source_columns={0})
    bases = read_sheet(TABLES, "BNpcBase")
    models = read_sheet(TABLES, "ModelChara")
    text_rows = collections.defaultdict(list)
    for rid, v in names.rows.items():
        text_rows[v["Column0"]].append(rid)

    tset = {cat[d]["territory_type_id"] for d in TRIALS + RAIDS}
    aggro = collections.defaultdict(list)
    for r in rows("boss_aggro_distances"):
        if r["territory_id"] in tset:
            aggro[r["territory_id"]].append(r)
    bossmod = collections.defaultdict(list)
    seen = set()
    for r in rows("bossmod_all_modules"):
        if r["group_type_normalized"] == "CFC" and r["group_id"] in set(TRIALS + RAIDS):
            k = (r["group_id"], r["module_class"], r["name_id"])
            if k not in seen:
                seen.add(k); bossmod[r["group_id"]].append(r)
    lode = collections.defaultdict(list)
    for r in rows("stats_lodestone_duty_boss_references_global"):
        for c in json.loads(r["content_finder_condition_ids"] or "[]"):
            if int(c) in set(TRIALS + RAIDS):
                lode[int(c)].append((int(r["boss_section_index"]), r["boss_name_en"]))
    sap = collections.defaultdict(collections.Counter)
    for r in rows("sapphire_legacy_layouts"):
        ids = set(r.get("tw_territory_candidate_ids") or [])
        if r["territory_id"]: ids.add(r["territory_id"])
        for t in ids & tset:
            sap[t][(r["bnpc_name_id"], r["bnpc_base_id"])] += 1

    # quests
    quests = {}
    for pat in ("data/story/quests/quests/*.json", "data/story/msq/quests/*.json"):
        for f in sorted(glob.glob(str(REPO / pat))):
            d = json.load(open(f, encoding="utf8"))
            quests[d["id"]] = (d, Path(f).relative_to(REPO).as_posix())
    links = collections.defaultdict(list)
    for qid, (d, path) in sorted(quests.items()):
        ics = (d.get("content") or {}).get("instanceContent") or []
        unlock = (d.get("rewards") or {}).get("instanceContentUnlock")
        for ic in ics:
            cid = ic.get("cfcId")
            if cid in set(TRIALS + RAIDS):
                terr = cat[cid]["territory_type_id"]
                todo = []
                for t in (d.get("objectives") or {}).get("todos", []):
                    if any(x.get("role") == "content-result" and x.get("id") == 5010000 for x in t.get("targets", [])) \
                            and any(l.get("territoryId") == terr for l in t.get("levelDetails", [])):
                        todo.append({"todoIndex": t["index"], "completesSeq": t["completesSeq"], "text": t["text"],
                                     "resultListener": 5010000})
                rq = d.get("requirements") or {}
                links[cid].append({
                    "quest": qid, "tcName": d["name"], "instruction": ic["instruction"], "source": path,
                    "classJobLevel": rq.get("classJobLevel"),
                    "previousQuests": [{"id": p["id"], "name": p["name"]} for p in rq.get("previousQuests", [])],
                    "previousQuestJoin": rq.get("previousQuestJoinMeaning"),
                    "contentResultTodosInDutyTerritory": todo, "bossBNpcBaseField": ic.get("bossBNpcBase"),
                })
        if unlock and unlock.get("cfcId") in set(TRIALS + RAIDS):
            cid = unlock["cfcId"]
            rq = d.get("requirements") or {}
            links[cid].append({"quest": qid, "tcName": d["name"], "instruction": "rewards.instanceContentUnlock",
                               "source": path, "classJobLevel": rq.get("classJobLevel"),
                               "previousQuests": [{"id": p["id"], "name": p["name"]} for p in rq.get("previousQuests", [])],
                               "previousQuestJoin": rq.get("previousQuestJoinMeaning"),
                               "contentResultTodosInDutyTerritory": [], "bossBNpcBaseField": None})


    def model_path(mid):
        m = models.rows.get(mid)
        if not m: return None
        mc, bd = f"m{m['Column3']:04}", f"b{m['Column6']:04}"
        return f"chara/monster/{mc}/obj/body/{bd}/model/{mc}{bd}.mdl"


    def base_entry(bid, placements=None):
        b = bases.rows.get(bid)
        e = {"bnpcBase": bid}
        if b is None:
            e["missing"] = True; return e
        e.update({"modelChara": b["Column3"], "rank": b["Column10"], "modelPath": model_path(b["Column3"]),
                  "helper": b["Column3"] == HELPER_MC})
        if placements is not None: e["legacyPlacementCount"] = placements
        return e


    def duty_block(d):
        c = cat[d]; s = cfc.rows[d]; m = mem.rows[c["content_member_type_id"]]
        return {
            "cfc": d, "tcName": s["Column0"], "nameSource": "ContentFinderCondition sheet Column0 (TC)",
            "dutyClass": {4: "trial", 5: "raid"}[c["content_type_id"]],
            "territoryType": s["Column53"], "instanceContentRow": s["Column54"],
            "contentMemberTypeId": s["Column61"],
            "totalPlayers": m["Column3"], "membersPerParty": m["Column4"], "parties": m["Column5"],
            "rolesPerPartySheet": {"col8": m["Column8"], "col9": m["Column9"], "col10": m["Column10"], "col11": m["Column11"]},
            "rolesNote": "ContentMemberType columns 8-11; order tank/healer/melee/ranged INFERRED",
            "levelRequired": s["Column66"], "levelSync": c["level_sync_client"],
            "itemLevelRequired": s["Column55"], "itemLevelSync": c["item_level_sync_client"],
            "timeLimitMin": c["time_limit_minutes_client"],
            "sheetUnlockQuestColumn": c["unlock_quest_id_client_raw"],
            "category": c["category"], "difficulty": c["difficulty"],
            "partyNote": "original party size; the shortfall is filled by recruited AI companions (project rule), recruited on entry and released on leave",
            "tier": "MEASURED (CFC/ContentMemberType sheet rows); level sync and time limit from the catalog dataset tw_duty_catalog (copy of InstanceContent/CFC values)",
        }


    def entry_block(d):
        ls = links.get(d, [])
        grants = [l for l in ls if l["instruction"] == "rewards.instanceContentUnlock"]
        qic = [l for l in ls if l["instruction"] == "Quest.InstanceContent"]
        obj = [l for l in ls if l["contentResultTodosInDutyTerritory"]]
        return {
            "questLinks": ls,
            "unlockByQuestReward": [{"quest": g["quest"], "tcName": g["tcName"]} for g in grants],
            "unlockQuestFieldOnlySheet": "CFC.UnlockQuest is empty/0 for every row of this lane",
            "entryUnlock": ("quest-reward" if grants else ("quest-objective (INSTANCEDUNGEON# with a content-result todo; the unlock itself is the quest accept, INFERRED)" if obj else ("quest-listed (Quest.InstanceContent, meaning INFERRED)" if qic else ("quest-reference-only (INSTANCEDUNGEON# without a result todo)" if ls else "OPEN")))),
            "dawnContentRow": None,
            "path": "Duty Finder / quest entry only (no DawnContent row for these CFC ids is recorded in this lane: OPEN to re-check); AI party recruited on entry",
            "tier": "MEASURED (local quest projection) for links; unlock semantics INFERRED",
        }


    def name_verdict(nid):
        return {"bnpcName": nid, "tcName": names.rows[nid]["Column0"], "sameTextRows": [r for r in text_rows[names.rows[nid]["Column0"]] if r != nid]}


    def trial(d):
        c = cat[d]; t = c["territory_type_id"]
        cand = collections.OrderedDict()
        for a in aggro[t]:
            cand.setdefault(a["bnpc_name_id"], set()).add("boss_aggro_distances")
        for b in bossmod[d]:
            if b["name_id"]: cand.setdefault(b["name_id"], set()).add("bossmod:" + b["module_class"])
        for (nid, bid), n in sap[t].items():
            if nid in cand: cand[nid].add("sapphire_legacy_layouts")
        out = []
        for nid, src in cand.items():
            if nid not in names.rows: continue
            nm = name_verdict(nid)
            bl = sorted([(bid, n) for (nn, bid), n in sap[t].items() if nn == nid and bid is not None])
            bs = [base_entry(b, n) for b, n in bl]
            non_helper = [b for b in bs if not b.get("helper") and not b.get("missing")]
            r2 = [b for b in non_helper if b.get("rank") == 2]
            if len(r2) == 1: verdict = "candidate"
            elif len(r2) > 1: verdict = "ambiguous"
            else: verdict = "open"
            out.append({**nm, "sources": sorted(src), "bases": bs,
                        "baseVerdict": verdict, "baseCandidate": (r2[0]["bnpcBase"] if len(r2) == 1 else None),
                        "placement": "legacy Sapphire layout counts only; 0 native BattleNPC placements known for this lane (OPEN)"})
        lo = sorted(lode.get(d, []))
        single = len(out) == 1
        corroborated = single and len(out[0]["sources"]) >= 2 and len(lo) == 1
        return {
            "schemaVersion": 1, "lane": "e27/duty2x-c",
            "status": "candidate-data; default-off (registered=false); engineering only; nothing verified in the client; names verbatim from the installed TC sheets",
            "registered": False, "enabled": False,
            "duty": duty_block(d), "entry": entry_block(d),
            "bosses": {
                "candidates": out,
                "lodestoneBossListEn": [{"section": i, "name": n} for i, n in lo],
                "finalBoss": (out[0]["bnpcName"] if corroborated else None),
                "finalBossVerdict": ("name-candidate-corroborated (>=2 local reference sources agree on the BNpcName row; role final INFERRED)" if corroborated else "OPEN"),
                "nameOnlyCandidates": ([] if corroborated else [o["bnpcName"] for o in out]),
                "helperRule": "bases whose ModelChara is 480 are helper actors and must not receive death credit",
            },
            "clear": {
                "trigger": "OPEN", "finalDeathBinding": None,
                "questAdvance": [{"quest": l["quest"], "completesSeq": t["completesSeq"], "text": t["text"]} for l in links.get(d, []) for t in l["contentResultTodosInDutyTerritory"]],
                "questAdvanceTier": "MEASURED in quest projection (content-result todo listener 5010000 in the duty territory)",
                "winBgmRow": None, "chest": "OPEN", "exit": "OPEN", "clearImage": "OPEN",
            },
            "open": ["death -> duty clear trigger", "native placement/BNpcBase of the final actor", "arrival PopRange", "chest/clear image/exit/return reward", "whether Duty Finder lists the duty on the TC client", "ilvl gate behaviour (sheet value only)"],
        }


    def raid(d):
        c = cat[d]; t = c["territory_type_id"]
        bm = []
        for b in bossmod[d]:
            if b["name_id"] and b["name_id"] in names.rows:
                bm.append({"module": b["module_class"], **name_verdict(b["name_id"]), "source": "bossmod NameID (reference, not native)"})
        ag = [{**name_verdict(a["bnpc_name_id"]), "source": "boss_aggro_distances", "nameEnSource": a["name_en_source"]} for a in aggro[t] if a["bnpc_name_id"] in names.rows]
        lo = sorted(lode.get(d, []))
        return {
            "duty": duty_block(d), "entry": entry_block(d),
            "bossNameCandidates": {"bossmod": bm, "aggro": ag, "lodestoneBossListEn": [{"section": i, "name": n} for i, n in lo]},
            "finalBoss": None,
            "finalBossVerdict": "OPEN (multi-boss raid; per-turn final actor and clear trigger unknown)",
            "clear": {"trigger": "OPEN", "finalDeathBinding": None,
                      "questAdvance": [{"quest": l["quest"], "completesSeq": t2["completesSeq"], "text": t2["text"]} for l in links.get(d, []) for t2 in l["contentResultTodosInDutyTerritory"]]},
        }


    OUT.mkdir(parents=True, exist_ok=True)
    files = []
    for d in TRIALS:
        p = OUT / f"cfc-{d}.json"
        p.write_text(json.dumps(trial(d), ensure_ascii=False, indent=1) + "\n", "utf8"); files.append(p.name)
    raids = {"schemaVersion": 1, "lane": "e27/duty2x-c", "registered": False, "enabled": False,
             "status": "candidate-data; default-off; raid entry tiers only (registration facts); no boss is bound",
             "entries": [raid(d) for d in RAIDS]}
    (OUT / "raid-entries.json").write_text(json.dumps(raids, ensure_ascii=False, indent=1) + "\n", "utf8"); files.append("raid-entries.json")
    reg = {"schemaVersion": 1, "lane": "e27/duty2x-c", "registered": False, "enabled": False,
           "note": "inert data; nothing reads this folder; set nothing until the integrator wires a loader",
           "trialCfc": TRIALS, "raidCfc": RAIDS, "files": files,
           "excludedAlreadyDefined": {"otherLanes": OTHER_LANES, "existingCfcFiles": EXISTING}}
    (OUT / "register.json").write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", "utf8")
    print("ok", files)


if __name__ == "__main__":
    main()
