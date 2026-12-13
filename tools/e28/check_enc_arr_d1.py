"""Checks data/original-client/encounters/e28-arr-d1 against the installed TC sheets and the spawn dataset.

  python -I -B -X utf8 tools/e28/check_enc_arr_d1.py [--root <repo>] [--data <dir>]
Env: E27_EXD (sheet folder), E28_ACTION_SCHEMA (folder with Action.yml). Reads only; writes nothing.
Same naming rule as tools/job_audit/check_enemy_names.py: displayed name == BNpcName Column0 of the bound row.
"""
import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve()


def check(root: Path, data: Path, exd: Path, schema: Path):
    sys.path.insert(0, str(root / "tools/job_audit"))
    from local_excel import read_sheet
    issues, n = [], {}
    idx = json.loads((data / "index.json").read_text("utf-8"))
    if idx.get("registered") is not False:
        issues.append("index.registered must stay false")
    names = read_sheet(exd, "BNpcName", source_columns={0})
    bases = read_sheet(exd, "BNpcBase")
    docs = {f["file"]: json.loads((data / f["file"]).read_text("utf-8")) for f in idx["files"]}
    acts = set()
    for d in docs.values():
        for b in d["bosses"]:
            acts.update(a["actionId"] for a in b["abilities"])
            if b["autoAttack"]:
                acts.add(b["autoAttack"]["actionId"])
            for e in (b["timeline"] or {}).get("entries", []):
                acts.update(e["actionIds"])
    action = read_sheet(exd, "Action", schema, row_ids=acts)

    def name_ok(where, nid, text):
        row = names.rows.get(nid)
        if row is None or not row["Column0"] or row["Column0"] != text:
            issues.append(f"{where}: name {nid} {text!r} != sheet {row and row['Column0']!r}")
        n["names"] = n.get("names", 0) + 1

    for fname, d in docs.items():
        sw = d["switches"]
        if sw["registered"] is not False or sw["enabled"] is not False or sw["finalDeathBinding"] is not None:
            issues.append(f"{fname}: switches must stay off")
        terr = d["duty"]["territoryType"]
        spawn = json.loads((root / f"data/original-client/spawns/encounters/{terr}.json").read_text("utf-8"))
        pts = {p["instanceId"]: (g, p) for g in spawn["ambient"] for p in g["points"]}
        for pk in d["trashPacks"]:
            for m in pk["members"]:
                name_ok(f"{fname} pack {pk['packId']} {m['instanceId']}", m["bnpcNameId"], m["tcName"])
                g, p = pts.get(m["instanceId"], (None, None))
                if p is None:
                    issues.append(f"{fname}: member {m['instanceId']} not in spawn dataset")
                elif p["position"] != m["position"] or g["bnpcBase"]["value"] != m["bnpcBase"] or p["level"] != m["level"]:
                    issues.append(f"{fname}: member {m['instanceId']} differs from spawn dataset")
                if m["bnpcBase"] not in bases.rows:
                    issues.append(f"{fname}: base {m['bnpcBase']} missing from BNpcBase")
        if not d["bosses"]:
            issues.append(f"{fname}: no boss")
        for b in d["bosses"]:
            w = f"{fname} boss {b['bnpcNameId']}"
            name_ok(w, b["bnpcNameId"], b["tcName"])
            if not b["creditBases"]:
                issues.append(f"{w}: no creditBases")
            for cb in b["creditBases"]:
                row = bases.rows.get(cb)
                if row is None:
                    issues.append(f"{w}: credit base {cb} missing")
                elif row["Column3"] == 480:
                    issues.append(f"{w}: credit base {cb} is a ModelChara 480 helper")
            for hb, info in b["helperBases"].items():
                if int(hb) in b["creditBases"]:
                    issues.append(f"{w}: helper {hb} also credited")
                row = bases.rows.get(int(hb))
                if row is None or row["Column3"] != 480:
                    issues.append(f"{w}: helper {hb} is not ModelChara 480")
            for p in b["placement"] + b["helperPlacementSameName"]:
                g, sp = pts.get(p["instanceId"], (None, None))
                if sp is None or sp["position"] != p["position"]:
                    issues.append(f"{w}: placement {p['instanceId']} not equal to spawn dataset")
                elif g["bnpcName"]["id"]["value"] != b["bnpcNameId"]:
                    issues.append(f"{w}: placement {p['instanceId']} carries another name id")
            for p in b["helperPlacementSameName"]:
                if p["bnpcBase"] in b["creditBases"]:
                    issues.append(f"{w}: helper placement {p['instanceId']} has a credit base")
            for a in b["adds"]:
                if a["bnpcNameId"] is not None:
                    name_ok(f"{w} add {a['bnpcBase']}", a["bnpcNameId"], a["tcName"])
                elif a["nameTier"] != "OPEN":
                    issues.append(f"{w}: add {a['bnpcBase']} without name must be OPEN")
            if b["hp"]["value"] is not None:
                issues.append(f"{w}: hp.value must stay null (per-instance only)")
            if b["hp"]["tier"] not in ("INFERRED", "OPEN"):
                issues.append(f"{w}: hp tier")
            if not b["hp"]["perInstance"] and b["hp"]["tier"] != "OPEN":
                issues.append(f"{w}: empty hp must be OPEN")
            listed = {a["actionId"] for a in b["abilities"]} | ({b["autoAttack"]["actionId"]} if b["autoAttack"] else set())
            for a in b["abilities"] + ([b["autoAttack"]] if b["autoAttack"] else []):
                row = action.rows.get(a["actionId"])
                if row is None:
                    issues.append(f"{w}: action {a['actionId']} missing")
                    continue
                if (row["Name"] or None, row["Cast100ms"] / 10, row["CastType"], row["EffectRange"]) != (a["tcName"], a["castSec"], a["castType"], a["effectRange"]):
                    issues.append(f"{w}: action {a['actionId']} differs from the Action sheet")
                n["actions"] = n.get("actions", 0) + 1
            for fb in b["fallbackRotation"]["entries"]:
                if fb["actionId"] not in listed:
                    issues.append(f"{w}: fallback action {fb['actionId']} not in abilities")
            if b["fallbackRotation"]["label"] != "改編 (adapted)":
                issues.append(f"{w}: fallback must be labelled 改編")
            tl = b["timeline"]
            if tl:
                for e in tl["entries"]:
                    if e.get("tier") != "community_observation_not_official" or "line" not in e:
                        issues.append(f"{w}: timeline entry without evidence")
                    for aid in e["actionIds"]:
                        if aid not in action.rows or not action.rows[aid]["Name"]:
                            issues.append(f"{w}: timeline action {aid} not in sheet")
                    if e["actionIds"] and e["names"] != [action.rows[x]["Name"] for x in e["actionIds"]]:
                        issues.append(f"{w}: timeline names differ from the sheet")
            if b["win"]["triggerTier"].split(" ")[0] != "OPEN":
                issues.append(f"{w}: win trigger must stay OPEN")
        if not d["loot"]["coffers"]["markers"] and d["duty"]["cfc"] != 56:
            issues.append(f"{fname}: no coffer markers")
    return issues, n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(HERE.parents[2]))
    ap.add_argument("--data", default=None)
    a = ap.parse_args()
    root = Path(a.root)
    data = Path(a.data) if a.data else root / "data/original-client/encounters/e28-arr-d1"
    exd = Path(os.environ.get("E27_EXD", (Path(__file__).resolve().parents[2].parent / "FINAL FANTASY XIV TC/素材提取/named_tables/exd")))
    schema = Path(os.environ.get("E28_ACTION_SCHEMA", str(root / "state/test-work/story-schemas")))
    issues, n = check(root, data, exd, schema)
    print(json.dumps({"issues": issues, "checked": n}, ensure_ascii=False))
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
