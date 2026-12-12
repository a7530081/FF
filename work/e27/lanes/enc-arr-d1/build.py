"""Builds data/original-client/encounters/e28-arr-d1/*.json (NEW files) from local data only.

Run (read-only on the repo, writes only under --out):
  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 build.py --out <dir>
Evidence tiers used in the output:
  client_sheet          TC sheet row read in this run (Action, BNpcName, BNpcBase)
  legacy_layout_candidate  Sapphire 3.3 export row (encounters/<t>.json ambient[])
  observation_cluster   AkuTrack observation
  community_observation_not_official  BossMod / cactbot / Garland (Global, not TW-verified)
  INFERRED / OPEN       see the file
"""
import argparse
import collections
import gzip
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

EXD = Path(os.environ.get("E27_EXD", "D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd"))
SCHEMA = Path(os.environ.get("E28_ACTION_SCHEMA", str(ROOT / "state/test-work/story-schemas")))
PACK = ROOT / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables"
TOOL = "enc-arr-d1/2026-12-12.1"

# cfc -> (territory, short id, English boss names used only to join the Garland coffer rows)
DUTIES = {
    4: dict(terr=1036, slug="cfc4-sastasha", bosses=[1204, 1382, 1206],
            en={1204: "Chopper", 1382: "Captain Madison", 1206: "Denn The Orcatoothed"}, garland=4),
    2: dict(terr=1037, slug="cfc2-tam-tara", bosses=[455, 73],
            en={455: "Void Soulcounter", 73: "Galvanth The Dominator"}, garland=2),
    3: dict(terr=1038, slug="cfc3-copperbell", bosses=[548, 554, 101],
            en={548: "Kottos", 554: "Ichorous Ire", 101: "Gyges The Great"}, garland=3),
    56: dict(terr=1045, slug="cfc56-ifrit", bosses=[1185], en={}, garland=None, addOnly=(1186,)),
}
CAST_TYPE_LABEL = {1: "single-target", 2: "circle at target/location (EffectRange)", 3: "cone from self (EffectRange)",
                    4: "line from self", 5: "circle around self (EffectRange)", 10: "donut", 13: "cone from self (wide)"}


def jl(name):
    with gzip.open(PACK / (name + ".jsonl.gz"), "rt", encoding="utf8") as fh:
        for line in fh:
            yield json.loads(line)


def load(path):
    return json.loads((ROOT / path).read_text("utf-8"))


def tier(label, t):
    return {"source": label, "tier": t}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    out = Path(ap.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)

    action_ids = set()
    pre = {c: load(f"data/original-client/duties/cfc-{c}.json") for c in DUTIES}
    for c, d in pre.items():
        for b in d["bosses"]:
            if b.get("bossMod"):
                action_ids.update(m["tcAction"]["actionId"] for m in b["bossMod"]["mechanics"])
    action = read_sheet(EXD, "Action", SCHEMA, row_ids=action_ids)
    names = read_sheet(EXD, "BNpcName", source_columns={0})
    bases = read_sheet(EXD, "BNpcBase")

    terr_all = {d["terr"] for d in DUTIES.values()}
    shapes = collections.defaultdict(list)
    for r in jl("prior_mechanic_component_evidence"):
        if r["territory_type_id"] in terr_all:
            for b in r["constructor_action_bindings"]:
                for s in r.get("constructor_shapes") or []:
                    shapes[(r["territory_type_id"], b["action_id"])].append(
                        {"shape": s["shape"], "parameters": s["parameters"], "url": r["source_url"]})
    garland = collections.defaultdict(list)
    for r in jl("stats_duty_chest_boss_reward_details_community"):
        garland[r["instance_content_id"]].append(r)
    cact = [r for r in jl("cactbot_timeline_entries") if 1045 in (r.get("territory_type_ids") or [])]
    cact.sort(key=lambda r: r["source_line"])

    index = []
    for cfc, cfg in DUTIES.items():
        terr = cfg["terr"]
        spawn = load(f"data/original-client/spawns/encounters/{terr}.json")
        hp_path = ROOT / f"data/original-client/spawns/encounters/{terr}.hp.json"
        hp = json.loads(hp_path.read_text("utf-8"))["hp"] if hp_path.exists() else {}
        duty = pre[cfc]
        groups = {g["groupKey"]: g for g in spawn["ambient"]}
        group_status = {g["groupKey"]: g["placement"]["status"] for g in duty["monsterGroups"]}
        group_room = {}
        for room in duty["rooms"]:
            for gk in room["monsterGroups"]:
                group_room.setdefault(gk, room["roomId"])
        boss_cfg = {b["bnpcNameId"]: b for b in duty["bosses"] if b["bnpcNameId"] in cfg["bosses"]}
        boss_groups = {gk for b in boss_cfg.values() for gk in b["placementGroups"]}
        # Ifrit: the base 401 group carries the boss name too (helper, ModelChara 480); never a death credit
        helper_groups = set()
        by_instance = {}
        for gk, g in groups.items():
            for p in g["points"]:
                by_instance[p["instanceId"]] = (gk, g, p)

        def point_row(gk, g, p):
            return {
                "instanceId": p["instanceId"], "groupKey": gk,
                "bnpcNameId": g["bnpcName"]["id"]["value"], "tcName": g["bnpcName"]["tcName"]["value"],
                "bnpcBase": g["bnpcBase"]["value"], "level": p["level"], "position": p["position"],
                "rotationRad": p["rotationRad"], "layer": p["layer"], "wanderRadiusRaw": p["wanderingRangeRaw"],
                "respawnRaw": p["popIntervalRaw"], "sense": p["aggroRaw"]["sense"], "senseRange": p["aggroRaw"]["senseRange"],
                "maxHp": hp.get(str(p["instanceId"])),
                "hpTier": "INFERRED (Kawari drop-in via work/e25a)" if str(p["instanceId"]) in hp else "OPEN",
                "placementStatus": group_status.get(gk, "unknown"),
                "tier": "legacy_layout_candidate",
            }

        # ---------------- trash packs
        packs = []
        legacy = [p for p in spawn["x_arr"]["packs"] if p["source"] == "sapphire_33_reference"]
        seen = set()
        for pk in legacy:
            members = []
            boss_members = []
            for iid in pk["members"]:
                seen.add(iid)
                gk, g, p = by_instance[iid]
                row = point_row(gk, g, p)
                (boss_members if gk in boss_groups else members).append(row)
            members = [m for m in members if m["bnpcNameId"] not in cfg.get("addOnly", ())]
            if not members:
                continue
            roomc = collections.Counter(group_room.get(m["groupKey"], "none") for m in members)
            packs.append({
                "packId": pk["packId"], "room": roomc.most_common(1)[0][0], "centroid": pk["centroid"], "radiusM": pk["radiusM"],
                "linkRule": pk["linkRule"], "linkRuleTier": "implementation_choice",
                "members": members, "sharesPackWithBossPlacement": [m["instanceId"] for m in boss_members],
                "tier": "legacy_layout_candidate",
            })
        loose = [point_row(gk, g, p) for iid, (gk, g, p) in by_instance.items()
                 if iid not in seen and gk not in boss_groups and g["bnpcName"]["id"]["value"] not in cfg.get("addOnly", ())]
        if loose:
            packs.append({"packId": f"{terr}:legacy:unpacked", "room": "none", "centroid": None, "radiusM": None,
                          "linkRule": "points outside every legacy pack", "members": loose, "sharesPackWithBossPlacement": [],
                          "tier": "legacy_layout_candidate"})

        # ---------------- bosses
        bosses = []
        for order, nid in enumerate(cfg["bosses"], 1):
            b = boss_cfg[nid]
            bm = b["bossMod"]
            tcname = names.rows[nid]["Column0"]
            actors = bm["actors"]
            credit_syms = [s for s in actors if s in ("Boss", "BossSecond")]
            credit = {actors[s]["base"] for s in credit_syms}
            helper = {}
            add_rows = []
            for sym, a in actors.items():
                brow = bases.rows.get(a["base"])
                mc = brow["Column3"] if brow else None
                if sym in credit_syms:
                    continue
                if mc == 480 or sym.lower().startswith("helper"):
                    helper[a["base"]] = {"symbol": sym, "modelChara": mc, "comment": a.get("comment")}
                    continue
                # resolve the add's BNpcName from placements of this territory by base
                hit = [(gk, g) for gk, g in groups.items() if g["bnpcBase"]["value"] == a["base"]]
                add = {"symbol": sym, "bnpcBase": a["base"], "modelChara": mc, "comment": a.get("comment"),
                       "bossModTier": "community_observation_not_official"}
                if hit:
                    gk, g = hit[0]
                    add.update({"bnpcNameId": g["bnpcName"]["id"]["value"], "tcName": g["bnpcName"]["tcName"]["value"],
                                "placementGroup": gk, "count": g["count"], "nameTier": "legacy_layout_candidate"})
                else:
                    add.update({"bnpcNameId": None, "tcName": None, "nameTier": "OPEN",
                                "note": "no placement with this base in the spawn dataset; spawned by the fight, name not bound"})
                add_rows.append(add)
            if nid == 1185:   # name group on the helper base
                for gk, g in groups.items():
                    if g["bnpcName"]["id"]["value"] == 1185 and g["bnpcBase"]["value"] not in credit:
                        helper_groups.add(gk)
                        helper[g["bnpcBase"]["value"]] = {"symbol": "Helper", "modelChara": bases.rows[g["bnpcBase"]["value"]]["Column3"],
                                                          "comment": "carries the boss name 1185; never a death credit"}
            placement = []
            helper_placement = []
            for gk in b["placementGroups"]:
                g = groups[gk]
                for p in g["points"]:
                    row = point_row(gk, g, p)
                    gb = g["bnpcBase"]["value"]
                    mc = bases.rows[gb]["Column3"] if gb in bases.rows else None
                    row["modelChara"] = mc
                    row["baseAgreesWithBossMod"] = gb in credit
                    (helper_placement if mc == 480 else placement).append(row)
            hp_vals = {p["instanceId"]: p["maxHp"] for p in placement if p["maxHp"]}
            abilities = []
            auto = None
            seen_a = set()
            for m in bm["mechanics"]:
                t = m["tcAction"]
                aid = t["actionId"]
                row = action.rows.get(aid)
                if row is None:
                    continue
                key = (aid, m["caster"])
                if key in seen_a:
                    continue
                seen_a.add(key)
                entry = {
                    "actionId": aid, "tcName": row["Name"] or None, "caster": m["caster"],
                    "casterBase": m["casterBaseCandidate"],
                    "castSec": row["Cast100ms"] / 10, "recastSec": row["Recast100ms"] / 10,
                    "castType": row["CastType"], "castTypeLabel": CAST_TYPE_LABEL.get(row["CastType"], "unmapped (INFERRED labels only)"),
                    "effectRange": row["EffectRange"], "omen": row["Omen"],
                    "shape": shapes.get((terr, aid)) or None,
                    "target": m["observedTarget"], "bossModComment": m["bossModComment"],
                    "sheetTier": "client_sheet (read this run)", "shapeTier": "community_observation_not_official",
                    "evidenceUrl": m["evidenceUrl"],
                }
                if row["Name"] == "攻擊" and row["Cast100ms"] == 0 and m["mechanic"] == "AutoAttack":
                    auto = entry
                else:
                    abilities.append(entry)
            fallback = []
            for e in (b.get("adaptedScript") or {}).get("entries", []):
                fallback.append({"actionId": e["action"], "caster": e["caster"], "castSec": e["castSec"],
                                 "intervalSec": e["intervalSecInput"], "firstUse": e["firstUse"], "target": e["target"]})
            bosses.append({
                "order": order, "role": b["role"], "bnpcNameId": nid, "tcName": tcname,
                "creditBases": sorted(credit), "creditSymbols": credit_syms,
                "helperBases": helper, "rejectedForDeathCredit": sorted(helper),
                "placement": placement,
                "helperPlacementSameName": helper_placement,
                "mainBodyInstanceId": ({"value": placement[0]["instanceId"], "tier": "legacy_layout_candidate"} if len(placement) == 1 else
                                       {"value": None, "tier": "OPEN", "note": "%d placements share this name/credit; which one is the fight body (or a split/duplicate) is not in any local source" % len(placement)}),
                "hp": ({"value": None, "perInstance": hp_vals, "source": "Kawari planmap drop-in via data/original-client/spawns/encounters/%d.hp.json" % terr,
                        "tier": "INFERRED"} if hp_vals else
                       {"value": None, "perInstance": {}, "source": "none locally for this territory (hp.json exists only for 1036; Mappy/hp tables hold no row)",
                        "tier": "OPEN",
                        "fallback": "改編: integrator applies the server's existing dungeon boss HP rule at the placement level; nothing here is a source value"}),
                "autoAttack": auto, "abilities": abilities,
                "adds": add_rows,
                "bossModStateCalls": bm.get("stateBuilderCalls"),
                "timeline": None,   # filled below for Ifrit
                "fallbackRotation": {"label": "改編 (adapted)", "status": "fallback: auto-attack plus the listed abilities on cooldown; "
                                     "no local or web source for order, phases or enrage", "entries": fallback},
                "win": {"trigger": "death of a placement whose bnpcBase is in creditBases (BNpcName alone is not enough)",
                        "clearsDuty": b["role"] == "final" or cfg["bosses"][-1] == nid,
                        "triggerTier": "OPEN (no death-to-clear proof in the client; see lane duty-1..3 hazards)"},
            })
        # ---------------- timeline (only Ifrit has a local file)
        if cfc == 56:
            entries = []
            for r in cact:
                entries.append({
                    "t": r["timeline_clock_seconds"], "label": r["label"], "actionIds": r["action_ids_literal"],
                    "sync": r["sync_match_fields_static"], "jump": r["jump_kind"], "jumpTarget": r["jump_target_time"],
                    "kind": "sync-anchored" if r["action_ids_literal"] else ("marker" if r["label"].startswith("--") else "extrapolated-no-sync"),
                    "line": r["source_line"], "tier": "community_observation_not_official",
                })
            for e in entries:
                e["names"] = [action.rows[a]["Name"] for a in e["actionIds"] if a in action.rows] if e["actionIds"] else []
            bosses[0]["timeline"] = {
                "kind": "cactbot ifrit-nm.txt (Global; not TW-verified); clock restarts at phase sync lines",
                "source": "work/world-evidence-pack/.../tables/cactbot_timeline_entries.jsonl.gz",
                "sourceUrl": cact[0]["source_url"].split("#")[0], "sourceCommit": cact[0]["source_commit"],
                "entries": entries,
                "phaseMarkers": [
                    {"t": 0, "label": "combat start (inGameCombat sync)", "tier": "community_observation_not_official"},
                    {"t": 200, "label": "InstanceContentText 0x0A29 line (npc 0x04A1)", "meaning": "OPEN (text content not read here)"},
                    {"t": 300, "label": "InstanceContentText 0x0A2A line (npc 0x04A1) then nail add", "meaning": "OPEN"},
                    {"t": 341.7, "label": "untargetable, Hellfire at 346.3 (infernal nail enrage per BossMod comment), targetable 350.7"},
                ],
                "tier": "community_observation_not_official",
            }
            bosses[0]["phasesNote"] = ("phase boundaries are the cactbot sync texts; the HP/percent that triggers them is OPEN "
                                       "(not in any local source); Hellfire is an enrage-on-nails check per the BossMod comment")
        # ---------------- loot
        coffer = {"markers": duty["coffers"]["markers"], "observedLootTables": duty["coffers"]["observedLootTables"],
                  "markerTier": "client_layout", "observedTier": "observation_cluster"}
        loot = {"coffers": coffer, "fightChests": [], "mapChests": [], "reward": duty["rewards"]["exp_gil"],
                "rewardTier": "client_sheet values, column meaning INFERRED"}
        if cfg["garland"]:
            rows = garland[str(cfg["garland"])]
            ok = [r for r in rows if duty["duty"]["tcName"] in json.loads(r["duty_names_tw"])]
            for r in ok:
                rec = {"itemId": int(r["item_id"]), "itemName": r["item_name_tw"], "pointer": r["source_pointer"],
                       "tier": "community_observation_not_official", "probability": None}
                if r["reward_context"] == "fight_chest":
                    rec.update({"fightIndex": int(r["fight_index"]), "bossEn": json.loads(r["boss_names_en"])})
                    loot["fightChests"].append(rec)
                elif r["reward_context"] == "map_chest":
                    rec.update({"treasureIndex": int(r["treasure_index"]), "mapXY": [r["map_x_raw"], r["map_y_raw"]]})
                    loot["mapChests"].append(rec)
            loot["note"] = ("Garland duty reward details (community, version unknown). Which fightIndex belongs to which of our "
                            "bosses is joined by the English boss name only; drop rate and per-player distribution are OPEN.")
            if cfc == 2:
                loot["note"] += " Tam-Tara: Garland lists fights 0-2 all as Void Soulcounter; association to one mid-boss is OPEN."
        else:
            loot["note"] = "OPEN: Ifrit trial coffer/drop rows not found locally (Garland instance id 56 is a different duty); no loot invented."
        if cfc == 4:
            loot["webSourced"] = {"url": "https://www.garlandtools.org/db/doc/instance/en/2/4.json",
                                  "says": "3 fights (mid-boss 1, mid-boss 2, boss) with coffer item groups; no HP or fight text",
                                  "tier": "web-sourced, to verify (matches the local Garland rows by group size)"}

        doc = {
            "schemaVersion": 1, "schema": "e28/encounter/1", "tool": TOOL, "generated": "2026-12-12",
            "status": "candidate-data; engineering only; nothing seen in the client; names verbatim from the installed TC sheets",
            "switches": {"registered": False, "enabled": False, "finalDeathBinding": None},
            "duty": {"cfc": cfc, "tcName": duty["duty"]["tcName"], "territoryType": terr, "placeName": spawn["territory"]["placeName"],
                     "totalPlayers": duty["duty"]["totalPlayers"], "levelSync": duty["duty"]["levelSync"]},
            "territory": spawn["territory"],
            "sources": {
                "spawnDataset": f"data/original-client/spawns/encounters/{terr}.json (ambient[], x_arr.packs; legacy Sapphire 3.3 tier)",
                "dutyFile": f"data/original-client/duties/cfc-{cfc}.json",
                "bossMod": "awgil/ffxiv_bossmod 6e74941cb3ad427f04422e98bb1eb348433d8098 via the world evidence pack (community, Global, not TW-verified)",
                "actionSheet": "installed TC Action sheet, read this run",
            },
            "evidenceLegend": {"client_sheet": "read from the installed TC sheet", "legacy_layout_candidate": "PS3-era export, unverified for 7.3",
                               "observation_cluster": "AkuTrack observation", "community_observation_not_official": "community source, Global",
                               "INFERRED": "derived by us", "OPEN": "no source; never invented", "改編": "adaptation proposal, not original"},
            "trashPacks": packs,
            "bosses": bosses,
            "excludedBossCandidates": [{"bnpcNameId": b["bnpcNameId"], "tcName": b["tcName"], "why": "listed as candidate in cfc file; no BossMod module; not a fight boss"}
                                       for b in duty["bosses"] if b["bnpcNameId"] not in cfg["bosses"]],
            "loot": loot,
            "open": [
                "death-to-clear trigger and clear banner/chest/exit sequence (no live evidence)",
                "boss HP where hp is OPEN", "phase thresholds and enrage timers", "aggro of the boss in the client",
                "arrival position and door/gimmick states",
            ],
        }
        (out / f"{cfg['slug']}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
        index.append({"cfc": cfc, "file": f"{cfg['slug']}.json", "territory": terr, "packs": len(packs),
                      "packMembers": sum(len(p["members"]) for p in packs), "bosses": [b["bnpcNameId"] for b in bosses]})
    (out / "index.json").write_text(json.dumps({"schema": "e28/encounter-index/1", "tool": TOOL, "registered": False, "files": index},
                                                ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
    print(json.dumps(index, ensure_ascii=False))


if __name__ == "__main__":
    main()
