"""Build lane blk-duty-bosses data: data/original-client/duties/blk-duty-bosses/boss-<cfc>.json (14 files).

Read-only inputs: TC sheets (BNpcName, BNpcBase, TerritoryType, PlaceName, ContentFinderCondition, InstanceContent,
InstanceContentTextData), tracked duties/cfc-N.json (observation clusters + legacy groups), world-evidence-pack tables
(sapphire_legacy_layouts, bossmod_all_modules, stats_lodestone_duty_boss_references_global).
Web identifications (Garland Tools mob ids, fetched 2026-12-12) are recorded in WEB below as data.
Usage: build.py OUT_ROOT   (writes OUT_ROOT/data/original-client/duties/blk-duty-bosses/*.json)
"""
from __future__ import annotations
import gzip, json, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

TABLES = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
EV = REPO / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables"
GARLAND = "https://www.garlandtools.org/db/doc/mob/en/2/{}.json"
GSEARCH = "https://www.garlandtools.org/api/search.php?text={}&lang=en&type=mob"

# Garland Tools mob ids seen on the web (id = BNpcBase * 10^10 + BNpcName, z = PlaceName): identification only.
WEB = {
    (1644, 239): ("2390000001644", 361, GARLAND.format("2390000001644"), "Garuda"),
    (1644, 242): ("2420000001644", 361, GARLAND.format("2420000001644"), "Garuda"),
    (1801, 246): ("2460000001801", 359, GARLAND.format("2460000001801"), "Titan"),
    (1801, 247): ("2470000001801", 359, GARLAND.format("2470000001801"), "Titan"),
    (1185, 209): ("2090000001185", 357, GARLAND.format("2090000001185"), "Ifrit"),
    (2832, 2987): ("29870000002832", 1363, GARLAND.format("29870000002832"), "Ramuh"),
    (2994, 3100): ("31000000002994", 1399, GARLAND.format("31000000002994"), "Shiva"),
    (3287, 3649): ("36490000003287", 1390, GARLAND.format("36490000003287"), "Nabriales"),
    (2550, 2663): ("26630000002550", 1334, GSEARCH.format("Leviathan"), "Leviathan"),
    (2118, 1438): ("14380000002118", 260, GARLAND.format("14380000002118"), "Livia Sas Junius"),
    (557, 1882): ("18820000000557", 260, GSEARCH.format("Black%20Eft"), "The Black Eft"),
    (2116, 1883): ("18830000002116", 260, GSEARCH.format("Magitek%20Vanguard"), "Magitek Vanguard F-1"),
    (2117, 1884): ("18840000002117", 260, GSEARCH.format("Colossus"), "Magitek Colossus Rubricatus"),
    (2134, 1972): ("19720000002134", 430, GSEARCH.format("Colossus"), "Mark II Magitek Colossus"),
    (2135, 1437): ("14370000002135", 430, GSEARCH.format("Nero%20tol%20Scaeva"), "Nero Tol Scaeva"),
    (2136, 1441): ("14410000002136", 430, GARLAND.format("14410000002136"), "Gaius Van Baelsar"),
    (2137, 1974): ("19740000002137", 430, GSEARCH.format("Ultima%20Weapon"), "The Ultima Weapon"),
    (2137, 2319): ("23190000002137", 477, GSEARCH.format("Ultima%20Weapon"), "The Ultima Weapon"),
    (3038, 3335): ("33350000003038", 404, GSEARCH.format("Wandil"), "Wandil"),
    (3040, 3338): ("33380000003040", 404, GSEARCH.format("Yeti"), "Yeti"),
    (3044, 3342): ("33420000003044", 404, GSEARCH.format("Fenrir"), "Fenrir"),
    (3369, 3686): ("36860000003369", 418, GSEARCH.format("Einhander"), "Einhander"),
    (3373, 3688): ("36880000003373", 418, GSEARCH.format("Magitek%20Gunship"), "Magitek Gunship"),
    (3374, 3690): ("36900000003374", 418, GSEARCH.format("Midgardsormr"), "Midgardsormr"),
}
WEB_NEGATIVE = [
    {"query": GARLAND.format("26630000002505"), "result": "HTTP 404 (no mob 2505 on base 2663)"},
    {"query": GARLAND.format("26950000002550"), "result": "HTTP 404 (no mob 2550 on base 2695)"},
    {"query": GARLAND.format("145420000002118"), "result": "HTTP 404 (Garland keeps the legacy base, not 7.3 renumbered 14542)"},
    {"query": GARLAND.format("30440000003044"), "result": "HTTP 404"},
    {"query": GSEARCH.format("Leviathan"), "result": "only BNpcName 2550 (bases 2663, 2802) and tail 2551; no 2505"},
]

# Per duty: (role, bnpcName, creditBases, extra web keys). Order = boss order.
SPEC = {
    57: [("final", 1801, [246], [(1801, 246)])],
    58: [("final", 1644, [239], [(1644, 239)])],
    15: [("mid", 557, [14538], [(557, 1882)]), ("mid", 2116, [14541], [(2116, 1883)]), ("final", 2118, [14542], [(2118, 1438)])],
    16: [("mid", 2134, [14450], [(2134, 1972)]), ("mid", 2135, [14451], [(2135, 1437)]), ("final", 2136, [14453], [(2136, 1441)])],
    830: [("final", 2137, [14592], [(2137, 1974), (2137, 2319)])],
    27: [("mid", 3038, [3335], [(3038, 3335)]), ("mid", 3040, [14711], [(3040, 3338)]), ("final", 3044, [14713], [(3044, 3342)])],
    32: [("mid", 3369, [14631], [(3369, 3686)]), ("mid", 3373, [3688], [(3373, 3688)]), ("final", 3374, [14634], [(3374, 3690)])],
    72: [("final", 2550, [2663, 2695], [(2550, 2663)])],
    77: [("final", 2832, [2987], [(2832, 2987)])],
    79: [("final", 2994, [3100], [(2994, 3100)])],
    59: [("final", 1185, [209], [(1185, 209)])],
    60: [("final", 1801, [247], [(1801, 247)])],
    61: [("final", 1644, [242], [(1644, 242)])],
    84: [("final", 3287, [3649], [(3287, 3649)])],
}
# Objective text rows (InstanceContentTextData) read from the Codex round2 ContentTodo / IC text links (clue data,
# texts re-read from the TC sheet by this builder).
OBJECTIVES = {15: list(range(33500, 33506)), 16: list(range(32910, 32916)), 27: list(range(6800, 6805)),
              32: list(range(7500, 7504))}
NOT_SEQUENCED = {
    15: [{"bnpcNameId": 2117, "legacyBase": 1884, "legacyInstanceId": 4249473, "layer": "LVD_bnpc_mboss_01",
          "reason": "legacy layout + Garland only (18840000002117, place 260); no 7.3 observation in 1043 and no BossMod module; "
                    "7.3 BossMod lists 557, 2116, 2118 only. Kept OUT of the sequence (OPEN: live check)"}],
    27: [{"bnpcNameId": 3220, "base": 3377, "reason": "BossMod D260NorthernBateleur (index 0) is a trash module; not on the Lodestone boss list "
                                                     "(Wandil, Yeti, Fenrir); base 3377 rank 3"}],
    830: [{"bnpcNameId": n, "reason": "phase actor with the Ultima phase-1 body (rank 0 bases 14588-14591), not a kill target (INFERRED)"}
          for n in (2139, 2140, 2141, 1804)] + [{"bnpcNameId": n, "reason": "phase-2 add next to 14592 (INFERRED)"} for n in (2138, 2142)],
    60: [{"bnpcNameId": 1802, "base": 1508, "reason": "泰坦的核心: dies mid-fight in the 2024 global ACT log (not terminal); phase object"}],
    72: [{"bnpcNameId": 2551, "reason": "利維坦的尾巴: separable tail part"}],
    16: [{"bnpcNameId": 11285, "bases": [14454, 14455], "reason": "蓋烏斯的幻影 phantoms share ModelChara 3572 with Gaius 14453 (rank 0); never credit"},
         {"bnpcNameId": 2137, "reason": "legacy 1044 boss layers hold 2137/2139-2141/2143/2183 but none is observed in 1044 (observed in 1048)"}],
}
EXTRA_OPEN = {
    830: ["name-only keying would clear on the phase-1 body 14587 (same BNpcName 2137, same ModelChara 307, rank 2); "
          "final credit must require base 14592 or a terminal signal",
          "whether the clear follows the 14592 death or the scripted 究極魔法 ending (text 33223-33235)"],
    32: ["objective 7503 shows 打倒???; nameplate may show ??? instead of 幻龍米德加爾特 (client check)"],
    72: ["which of the identical bodies 2663/2695 ends the fight; helper 2696 (57 obs rows) carries name 2550"],
    59: ["legacy layout has nine 1185/209 rows (3292760 + an eight-point ring at radius 21): same name and base, so base alone "
         "cannot separate the main body from copies (INFERRED Crimson Cyclone copies); credit needs the spawn id at death"],
    15: ["557 bodies (7.3 14538 and legacy 1882) have ModelChara 0: how the client shows this actor is OPEN"],
    84: ["two arenas (3649 near 11,0,-5 and helper 434 near 182,0,0): which holds the final"],
    27: ["Wandil has two observed bases: 3335 (body, rank 6) and 3374 (ModelChara 480 helper)"],
}


def load(t):
    return [json.loads(l) for l in gzip.open(EV / f"{t}.jsonl.gz", "rt", encoding="utf-8")]


def main(out_root: Path):
    names = read_sheet(TABLES, "BNpcName", source_columns={0})
    bases = read_sheet(TABLES, "BNpcBase")
    terr = read_sheet(TABLES, "TerritoryType")
    place = read_sheet(TABLES, "PlaceName", source_columns={0})
    cfcs = read_sheet(TABLES, "ContentFinderCondition")
    ic = read_sheet(TABLES, "InstanceContent")
    txt = read_sheet(TABLES, "InstanceContentTextData", row_ids={i for v in OBJECTIVES.values() for i in v})
    legacy = load("sapphire_legacy_layouts")
    mods = load("bossmod_all_modules")
    lode = load("stats_lodestone_duty_boss_references_global")
    out = out_root / "data/original-client/duties/blk-duty-bosses"
    out.mkdir(parents=True, exist_ok=True)
    for cfc, spec in SPEC.items():
        duty = json.loads((REPO / f"data/original-client/duties/cfc-{cfc}.json").read_text("utf-8"))
        t = duty["duty"]["territoryType"]
        pid = terr.rows[t]["Column9"]
        icrow = duty["duty"]["instanceContentRow"]
        obs = {}
        for o in duty["observedOnlyNames"]:
            obs.setdefault(o["bnpcNameId"], []).append({"bnpcBase": o["bnpcBase"], "rows": o["rows"], "centroid": o["centroid"],
                                                         "tier": "observation_cluster"})
        groups = {}
        for g in duty["monsterGroups"]:
            p = g["placement"]
            groups.setdefault(p["bnpcNameId"], []).append({"groupKey": g["groupKey"], "legacyBase": g["model"]["bnpcBase"],
                "layers": p["layers"], "instanceIds": [x["instanceId"] for x in p["points"]],
                "observedBasesForThisName": g["model"]["observedBasesForThisName"], "tier": "legacy_layout (Sapphire 3.3)"})
        bosses, rejected = [], []
        for role, nid, credit, webkeys in spec:
            observed = [o for o in obs.get(nid, [])]
            obs_bases = {o["bnpcBase"] for o in observed} | {b for g in groups.get(nid, []) for b in g["observedBasesForThisName"]}
            leg = [{"layoutInstanceId": r["layout_instance_id"], "zoneCode": r["source_zone_code"], "group": r["group_name"],
                    "bnpcBase": r["bnpc_base_id"], "bnpcNameId": r["bnpc_name_id"], "twTerritoryCandidates": r["tw_territory_candidate_ids"],
                    "position": [round(r["world_x"], 2), round(r["world_y"], 2), round(r["world_z"], 2)]}
                   for r in legacy if r["bnpc_base_id"] in {k[1] for k in webkeys} | set(credit)
                   and r["bnpc_name_id"] in (nid, 0) and (t in r["tw_territory_candidate_ids"] or (not r["tw_territory_candidate_ids"]
                       and r["layout_instance_id"] in {i for g in groups.get(nid, []) for i in g["instanceIds"]}))
                   and r["bnpc_base_id"] not in (434, 9020)]
            web = []
            for k in webkeys:
                gid, z, url, en = WEB[k]
                web.append({"garlandMobId": gid, "decoded": {"bnpcBase": k[1], "bnpcNameId": k[0]}, "englishName": en,
                            "garlandZonePlaceName": z, "placeNameText": place.rows.get(z, {}).get("Column0"),
                            "zoneEqualsTerritoryPlaceName": z == pid,
                            "placeShared": [x for x, r in terr.rows.items() if r["Column9"] == z], "url": url,
                            "reading": "INFERRED: id = BNpcBase*10^10 + BNpcName and z = PlaceName (consistent for every id here)"})
            mod = sorted({(m["module_class"], m.get("primary_actor_oid_candidate")) for m in mods
                          if m.get("group_id") == cfc and m.get("group_type_normalized") == "CFC" and m.get("name_id") == nid})
            cand = [(o["bnpcBase"], "observed") for o in observed]
            cand += [(x, "observed") for g in groups.get(nid, []) for x in g["observedBasesForThisName"]]
            cand += [(g["legacyBase"], "legacy layout") for g in groups.get(nid, [])]
            seen_b = set()
            for bb, src in cand:
                if bb in credit or bb in seen_b:
                    continue
                seen_b.add(bb)
                b = bases.rows.get(bb, {})
                rejected.append({"bnpcNameId": nid, "bnpcBase": bb, "modelChara": b.get("Column3"), "rank": b.get("Column10"),
                                 "source": src, "reason": "ModelChara 480 helper" if b.get("Column3") == 480 else
                                 ("legacy base, not the 7.3 observed body" if src == "legacy layout" else "not the credited body")})
            same = sorted(k for k, v in names.rows.items() if v.get("Column0") == names.rows[nid]["Column0"] and k != nid)
            if cfc == 72 and nid == 2550:
                for o in obs.get(2505, []):
                    rejected.append({"bnpcNameId": 2505, "bnpcBase": o["bnpcBase"], "modelChara": bases.rows[o["bnpcBase"]]["Column3"],
                                     "rank": bases.rows[o["bnpcBase"]]["Column10"], "reason": "BossMod NameID label; in 281 only on "
                                     "ModelChara 480 helper; Garland has no 2505 Leviathan"})
            web_ok = any(w["zoneEqualsTerritoryPlaceName"] for w in web)
            shared = web_ok and all(len(w["placeShared"]) > 1 for w in web if w["zoneEqualsTerritoryPlaceName"])
            verdict = ("confirmed-name; base-to-territory from local legacy/observation only (web place shared)" if shared and set(credit) & obs_bases else
                       "confirmed" if web_ok and set(credit) & obs_bases else
                       "confirmed-name-local" if set(credit) & obs_bases else "candidate")
            bosses.append({
                "role": role, "bnpcNameId": nid, "tcName": names.rows[nid]["Column0"], "nameVerdict": verdict,
                "sameTextRows": same,
                "creditBases": [{"bnpcBase": c, "modelChara": bases.rows[c]["Column3"], "rank": bases.rows[c]["Column10"],
                                 "observedInTerritory": c in obs_bases} for c in credit],
                "observation": observed, "legacyGroups": groups.get(nid, []), "legacyLayoutRows": leg,
                "web": web, "bossMod": [{"module": a, "primaryOid": b} for a, b in mod],
                "evidenceTiers": {"name": "MEASURED TC BNpcName Column0", "base": "MEASURED in-territory observation (AkuTrack); "
                                  "terminal role INFERRED", "placement": "legacy/observation only; 0 native BattleNPC (Codex native-audit)",
                                  "web": "identification only"}})
        seq = {"lodestone": [(r["boss_section_index"], r["boss_name_en"]) for r in lode if r.get("content_finder_condition_ids") == f"[{cfc}]"],
               "objectives": [{"textRow": i, "text": txt.rows[i]["Column0"]} for i in OBJECTIVES.get(cfc, []) if i in txt.rows],
               "orderBasis": "objectives (native) where present, then Lodestone list order, BossMod module numbering as reference"}
        doc = {"schemaVersion": 1, "lane": "blk-duty-bosses", "status": "default-off boss binding; engineering data only; nothing seen in the client",
               "cfc": cfc, "tcName": cfcs.rows[cfc]["Column0"], "territoryType": t, "placeNameId": pid,
               "placeName": place.rows[pid]["Column0"], "instanceContentRow": icrow, "instanceContentColumn38": ic.rows[icrow]["Column38"],
               "registered": False, "clear": {"trigger": "OPEN", "finalDeathBinding": None},
               "bosses": bosses, "sequenceEvidence": seq, "notSequenced": NOT_SEQUENCED.get(cfc, []),
               "rejectedForDeathCredit": rejected, "webNegative": WEB_NEGATIVE if cfc in (72, 15, 27) else [],
               "quotedNotReread": ["0 native BattleNPC placements: Codex round2-duties/native-audit/report.md (quoted)",
                                   "60 terminal death in the 2024 global ACT log: work/e26/plan/duty-bosses.md section 3 (quoted)"],
               "open": ["death -> duty clear trigger (no local director script)", "spawn id of the final actor at death (live)"]
               + EXTRA_OPEN.get(cfc, [])}
        (out / f"boss-{cfc}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
        print(cfc, doc["tcName"], [(b["role"], b["bnpcNameId"], b["tcName"], b["nameVerdict"]) for b in bosses])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
