"""Validate data/original-client/spawns/<territoryId>.json.

Checks per entry: BNpcName text equals the installed TC sheet row (column 0, the rule of tools/job_audit/check_enemy_names.py),
BNpcBase row exists, positions lie inside the baked collision bounds (+2 m), instance ids are unique (also across sections),
cluster ids are unique, every tiered value uses an allowed tier and nothing is labelled official, ambient entries carry no
FATE/quest layers, and ambient groups equal the project's current server spawn table (same name/base pairs and point counts).
Prints per-territory counts; exit code 1 on any issue.

Run: python -I -B -X utf8 tools/original-client/check_spawns.py [territoryId ...]
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

TABLES = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
OUT = ROOT / "data/original-client/spawns"
CACHE = ROOT / "state/conversion-cache/territories"
TIERS = {"client_layout", "legacy_layout_candidate", "observation_cluster", "implementation_choice", "client_sheet"}
TERRITORIES = [134, 135, 137, 138, 139, 140, 141, 145, 146, 147, 148, 152, 153, 154, 155, 156]


def walk(node, path=""):
    if isinstance(node, dict):
        yield path, node
        for k, v in node.items():
            yield from walk(v, f"{path}/{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk(v, f"{path}[{i}]")


def main(argv):
    wanted = [int(a) for a in argv[1:]] or TERRITORIES
    names = read_sheet(TABLES, "BNpcName", source_columns={0})
    bases = read_sheet(TABLES, "BNpcBase")
    issues = []
    print(f"{'territory':>9} {'bg':>5} {'ambient':>8} {'points':>7} {'clusterGrp':>10} {'clusters':>8} {'fate':>5} {'quest':>6} {'guard':>6} {'other':>6} {'level':>6} {'hunt':>5} {'issues':>7}")
    for tid in wanted:
        before = len(issues)
        doc = json.loads((OUT / f"{tid}.json").read_text("utf-8"))
        bg = doc["territory"]["bg"]
        bounds = doc["territory"]["collisionBounds"]

        def inside(pos):
            return all(bounds["min"][i] - 2.0 <= pos[i] <= bounds["max"][i] + 2.0 for i in range(3))

        def bad(msg):
            issues.append(f"{tid}: {msg}")

        ids = collections.Counter()
        for g in doc["ambient"]:
            nid = g["bnpcName"]["id"]["value"]
            tc = names.rows.get(nid, {}).get("Column0")
            if not tc or tc != g["bnpcName"]["tcName"]["value"]:
                bad(f"{g['groupKey']}: name {g['bnpcName']['tcName']['value']!r} != sheet {tc!r}")
            if g["bnpcBase"]["value"] not in bases.rows:
                bad(f"{g['groupKey']}: BNpcBase {g['bnpcBase']['value']} missing in sheet")
            if g["count"] != len(g["points"]):
                bad(f"{g['groupKey']}: count mismatch")
            for p in g["points"]:
                ids[p["instanceId"]] += 1
                if not inside(p["position"]):
                    bad(f"{g['groupKey']}: instance {p['instanceId']} outside collision bounds {p['position']}")
                if p["layer"].startswith(("FATE", "QST", "QB")):
                    bad(f"{g['groupKey']}: non-ambient layer {p['layer']} in ambient")
                if not p["layer"].startswith("LVD_BNPC"):
                    bad(f"{g['groupKey']}: ambient point on layer {p['layer']}")
        sections = doc["separate"]
        for key in ("legacyFate", "legacyQuest", "legacyGuard", "legacyTrainingDummy", "legacyOther"):
            for g in sections[key]:
                nid = g["bnpcName"]["id"]["value"]
                shown = g["bnpcName"]["tcName"]["value"]
                tc = names.rows.get(nid, {}).get("Column0") or None
                if shown != tc:
                    bad(f"{g['groupKey']}: name {shown!r} != sheet {tc!r}")
                if g["bnpcBase"]["value"] not in bases.rows:
                    bad(f"{g['groupKey']}: BNpcBase {g['bnpcBase']['value']} missing in sheet")
                for p in g["points"]:
                    ids[p["instanceId"]] += 1
                    if not inside(p["position"]):
                        bad(f"{g['groupKey']}: instance {p['instanceId']} outside bounds")
        for u in sections["ambientWithoutBnpcNameBinding"]:
            ids[u["instanceId"]] += 1
        for instance, n in ids.items():
            if n > 1:
                bad(f"duplicate instance id {instance} x{n}")
        level_ids = collections.Counter(l["levelRowId"] for l in sections["levelSheet"])
        for row, n in level_ids.items():
            if n > 1:
                bad(f"duplicate level row {row}")
        for l in sections["levelSheet"]:
            if l["bnpcBase"]["value"] not in bases.rows:
                bad(f"level row {l['levelRowId']}: BNpcBase missing in sheet")
        cluster_ids = collections.Counter()
        for g in doc["candidateClusters"]:
            tc = names.rows.get(g["bnpcName"]["id"]["value"], {}).get("Column0")
            if not tc or tc != g["bnpcName"]["tcName"]["value"]:
                bad(f"{g['groupKey']}: name {g['bnpcName']['tcName']['value']!r} != sheet {tc!r}")
            if g["bnpcBase"]["value"] not in bases.rows:
                bad(f"{g['groupKey']}: BNpcBase missing in sheet")
            for c in g["clusters"]:
                cluster_ids[c["clusterId"]] += 1
                if not c["clusterId"].startswith("obs:"):
                    bad(f"cluster id {c['clusterId']} not namespaced")
                if not inside(c["centroid"]):
                    bad(f"{c['clusterId']}: centroid outside bounds {c['centroid']}")
            if g["wanderRadiusM"]["value"] is not None or g["respawnSeconds"]["value"] is not None:
                bad(f"{g['groupKey']}: cluster carries wander/respawn")
        for cid, n in cluster_ids.items():
            if n > 1:
                bad(f"duplicate cluster id {cid}")
        for path, node in walk(doc):
            if "tier" in node and node["tier"] not in TIERS:
                bad(f"{path}: tier {node['tier']!r} not allowed")
            for k, v in node.items():
                if isinstance(v, str) and "official" in v.lower() and "not" not in v.lower() and "nothing" not in v.lower() and "never" not in v.lower():
                    bad(f"{path}/{k}: mentions 'official' without negation")
        # project server table consistency (same Sapphire file expected)
        existing = json.loads((CACHE / bg / "spawns/spawns.json").read_text("utf-8-sig"))
        server = {(g["bnpcName"]["id"], g["bnpcBase"]["id"]): len(g["points"]) for g in existing["groups"] if g["category"] == "ambient"}
        mine = {(g["bnpcName"]["id"]["value"], g["bnpcBase"]["value"]): g["count"] for g in doc["ambient"]}
        if server != mine:
            bad(f"ambient groups differ from state/conversion-cache spawns.json: only-server {sorted(set(server) - set(mine))[:5]} only-here {sorted(set(mine) - set(server))[:5]}")
        if not doc["ambient"] and doc["clientLayoutFinding"]["battleNpcObjectsInLevelLgb"] == 0:
            bad("no ambient groups")
        c = doc["counts"]
        s = c["separate"]
        print(f"{tid:>9} {bg:>5} {c['ambientGroups']:>8} {c['ambientPoints']:>7} {c['candidateClusterGroups']:>10} {c['candidateClusters']:>8} "
              f"{s['legacyFate']:>5} {s['legacyQuest']:>6} {s['legacyGuard']:>6} {s['legacyOther'] + s['legacyTrainingDummy']:>6} {s['levelSheet']:>6} {s['observedHuntMarks']:>5} {len(issues) - before:>7}")
    for line in issues[:60]:
        print("ISSUE", line)
    print("total issues", len(issues))
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
