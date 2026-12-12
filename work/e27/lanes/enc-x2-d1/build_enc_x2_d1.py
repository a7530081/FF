"""Lane enc-x2-d1 builder: data/original-client/encounters/e28-x2-d1/<cfc>.json for CFC 17-25 (2.1-2.3 dungeons).
Read-only on every source; writes only to --out. Run: python -I -B -X utf8 build_enc_x2_d1.py --repo D:/Download/remake --duties <dir of duty-N.json> --out <dir>
duty-N.json = lane duty2x-a (FINAL patch). Sources: TC sheets (BNpcName, BNpcBase, Action, Omen), world-evidence tables (sapphire_legacy_layouts,
stats_duty_chest_boss_reward_details_community, stats_instance_reward_parameters_tw), spec.py (web + BossMod/cactbot ids)."""
import argparse, gzip, json, math, sys, collections
from pathlib import Path

TABLES = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
TW = "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/"
TERR = {17: 160, 18: 349, 19: 350, 20: 362, 21: 360, 22: 363, 23: 361, 24: 373, 25: 365}
HELPER_BASE = {434}          # ModelChara 480 helper actors (duty2x-a/duty-1 findings): never trash, never boss credit
HP_TRASH_L50 = 2589          # data/original-client/monster-hp-v3.json maxHpByLevel[50].maxHp (ordinary mob)
HP_MULT = {"mid": 4.2, "final": 6.5}   # implementation_choice anchored on Sastasha Kawari ratios (3828/905, 5869/905), INFERRED
LINK_M = 12.0


def rows(root, n):
    with gzip.open(root / (TW + n + ".jsonl.gz"), "rt", encoding="utf8") as f:
        for l in f:
            yield json.loads(l)


def d2(a, b):
    return math.dist(a, b)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True); ap.add_argument("--duties", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    repo = Path(a.repo)
    sys.path.insert(0, str(repo / "tools/job_audit")); sys.path.insert(0, str(Path(__file__).parent))
    from local_excel import read_sheet
    import spec
    names = read_sheet(TABLES, "BNpcName", source_columns={0}).rows
    bases = read_sheet(TABLES, "BNpcBase").rows
    allids = {i for L in spec.ABIL.values() for (_, ids, _, _) in L for i in ids} | {870}
    act = read_sheet(TABLES, "Action", repo / "tools/job_audit/schemas", row_ids=allids).rows
    omen = read_sheet(TABLES, "Omen", None).rows
    lay = collections.defaultdict(list)
    for r in rows(repo, "sapphire_legacy_layouts"):
        for t in r["tw_territory_candidate_ids"]:
            lay[t].append(r)
    chest = collections.defaultdict(list)
    for r in rows(repo, "stats_duty_chest_boss_reward_details_community"):
        if r["instance_content_id"]:
            chest[int(r["instance_content_id"])].append(r)
    rew = {int(r["instance_content_id"]): r for r in rows(repo, "stats_instance_reward_parameters_tw") if r["instance_content_id"]}
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    nm = lambda i: names[i]["Column0"]

    def action(i):
        r = act.get(i)
        if not r:
            return {"tcActionId": i, "tcRow": False}
        ct = r.get("CastType")
        op = r.get("Omen")
        return {"tcActionId": i, "tcRow": True, "tcName": r.get("Name") or None, "castSec": round((r.get("Cast100ms") or 0) / 10, 1),
                "recastSec": round((r.get("Recast100ms") or 0) / 10, 1), "rangeRaw": r.get("Range"), "castType": ct,
                "effectRange": r.get("EffectRange"), "xAxisModifier": r.get("XAxisModifier"),
                "omenPath": (omen.get(op) or {}).get("Column0") if op else None,
                "shape": {1: "single", 2: "circle", 3: "cone", 4: "line", 5: "circle-self", 13: "cone"}.get(ct, "other"),
                "tier": "MEASURED (TC Action sheet; CastType meaning INFERRED)"}

    for cfc, terr in TERR.items():
        duty = json.load(open(Path(a.duties) / f"duty-{cfc}.json", encoding="utf8"))
        assert duty["territoryType"] == terr
        L = lay.get(terr, [])
        for r in L:
            if r["bnpc_name_id"]:
                assert nm(r["bnpc_name_id"]) == r["name_tw"], (cfc, r["bnpc_name_id"])   # verbatim TC text
        bgroups = {b[2] for b in spec.BOSS[cfc] if b[2]}
        # --- trash packs
        trash = [r for r in L if r["group_name"] not in bgroups and r["bnpc_name_id"] and r["bnpc_base_id"] not in HELPER_BASE
                 and not any(k in r["group_name"].lower() for k in ("boss", "trap", "eventbnpc"))]
        byg = collections.defaultdict(list)
        for r in trash:
            byg[r["group_name"]].append(r)
        packs = []
        for g, rs in sorted(byg.items()):
            left = list(rs); k = 0
            while left:
                comp = [left.pop(0)]; ch = True
                while ch:
                    ch = False
                    for r in left[:]:
                        if any(d2((r["world_x"], r["world_y"], r["world_z"]), (c["world_x"], c["world_y"], c["world_z"])) <= LINK_M for c in comp):
                            comp.append(r); left.remove(r); ch = True
                cx = [sum(c[k_] for c in comp) / len(comp) for k_ in ("world_x", "world_y", "world_z")]
                kind = "phase-gimmick-trash" if "phase" in g.lower() else ("gimmick-layer" if "gim" in g.lower() else "trash")
                packs.append({"packId": f"{cfc}:{g}:{k}", "layoutGroup": g, "kind": kind, "centroid": [round(x, 3) for x in cx],
                              "radiusM": round(max(d2((c["world_x"], c["world_y"], c["world_z"]), cx) for c in comp), 2),
                              "members": [{"instanceId": c["layout_instance_id"], "bnpcNameId": c["bnpc_name_id"], "tcName": nm(c["bnpc_name_id"]),
                                           "bnpcBase": c["bnpc_base_id"], "rank": c["raw_base_info"].get("bnpcRankId"), "level": c["level_raw"],
                                           "position": [round(c["world_x"], 4), round(c["world_y"], 4), round(c["world_z"], 4)],
                                           "rotationRad": round(c["rotation_raw"], 4),
                                           "respawnSecondsRaw": c["pop_interval_seconds_in_sapphire"], "wanderRaw": c["wandering_range_raw"],
                                           "senseRaw": c["sense_type_raw"], "senseRangeRaw": c["sense_range_raw"],
                                           "hp": {"value": HP_TRASH_L50, "label": "implementation_choice fallback", "source": "monster-hp-v3 maxHpByLevel[50]; no observed HP for this territory"}}
                                          for c in comp],
                              "tier": "legacy Sapphire layout (old repository, README 3.3), not native/observed in TC 7.3; single linkage <= 12 m (implementation_choice)"})
                k += 1
        # --- bosses
        bosses = []
        for order, (role, nid, grp, en) in enumerate(spec.BOSS[cfc]):
            row = {"order": order, "role": role, "bnpcNameId": nid, "tcName": nm(nid), "englishNameWeb": en,
                   "englishTier": "web-sourced, to verify (consolegameswiki page %s)" % spec.WEB[cfc]}
            gr = [r for r in L if grp and r["group_name"] == grp]
            body = [r for r in gr if r["bnpc_name_id"] == nid and r["raw_base_info"].get("bnpcRankId") in (2, 6)]
            row["placement"] = [{"instanceId": r["layout_instance_id"], "bnpcBase": r["bnpc_base_id"], "rank": r["raw_base_info"].get("bnpcRankId"),
                                 "modelChara": bases[r["bnpc_base_id"]]["Column3"] if r["bnpc_base_id"] in bases else None,
                                 "level": r["level_raw"], "position": [round(r["world_x"], 4), round(r["world_y"], 4), round(r["world_z"], 4)],
                                 "tier": "legacy Sapphire layout row"} for r in body]
            if not body:
                row["placementOpen"] = "no layout rows" + (" for territory 365 (world pack has 0 rows)" if terr == 365 else " for this body")
            row["adds"] = [{"instanceId": r["layout_instance_id"], "bnpcNameId": r["bnpc_name_id"], "tcName": r["name_tw"], "bnpcBase": r["bnpc_base_id"],
                            "rank": r["raw_base_info"].get("bnpcRankId"), "helperNeverCreditsDeath": r["bnpc_base_id"] in HELPER_BASE,
                            "position": [round(r["world_x"], 4), round(r["world_y"], 4), round(r["world_z"], 4)]}
                           for r in gr if r not in body and r["bnpc_name_id"]]
            base_hp = HP_TRASH_L50 * HP_MULT["mid" if role == "mid" else "final"]
            row["hp"] = {"value": None, "observedSource": "none (monster-hp tables, Mappy and Kawari drop-ins hold no row for this territory: MEASURED absent)",
                         "fallbackValue": int(round(base_hp)), "fallbackRule": "monster-hp-v3 level-50 ordinary %d x %.1f (Sastasha Kawari ratio, INFERRED)" % (HP_TRASH_L50, HP_MULT["mid" if role == "mid" else "final"]),
                         "label": "OPEN (observed HP); fallback = 改編 implementation_choice"}
            ab = []
            for (aen, ids, src, note) in spec.ABIL.get(nid, []):
                ids = sorted(set(ids))
                ent = {"nameEnglishWeb": aen, "note": note, "source": src, "tcActionIds": ids,
                       "evidence": ("INFERRED (community id; Action row MEASURED)" if ids else "web-sourced, to verify; tcActionId OPEN")}
                if ids:
                    ent["actions"] = [action(i) for i in ids]
                ab.append(ent)
            row["abilities"] = ab
            row["autoAttack"] = {"tcActionId": 870, **action(870), "label": "generic TC 攻擊 row, used as the auto-attack fallback (INFERRED; BossMod lists 870/871/872/1482 for some bosses)"}
            row["timeline"] = [{"seq": i, "hpPercent": h, "trigger": t, "text": txt, "tSec": None, "evidence": ev}
                               for i, (h, t, txt, ev) in enumerate(spec.EV.get(nid, []))]
            row["timelineOpen"] = "no local timeline (cactbot/BossMod carry none for this duty); times, order and intervals OPEN"
            usable = [x for x in ab if x["tcActionIds"] and x["tcActionIds"][0] != 870 and "add" not in x["nameEnglishWeb"].lower()]
            row["fallback"] = {"label": "改編 fallback (adapted, not original)", "mode": "auto-attack + id-bearing abilities on cooldown",
                               "cooldownRule": "recastSec from the Action row, 20 s default when the row has 0 (implementation_choice)",
                               "abilityActionIds": sorted({i for x in usable for i in x["tcActionIds"]}),
                               "note": "abilities without a tcActionId stay unscripted until a live or sheet source is found"}
            bosses.append(row)
        # --- win condition from duty2x-a
        bd = duty["boss"]
        win = {"finalBoss": ({"bnpcNameId": bd["finalBody"]["bnpcNameId"], "bnpcBase": bd["finalBody"]["bnpcBase"], "rank": bd["finalBody"]["rank"]} if bd.get("finalBody") else None),
               "dutyState": duty["registration"]["state"], "nameVerdict": bd.get("nameVerdict"),
               "deathCreditRule": bd.get("deathCreditRule"), "deathToClearTrigger": "OPEN (no local source; see duty2x-a)",
               "midBossRule": "each mid boss: death of its credited body ends its fight; helper bases never credit",
               "heldReason": None if bd.get("finalBody") else bd.get("nameBasis")}
        # --- loot
        cf = [{"context": r["reward_context"], "fightIndex": (int(r["fight_index"]) if r["fight_index"] else None),
               "treasureIndex": (int(r["treasure_index"]) if r["treasure_index"] else None), "itemId": int(r["item_id"]) if r["item_id"] else None,
               "tcItemName": r["item_name_tw"], "twItemExists": r["tw_item_id_exists"], "quantity": r["declared_quantity"],
               "mapXY": [r["map_x_raw"], r["map_y_raw"]] if r["map_x_raw"] else None, "extraConditions": r["has_additional_drop_conditions"]}
              for r in chest.get(cfc, [])]
        rp = rew.get(cfc, {})
        loot = {"rows": cf, "rowCount": len(cf),
                "source": "Garland Tools duty reward details via evidence table stats_duty_chest_boss_reward_details_community (community cache, LIVE_AND_TW_PATCH_MATCH_UNVERIFIED)",
                "fightIndexMeaning": "INFERRED: index into the boss order of the duty (0 = first boss); last index = final-boss coffer",
                "rewardParameters": {k: rp.get(k) for k in ("final_boss_exp_raw", "boss_exp_raw", "final_boss_currency_abc_raw", "boss_currency_a_raw",
                                                             "instance_clear_exp_raw", "instance_clear_gil_raw")}, "rewardParametersTier": "MEASURED sheet values via pack (columns INFERRED)"}
        doc = {"schemaVersion": 1, "lane": "enc-x2-d1", "tool": "e28-x2-d1/2026-12-12",
               "status": "DEFAULT-OFF candidate data; engineering only; nothing verified in the client; fallback parts are 改編",
               "registered": False, "enabled": False, "cfc": cfc, "territoryType": terr, "tcName": duty["tcName"], "patch": duty["patch"],
               "party": duty["party"], "level": {"required": duty["levelRequired"], "sync": duty["levelSync"]},
               "evidenceLegend": {"MEASURED": "sheet row / table row read this session", "INFERRED": "community source or derived",
                                  "web-sourced, to verify": "consolegameswiki page text, identification only", "OPEN": "no evidence", "改編": "adapted fallback, replace when sourced"},
               "trashPacks": packs, "bosses": bosses, "winCondition": win, "loot": loot,
               "open": ["boss HP (observed)", "boss timelines and cast intervals", "ability ids without a tcActionId", "native (non-legacy) placements for 7.3",
                        "death -> duty clear trigger", "coffer/exit flow in the client"] + (["territory 365 has no layout rows at all"] if terr == 365 else [])}
        (out / f"{cfc}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
        print(cfc, "packs", len(packs), "trash rows", sum(len(p["members"]) for p in packs), "bosses", len(bosses), "loot rows", len(cf))


if __name__ == "__main__":
    main()
