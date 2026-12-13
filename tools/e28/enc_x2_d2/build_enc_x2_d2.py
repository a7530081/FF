"""Build the e28-x2-d2 encounter data (dungeons and trials of the 2.x late patches) as NEW inert files.

Reads only local data, read-only: the TC sheets (named_tables), the world evidence pack, the AkuTrack observation catalogue and the
boss identity input copied from the duty2x-b / duty2x-c lanes. Writes <out>/<cfc>.json plus index.json. Nothing is registered.

  python -I -B -X utf8 build_enc_x2_d2.py [--repo REPO] [--out DIR]

REPO (or env E28_REPO) = the repository root that holds work/world-evidence-pack and tools/job_audit; default = three levels above this file.
"""
from __future__ import annotations

import argparse
import collections
import gzip
import hashlib
import json
import math
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = "e28-enc-x2-d2/2026-12-12.1"
CFCS = [26, 28, 29, 30, 63, 64, 65, 67, 68, 73, 74, 75, 76, 78, 80, 81, 82, 85]
DUNGEONS = {26, 28, 29, 30}
CAST_TYPE = {1: "single target", 2: "circle around the target", 3: "cone (self)", 4: "line / rectangle (self)", 5: "circle around self",
             7: "ground-targeted circle", 8: "rectangle toward the target", 10: "donut around self", 11: "cross", 12: "rectangle (rotated)",
             13: "cone (wide)"}
FALLBACK_INTERVAL_S = 30.0
AUTO_ATTACK_ROW = 870


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--repo", default=os.environ.get("E28_REPO") or str(HERE.parents[2]))
    p.add_argument("--out", default=None)
    p.add_argument("--tables", default=os.environ.get("E28_TABLES") or (Path(__file__).resolve().parents[3].parent / "FINAL FANTASY XIV TC/素材提取/named_tables/exd"))
    p.add_argument("--inputs", default=None)
    return p.parse_args()


def rows(path):
    with gzip.open(path, "rt", encoding="utf8") as f:
        for line in f:
            yield json.loads(line)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def tint(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def cluster(points, radius=15.0):
    """Greedy leader clusters (implementation_choice, same rule as the spawn datasets)."""
    out = []
    for p in points:
        for c in out:
            if math.dist(c["leader"], p["pos"]) <= radius:
                c["members"].append(p)
                break
        else:
            out.append({"leader": p["pos"], "members": [p]})
    res = []
    for c in out:
        xs = [m["pos"] for m in c["members"]]
        res.append({"centroid": [round(sum(v[i] for v in xs) / len(xs), 3) for i in range(3)], "members": len(xs),
                    "observationIds": [m["id"] for m in c["members"]][:40]})
    return res


def main():
    a = parse_args()
    repo = Path(a.repo)
    pack = repo / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables"
    aku_path = repo / "work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz"
    sys.path.insert(0, str(repo / "tools/job_audit"))
    from local_excel import read_sheet  # noqa: E402
    schemas = repo / "tools/job_audit/schemas"
    tables = Path(a.tables)
    out = Path(a.out) if a.out else HERE.parents[2] / "data/original-client/encounters/e28-x2-d2"
    inputs_path = Path(a.inputs) if a.inputs else out / "_inputs/boss-identity.json"
    ident = json.loads(inputs_path.read_text("utf-8"))["duties"]
    out.mkdir(parents=True, exist_ok=True)

    cat = {r["duty_id"]: r for r in rows(pack / "tw_duty_catalog.jsonl.gz") if r["duty_id"] in CFCS}
    terr = {c: cat[c]["territory_type_id"] for c in CFCS}
    T = set(terr.values())
    tt = read_sheet(tables, "TerritoryType", row_ids=T).rows

    # ---- local evidence tables, one pass each
    mods = {}
    for r in rows(pack / "bossmod_all_modules.jsonl.gz"):
        g = r["metadata_expressions"].get("GroupID")
        if g and g.isdigit() and int(g) in CFCS:
            mods[(int(g), r["namespace"], r["source_key"])] = r
    ns_by_cfc = collections.defaultdict(set)
    for (g, ns, _k) in mods:
        ns_by_cfc[g].add(ns)
    ns_all = {n for s in ns_by_cfc.values() for n in s}
    links = [r for r in rows(pack / "bossmod_all_actor_action_links.jsonl.gz") if r["namespace"] in ns_all]
    mech = [r for r in rows(pack / "bossmod_all_mechanic_evidence.jsonl.gz") if r["namespace"] in ns_all]
    states = [r for r in rows(pack / "bossmod_all_state_evidence.jsonl.gz") if r["namespace"] in ns_all]
    prior = [r for r in rows(pack / "prior_bossmod_explicit_caster_actions.jsonl.gz") if r["territory_type_id"] in T]
    cact = [r for r in rows(pack / "cactbot_timeline_entries.jsonl.gz") if set(r["territory_type_ids"]) & T]
    chest = [r for r in rows(pack / "stats_duty_chest_boss_reward_details_community.jsonl.gz") if tint(r["territory_id"]) in T]
    edges = [r for r in rows(pack / "stats_instance_item_edges_community.jsonl.gz") if tint(r["territory_id"]) in T]
    legacy = [r for r in rows(pack / "sapphire_legacy_layouts.jsonl.gz") if r["territory_id"] in T]
    aggro = {r["bnpc_name_id"]: r for r in rows(pack / "boss_aggro_distances.jsonl.gz") if r["territory_id"] in T}
    aku = collections.defaultdict(list)
    for r in rows(aku_path):
        if r.get("zone_id") in T and r.get("nid"):
            aku[r["zone_id"]].append(r)

    # ---- sheets
    name_ids = set()
    for c in CFCS:
        for b in ident[str(c)]["bosses"]:
            name_ids.update(b["bnpcNameCandidates"] if b["bnpcNameCandidates"] else [])
    for t in T:
        name_ids.update(r["nid"] for r in aku[t])
    name_ids.discard(None)
    bnn = read_sheet(tables, "BNpcName", row_ids=name_ids).rows
    base_ids = {x["base"] for c in CFCS for b in ident[str(c)]["bosses"] for x in b["bases"]}
    base_ids |= {tint(r["base_id"]) for t in T for r in aku[t] if tint(r["base_id"])}
    base_ids |= {r["bnpc_base_id"] for r in legacy if r["bnpc_base_id"]}
    bnb = read_sheet(tables, "BNpcBase", row_ids=base_ids).rows
    action_ids = {AUTO_ATTACK_ROW} | {r["action_id"] for r in links} | {r["action_id"] for r in prior}
    for r in cact:
        action_ids.update(r.get("action_ids_literal") or [])
    act = read_sheet(tables, "Action", schemas, row_ids=action_ids).rows

    def nm(i):
        row = bnn.get(i)
        return (row or {}).get("Column0") or None

    def action_row(aid):
        r = act.get(aid)
        if not r:
            return {"actionId": aid, "tcRow": False, "tcName": None}
        return {"actionId": aid, "tcRow": True, "tcName": r["Name"] or None, "castSec": round(r["Cast100ms"] / 10, 1),
                "recastSec": round(r["Recast100ms"] / 10, 1), "castType": r["CastType"], "effectRange": r["EffectRange"],
                "xAxisModifier": r["XAxisModifier"], "range": r["Range"], "omen": r["Omen"], "actionCategory": r["ActionCategory"],
                "shapeLabel": CAST_TYPE.get(r["CastType"], "unlabelled castType " + str(r["CastType"])),
                "source": {"source": "tc_sheet:Action (tools/job_audit/schemas/Action.yml)", "tier": "client_sheet",
                           "note": "castType meaning and the shape label are INFERRED (community convention); nameless TC row = OPEN"}}

    def base_info(b):
        r = bnb.get(b)
        if not r:
            return {"bnpcBase": b, "rowInTcSheet": False}
        return {"bnpcBase": b, "rowInTcSheet": True, "modelChara": r["Column3"], "rank": r["Column10"], "tier": "client_sheet"}

    files = []
    totals = collections.Counter()
    for cfc in CFCS:
        t = terr[cfc]
        d = cat[cfc]
        idn = ident[str(cfc)]
        is_dungeon = cfc in DUNGEONS
        # -------- bosses
        bosses = []
        for b in idn["bosses"]:
            nid = b["bnpcName"]
            cands = [{"row": i, "tcName": nm(i)} for i in b["bnpcNameCandidates"]]
            bases = []
            for x in b["bases"]:
                bi = base_info(x["base"])
                bi["laneTier"] = x.get("tier")
                if x.get("helper") is not None:
                    bi["helper"] = x["helper"]
                bases.append(bi)
            bosses.append({"order": b["order"], "role": b["role"], "bnpcName": nid, "tcName": nm(nid) if nid else None,
                           "nameTier": "MEASURED sheet text; row choice from lane " + idn["sourceLane"], "nameCandidates": cands,
                           "objectiveText": b.get("objectiveText"), "bases": bases,
                           "baseVerdict": b.get("baseVerdict", "candidate" if bases else "open"),
                           "legacyPlacement": b.get("legacyPlacement"),
                           "aggro": ({"yalmsFromHitRingEdge": aggro[nid]["aggro_distance_yalms_raw"], "tier": "REF community (PunishedPineapple), unverified for TW"}
                                     if nid in aggro else None)})
        boss_names = {b["bnpcName"]: b for b in bosses if b["bnpcName"]}
        boss_bases = {x["bnpcBase"]: b for b in bosses for x in b["bases"] if not x.get("helper")}
        # -------- abilities: union of prior_bossmod caster rows and the BossMod enum links, keyed (namespace, action)
        ab = {}
        for r in prior:
            if r["territory_type_id"] != t:
                continue
            key = (r["namespace"], r["action_id"], r["source_action_symbol"])
            ab[key] = {"symbol": r["source_action_symbol"], "caster": r["caster_symbol"], "casterOid": r["caster_oid_candidate"],
                       "primaryActor": bool(r.get("caster_is_primary_actor_candidate")), "primaryNameId": r["bnpc_name_id"],
                       "target": r.get("observed_target_category"), "observedCastSec": r.get("observed_cast_seconds"),
                       "observedRange": r.get("observed_range"), "shapeComment": r.get("observed_shape_from_comment"),
                       "coneDeg": r.get("observed_full_cone_angle_degrees_from_comment"),
                       "src": {"path": r["source_file"], "line": r["source_line"], "url": r["source_url"], "commit": r["source_commit"]}}
        for r in links:
            if r["namespace"] not in ns_by_cfc.get(cfc, ()):
                continue
            key = (r["namespace"], r["action_id"], r["source_action_symbol"])
            if key in ab:
                continue
            ab[key] = {"symbol": r["source_action_symbol"], "caster": r["caster_symbol"], "casterOid": r["caster_oid_candidate"],
                       "primaryActor": None, "primaryNameId": None, "target": r.get("observed_target_category"), "observedCastSec": None,
                       "observedRange": None, "shapeComment": None, "coneDeg": None,
                       "src": {"path": r["source_path"], "line": r["source_line"], "url": r["source_url"], "commit": r["source_commit"]}}
        # module primary NameID (BossMod metadata) for the 'Boss' symbol
        module_name = {}
        for (g, ns, _k), m in mods.items():
            if g == cfc and (m["metadata_expressions"].get("NameID") or "").isdigit():
                module_name[ns] = int(m["metadata_expressions"]["NameID"])
        abilities = []
        for (ns, aid, sym), v in sorted(ab.items(), key=lambda kv: (kv[0][0], kv[1]["src"]["line"] or 0, kv[0][1])):
            owner = None
            how = None
            if v["primaryActor"] and v["primaryNameId"] in boss_names:
                owner, how = v["primaryNameId"], "prior_bossmod caster is the primary actor (INFERRED, community source)"
            elif v["caster"] == "Boss" and module_name.get(ns) in boss_names:
                owner, how = module_name[ns], "BossMod symbol Boss of a module whose NameID metadata is this boss (INFERRED)"
            elif v["caster"] != "Boss" and sum(1 for n, ar in aggro.items() if n in boss_names and (ar.get("name_en_source") or "").replace(" ", "").lower() == (v["caster"] or "").lower()) == 1:
                owner = next(n for n, ar in aggro.items() if n in boss_names and (ar.get("name_en_source") or "").replace(" ", "").lower() == v["caster"].lower())
                how = "BossMod caster symbol equals the English name of the boss row (boss_aggro_distances.name_en_source) (INFERRED)"
            elif v["casterOid"] in boss_bases:
                owner, how = boss_bases[v["casterOid"]]["bnpcName"], "BossMod OID == BNpcBase candidate of the boss (INFERRED; identity not verified for TW)"
            rec = {"namespace": ns, "symbol": sym, "caster": v["caster"], "casterOid": v["casterOid"], "target": v["target"],
                   "ownerBnpcName": owner, "ownerRule": how, "observedCastSec": v["observedCastSec"], "observedRange": v["observedRange"],
                   "shapeComment": v["shapeComment"], "coneDeg": v["coneDeg"], "tcAction": action_row(aid),
                   "evidence": {"tier": "REF community BossMod (global build, not an official script, unverified for TW)", "source": v["src"]}}
            abilities.append(rec)
        for b in bosses:
            b["abilityRefs"] = [i for i, x in enumerate(abilities) if x["ownerBnpcName"] == b["bnpcName"] and b["bnpcName"]]
        unattributed = [i for i, x in enumerate(abilities) if x["ownerBnpcName"] is None]
        # -------- timeline
        tl = {"entries": [], "stateOrder": [], "tier": None}
        ce = sorted([r for r in cact if t in r["territory_type_ids"]], key=lambda r: (r["source_path"], r["source_line"] or 0))
        for r in ce:
            tl["entries"].append({"label": r["label"], "clockSec": r["timeline_clock_seconds"], "clockIsAbsoluteCombatTime": r["clock_is_absolute_combat_time"],
                                  "kind": r["entry_kind"], "syncEventType": r["sync_event_type"], "actionIds": r.get("action_ids_literal") or [],
                                  "jumpKind": r["jump_kind"], "jumpTarget": r["jump_target_label"] or r["jump_target_time"],
                                  "syncWindow": [r["sync_window_before_seconds"], r["sync_window_after_seconds"]],
                                  "line": r["source_line"], "path": r["source_path"]})
        for r in sorted([r for r in states if r["namespace"] in ns_by_cfc.get(cfc, ())], key=lambda r: (r["namespace"], r["source_line"])):
            tl["stateOrder"].append({"namespace": r["namespace"].rsplit(".", 1)[-1], "builder": r["state_builder_call"], "args": r["argument_expressions"], "line": r["source_line"]})
        if tl["entries"]:
            tl["tier"] = "REF community cactbot timeline (global patch, unverified for TW; clocks are not absolute combat time unless flagged)"
        elif tl["stateOrder"]:
            tl["tier"] = "REF community BossMod state builder order (no times; order of source lines only)"
        else:
            tl["tier"] = "OPEN: no local timeline"
        tl["mechanicComponents"] = [{"component": r.get("component_class"), "base": r.get("component_base_expression"), "line": r.get("source_line"), "evidenceType": r.get("evidence_type")}
                                    for r in mech if r["namespace"] in ns_by_cfc.get(cfc, ())]
        # -------- fallback (改編)
        listed = [x for x in abilities if x["tcAction"].get("tcRow") and x["symbol"] != "AutoAttack" and not x["symbol"].startswith("AutoAttack")]
        for b in bosses:
            own = [abilities[i] for i in b["abilityRefs"]]
            seq = [{"actionId": x["tcAction"]["actionId"], "tcName": x["tcAction"].get("tcName"), "castSec": x["tcAction"].get("castSec")}
                   for x in own if x["symbol"] != "AutoAttack" and not x["symbol"].startswith("AutoAttack") and x["tcAction"].get("tcRow")][:8]
            b["fallback"] = {"label": "改編 fallback (adapted, not original behaviour)", "autoAttackActionId": AUTO_ATTACK_ROW,
                             "autoAttackTcName": (action_row(AUTO_ATTACK_ROW) or {}).get("tcName"),
                             "abilitiesOnCooldown": seq, "intervalSec": FALLBACK_INTERVAL_S,
                             "intervalTier": "implementation_choice (the sheet recast is not evidence of a boss cooldown)",
                             "usedWhen": "no timeline entry for this boss" if not tl["entries"] else "outside cactbot-covered phases",
                             "abilityListTier": "listed abilities are REF community attributions" if seq else "OPEN: no attributed ability, auto-attack only"}
            b["hp"] = {"value": None, "tier": "OPEN", "note": "no HP observation for this territory in the pack (stats_monster_hp_* has no row; no Kawari drop-in for this map); never invented. The server falls back to its existing level rule."}
            b["levelHint"] = {"value": d["level_sync_client"], "tier": "INFERRED from the CFC level sync; the boss level is not read"}
        # -------- trash / adds
        legacy_t = [r for r in legacy if r["territory_id"] == t]
        akus = aku.get(t, [])
        by_base = collections.defaultdict(collections.Counter)
        for r in akus:
            by_base[tint(r["base_id"])][r["nid"]] += 1
        ambient, unbound, boss_layer = [], [], []
        groups = collections.defaultdict(list)
        for r in legacy_t:
            if r["bnpc_base_id"] in boss_bases:
                boss_bases[r["bnpc_base_id"]].setdefault("legacyPlacements", []).append(
                    {"instanceId": r["layout_instance_id"], "layer": r["group_name"], "position": [round(r["world_x"], 4), round(r["world_y"], 4), round(r["world_z"], 4)],
                     "tier": "legacy_layout_candidate (Sapphire 3.3 reference; base id not verified for 7.3); position only, no native placement"})
                continue
            if r["group_name"].startswith("LVD_BOSS") or r["group_name"].startswith("LVD_gimmick"):
                boss_layer.append({"layer": r["group_name"], "instanceId": r["layout_instance_id"], "bnpcBase": r["bnpc_base_id"],
                                   "position": [round(r["world_x"], 4), round(r["world_y"], 4), round(r["world_z"], 4)]})
                continue
            cnt = by_base.get(r["bnpc_base_id"])
            nid = next(iter(cnt)) if cnt and len(cnt) == 1 else None
            if nid and nm(nid) and r["bnpc_name_id"] in (0, None) and r["bnpc_base_id"]:
                groups[(nid, r["bnpc_base_id"])].append(r)
            else:
                unbound.append({"instanceId": r["layout_instance_id"], "layer": r["group_name"], "bnpcBase": r["bnpc_base_id"], "position": [round(r["world_x"], 4), round(r["world_y"], 4), round(r["world_z"], 4)],
                                "observedNameIds": dict(cnt) if cnt else {}, "reason": "base observed with several names or never observed: no binding"})
        packs = []
        rest = [dict(u, pos=u["position"], id=u["instanceId"]) for u in unbound]
        for c in cluster(rest, 12.0):
            ids = set(c["observationIds"])
            mem = [u for u in unbound if u["instanceId"] in ids]
            packs.append({"centroid": c["centroid"], "members": [u["instanceId"] for u in mem], "layers": sorted({u["layer"] for u in mem}),
                          "legacyBases": sorted({u["bnpcBase"] for u in mem}), "bnpcName": None,
                          "nameTier": "OPEN: legacy base ids are not valid for 7.3 and none is observed here; pick the name from adds[] clusters by distance in the integrator",
                          "tier": "legacy_layout_candidate positions; pack linkage 12 m = implementation_choice"})
        lvl = d["level_sync_client"] or d["level_required_client"]
        for (nid, bid), rs in sorted(groups.items()):
            pts = []
            for r in rs:
                pts.append({"instanceId": r["layout_instance_id"], "position": [round(r["world_x"], 4), round(r["world_y"], 4), round(r["world_z"], 4)],
                            "rotationRad": r["rotation_raw"], "level": lvl, "layer": r["group_name"], "layerGroupId": r["group_id"],
                            "wanderingRangeRaw": r["wandering_range_raw"], "popIntervalRaw": r["pop_interval_seconds_in_sapphire"],
                            "nonpopRaw": r["nonpop_raw"], "invalidRepopRaw": r["invalid_repop_raw"], "horizontalPopRangeRaw": r["raw_pop_info"].get("horizontalPopRange", 0.0),
                            "aggroRaw": {"activeType": r["raw_base_info"].get("activeType", 0), "sense": r["sense_type_raw"], "senseRange": r["sense_range_raw"],
                                         "senseRangeRate": r["sense_range_rate_raw"], "senseTerritoryRange": r["sense_territory_range_raw"]},
                            "moveAiRaw": r["move_ai_raw"], "normalAiRaw": r["normal_ai_raw"], "behaviorTerritoryRangeRaw": r["behavior_territory_range_raw"],
                            "serverPathId": r["server_path_id"], "sourceRow": r["source_row"]})
            ambient.append({"groupKey": f"{t}.ambient.{nid}.{bid}",
                            "bnpcBase": {"value": bid, "source": "sapphire_33_reference", "tier": "legacy_layout_candidate", "rowInTcSheet": bid in bnb},
                            "bnpcName": {"id": {"value": nid, "source": "akutrack_api_observations (only name seen for this base in the territory)", "tier": "INFERRED"},
                                         "tcName": {"value": nm(nid), "source": "tc_sheet:BNpcName", "tier": "client_sheet"}},
                            "levelRange": {"value": [lvl, lvl], "source": "CFC level sync", "tier": "INFERRED (legacy level is 0)"},
                            "count": len(pts), "layers": sorted({p["layer"] for p in pts}), "points": pts})
        # observed names (adds / trash seen in the territory), by (base,nid); never placements
        seen = collections.defaultdict(list)
        for r in akus:
            seen[(tint(r["base_id"]), r["nid"])].append({"id": "aku:%s" % r["id"], "pos": [r["x"], r["y"], r["z"]]})
        observed = []
        bound_pairs = {(g[1], g[0]) for g in groups}
        for (bid, nid), pts in sorted(seen.items(), key=lambda kv: -len(kv[1])):
            text = nm(nid)
            if not text or text == "木人":
                continue
            observed.append({"bnpcName": nid, "tcName": text, "bnpcBase": bid, "rows": len(pts), "isBossName": nid in boss_names,
                             "baseRow": base_info(bid) if bid else None, "placedAsAmbient": (bid, nid) in bound_pairs,
                             "clusters": cluster(pts)[:12], "tier": "observation_cluster (AkuTrack API, international, collector patch unknown; not spawn anchors)"})
        # -------- loot
        fights = collections.defaultdict(lambda: {"bossNamesEn": None, "items": []})
        for r in chest:
            if tint(r["territory_id"]) != t:
                continue
            fi = tint(r["fight_index"]) if r["fight_index"] is not None else -1
            f = fights[fi]
            f["bossNamesEn"] = json.loads(r["boss_names_en"]) if r["boss_names_en"] else []
            f["items"].append({"context": r["reward_context"], "itemId": tint(r["item_id"]), "tcName": r["item_name_tw"], "enName": r["item_name_en_raw"],
                               "quantity": tint(r["declared_quantity"]), "extraDropConditions": r["has_additional_drop_conditions"], "treasureIndex": tint(r["treasure_index"]),
                               "source": r["source_ref"], "sourceUrl": r["source_url"]})
        order_ok = len([k for k in fights if k >= 0]) == len(bosses)
        loot_fights = []
        finals = [b for b in bosses if b["role"] == "final"]
        for fi in sorted(fights):
            f = fights[fi]
            bind, tier = None, "OPEN"
            if fi >= 0 and order_ok:
                bind, tier = bosses[fi]["bnpcName"], "INFERRED: fight index == boss order, counts equal"
            elif fi >= 0 and fi == max(k for k in fights if k >= 0) and len(finals) == 1:
                bind, tier = finals[0]["bnpcName"], "INFERRED: last fight of the duty == the final boss; earlier fights not bound (counts differ)"
            loot_fights.append({"fightIndex": fi, "meaning": "map chests, no boss" if fi < 0 else "boss fight (index in the Garland duty export)", "bossNamesEn": f["bossNamesEn"], "boundBnpcName": bind, "bindingTier": tier,
                                "items": sorted(f["items"], key=lambda x: (x["context"], x["itemId"] or 0))})
        loot = {"tier": "REF community (Garland Tools duty export via the pack); item names are TC rows; no probabilities; runtime_ready false",
                "fights": loot_fights, "dutyItemEdges": ([{"itemId": tint(e["item_id"]), "tcName": e["item_name_tw"], "source": e["source_ref"]} for e in edges if tint(e["territory_id"]) == t][:80]
                                  if not loot_fights else []),
                "dutyItemEdgesNote": "used only when no fight rows exist: items known to drop somewhere in the duty, no boss or chest binding (OPEN)",
                "coffersInLayout": "see duty2x-b/c and data/original-client/duties for markers (not repeated here)"}
        # -------- win condition
        mids = [b["bnpcName"] for b in bosses if b["role"] in ("mid",)]
        win = {"rule": "clear when every boss with role final is down" if finals else "OPEN: no final boss bound",
               "finalBnpcNames": [b["bnpcName"] for b in finals], "midBnpcNames": mids,
               "sequence": idn.get("clearSequence"), "failure": "party wipe (all members down) ends the instance attempt (standard rule, implementation_choice; no local source)",
               "deathToClearTrigger": "OPEN (no local source ties an actor death to the clear; duty2x-b/c, blk-duty-bosses)",
               "timeLimitMin": d["time_limit_minutes_client"]}
        helpers = idn.get("helperRule")
        doc = {
            "schemaVersion": 1, "tool": TOOL, "generated": "2026-12-12",
            "status": "candidate-data; engineering only; nothing verified in the client; names verbatim from the installed TC sheets; inert (enabled=false)",
            "enabled": False, "registered": False, "runtimeReady": False,
            "territory": {"territoryType": t, "bg": tt[t]["Column1"], "tier": "client_sheet"},
            "duty": {"cfc": cfc, "tcName": d["name_tw"], "kind": "dungeon" if is_dungeon else "trial", "levelRequired": d["level_required_client"],
                     "levelSync": d["level_sync_client"], "itemLevelRequired": d["item_level_required_client"], "timeLimitMin": d["time_limit_minutes_client"],
                     "contentMemberTypeId": d["content_member_type_id"], "players": d["standard_encounter_players"],
                     "patchLabel": "2.4-2.55 INFERRED (no local sheet has a patch column; same basis as duty2x-b/c)", "identityLane": idn["sourceLane"]},
            "ambient": ambient,
            "x_d2": {
                "evidenceLabels": "MEASURED = TC sheet row or local file; REF = community source in the pack; INFERRED; OPEN; 改編 = adapted fallback",
                "bosses": bosses, "abilities": abilities, "unattributedAbilityRefs": unattributed, "timeline": tl, "winCondition": win,
                "loot": loot, "adds": [o for o in observed if not o["isBossName"] and not o["placedAsAmbient"]][:60],
                "trashUnbound": unbound, "trashPacks": packs, "bossAndGimmickLayoutRows": boss_layer, "helperRule": helpers,
                "fallbackPolicy": {"label": "改編 fallback", "rule": "a boss with no attributed ability or no timeline auto-attacks (Action 870) and uses its listed abilities on a fixed cooldown", "intervalSec": FALLBACK_INTERVAL_S},
                "open": (idn.get("open") or []) + ["HP of every boss (no source)", "death -> clear trigger", "native BattleNPC placement of bosses", "boss level",
                                                   "phase thresholds (no source unless a cactbot entry says so)", "which of the listed abilities each add casts"],
                "webIdentification": [],
            },
        }
        doc["x_d2"]["counts"] = {"bosses": len(bosses), "abilities": len(abilities), "timelineEntries": len(tl["entries"]), "stateOrder": len(tl["stateOrder"]),
                                 "trashPacks": len(packs), "ambientGroups": len(ambient), "ambientPoints": sum(len(g["points"]) for g in ambient), "trashUnbound": len(unbound),
                                 "adds": len(doc["x_d2"]["adds"]), "lootFights": len(loot_fights), "lootItems": sum(len(f["items"]) for f in loot_fights)}
        totals.update(doc["x_d2"]["counts"])
        path = out / f"{cfc}.json"
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
        files.append({"cfc": cfc, "file": path.name, "territory": t, "tcName": d["name_tw"], "sha256": sha(path), "counts": doc["x_d2"]["counts"]})
    index = {"schemaVersion": 1, "tool": TOOL, "status": "inert; nothing reads this folder", "files": files, "totals": dict(totals),
             "inputs": {"boss-identity": {"sha256": sha(inputs_path)}},
             "excluded": {"raids": "CFC 92-111 (duty2x-c raid-entries.json)", "soloDuties": "865/867/885 (duty2x-b)", "otherLanes": "27/32 and 59-61/79/84 (duty-2/3)"}}
    (out / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
    print(json.dumps(index["totals"]))


if __name__ == "__main__":
    main()
