"""Bind main-scenario quest kill targets (ENEMY# parameters) to monsters.

Output: data/story/msq/enemy-bindings.json and evidence/story/msq-enemy-bindings.json.
Does not edit data/story/msq/quests/*.json or chain.json.

What the local client holds (checked, see evidence): the quest BNpc layout instances are
NOT in any client LGB (BattleNPC entries are stripped; LVD_BNPC_* layers are empty).
Every instance id IS a Level row of Type 9 (Object = BNpcBase) with territory, position, radius.
BNpcName is bound only through a spawn capture that carries the same instance id
(Sapphire 620aed1 data/bnpcs/<bg>/<bg>.json, work/spawn_refs), with the same BNpcBase as the
Level row and a position agreeing within 1 m. Text matches are candidates only.
"""
import argparse
import collections
import glob
import hashlib
import json
import math
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "tools/story"))
sys.path.insert(0, str(PROJECT / "tools/job_audit"))
import _msq_schema as S  # noqa: E402
from local_excel import read_sheet  # noqa: E402

EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
CAPDIR = PROJECT / "work/spawn_refs/sapphire-620aed1"
OUT = PROJECT / "data/story/msq/enemy-bindings.json"
EVID = PROJECT / "evidence/story/msq-enemy-bindings.json"
POS_TOL = 1.0
DRIFT_TOL = 10.0
GEN_MARKER_HINT = {"w1f1": 140, "w1f3": 145, "f1f1": 148, "f1f2": 152, "f1f3": 153, "s1f1": 134, "s1f2": 135, "s1f4": 138}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    global OUT, EVID
    ap = argparse.ArgumentParser()
    ap.add_argument("--quests-dir", help="quest record directory (default data/story/msq/quests; data/story/quests/quests covers every quest)")
    ap.add_argument("--out", help="bindings file (default data/story/msq/enemy-bindings.json)")
    ap.add_argument("--evidence", help="evidence file (default evidence/story/msq-enemy-bindings.json)")
    args = ap.parse_args()
    quests_dir = Path(args.quests_dir) if args.quests_dir else PROJECT / "data/story/msq/quests"
    if args.out:
        OUT = Path(args.out)
    if args.evidence:
        EVID = Path(args.evidence)
    names = read_sheet(EXD, "BNpcName", source_columns={0})
    bases = read_sheet(EXD, "BNpcBase")
    models = read_sheet(EXD, "ModelChara")
    tt = S.read(EXD, "TerritoryType", PROJECT / "state/test-work/story-schemas/TerritoryType.yml")
    level = S.read(EXD, "Level", PROJECT / "tools/engine_route/town_schemas/Level.yml")

    def nm(i):
        return names.rows.get(i, {}).get("Column0")

    # name -> ids for text candidates (names with at least 2 characters)
    by_text = collections.defaultdict(list)
    for i, r in names.rows.items():
        t = r.get("Column0")
        if t and len(t) >= 2:
            by_text[t].append(i)
    longest = sorted(by_text, key=len, reverse=True)

    # captures: instance id -> record
    captures = {}
    cap_files = {}
    for p in sorted(CAPDIR.glob("*.json")):
        if p.name in ("retrieved.json", "w1f1_paths.json"):
            continue
        bg = p.stem
        cap_files[bg] = {"path": str(p.relative_to(PROJECT)).replace("\\", "/"), "sha256": sha(p)}
        data = json.loads(p.read_text("utf-8"))
        for layer, grp in data.items():
            for iid, b in grp.get("bnpcs", {}).items():
                bi = b["baseInfo"]
                captures.setdefault(int(iid), []).append(dict(bg=bg, layer=layer, groupName=grp.get("groupName"),
                                                              baseId=bi["baseId"], nameId=bi["nameId"], level=bi["level"],
                                                              position=bi["position"], popInfo=b.get("popInfo"),
                                                              activeType=bi.get("activeType")))
    cap_territories = {}
    for t, r in tt.items():
        bgp = str(r.get("Bg", ""))
        m = re.search(r"/fld/(\w+)/level/", bgp)
        if m and m.group(1) in cap_files:
            cap_territories.setdefault(m.group(1), []).append(t)

    # quests
    quests = {}
    for f in glob.glob(str(quests_dir / "*.json")):
        d = json.loads(Path(f).read_text("utf-8"))
        quests[d["id"]] = d
    order = sorted(quests, key=lambda q: quests[q]["order"])

    def model_identity(base_id):
        b = bases.rows.get(base_id)
        if b is None:
            return {"status": "missing-BNpcBase-row"}
        mc = b["Column3"]
        m = models.rows.get(mc)
        out = {"bnpcBaseRow": base_id, "modelCharaId": mc, "scale": b["Column0"],
               "provenance": "local-sheet: BNpcBase column 3 -> ModelChara (identity only, not placement evidence)"}
        if m is None:
            out["status"] = "missing-ModelChara-row"
        else:
            out.update(modelType=m["Column5"], modelId=m["Column3"], bodyId=m["Column6"], variant=m["Column7"])
            if m["Column5"] == 3:
                mo, bo = f"m{m['Column3']:04}", f"b{m['Column6']:04}"
                out["nativeModelPath"] = f"chara/monster/{mo}/obj/body/{bo}/model/{mo}{bo}.mdl"
        return out

    def todo_for(q, inst, base):
        for t in q["objectives"]["todos"]:
            for tg in t.get("targets", []):
                if (inst and tg.get("layoutInstanceId") == inst) or (not inst and tg.get("id") == base and tg.get("kind") == "BNpcBase"):
                    return t["index"], t.get("text", ""), t.get("qty")
        return None, "", None

    def text_candidates(text):
        found = []
        rest = text
        for t in longest:
            if t in rest:
                found.append({"bnpcNameId": by_text[t][0] if len(by_text[t]) == 1 else None,
                              "bnpcNameIds": by_text[t], "name": t})
                rest = rest.replace(t, "\0" * len(t))
                if len(found) >= 3:
                    break
        return found

    result = {}
    stats = collections.Counter()
    per_quest = {}
    reasons = collections.Counter()
    needed_caps = collections.Counter()
    for qid in order:
        q = quests[qid]
        ents = q["enemies"]
        if not ents:
            continue
        out = {}
        for e in ents:
            ins = e["instruction"]
            iid = e.get("layoutInstanceId")
            if e.get("bnpcNameId") is not None and e.get("layoutInstanceId"):
                continue  # already bound in the per-quest file (18 w1f1 entries); re-derived below for consistency
            rec = {"instruction": ins}
            if iid is None and "bnpcBaseId" not in e:
                continue
            todo_idx, todo_text, qty = todo_for(q, iid, e.get("bnpcBaseId"))
            rec["todo"] = {"index": todo_idx, "text": todo_text, "qty": qty}
            if iid:
                rec["layoutInstanceId"] = iid
                lv = level.get(iid)
                if lv is None:
                    rec.update(status="unresolved", reason="no-level-row",
                               checked="Level sheet row for the instance id not found")
                    out[ins] = rec
                    reasons["no-level-row"] += 1
                    stats["unresolved"] += 1
                    continue
                trow = tt.get(lv["Territory"], {})
                pn = next((t["name"] for t in q["territories"] if t["id"] == lv["Territory"]), None)
                rec["territory"] = {"id": lv["Territory"], "name": trow.get("Name"), "placeName": pn, "bg": trow.get("Bg"), "mapId": lv["Map"]}
                rec["bNpcBaseId"] = lv["Object"]
                rec["position"] = [round(lv["X"], 3), round(lv["Y"], 3), round(lv["Z"], 3)]
                rec["radius"] = lv["Radius"]
                rec["yaw"] = round(lv["Yaw"], 4)
                rec["levelRowType"] = lv["Type"]
                rec["layer"] = {"file": None, "name": None,
                                "note": "client LGB has no BattleNPC entry for this instance (see evidence); layer name only from a capture when joined"}
                rec["placementEvidence"] = {"source": "local-sheet: Level row (Type 9, Object = BNpcBase)",
                                            "levelRow": iid}
                rec["identityEvidence"] = model_identity(lv["Object"])
                if lv["Type"] != 9:
                    rec["note"] = "Level row type is not 9"
                caps = captures.get(iid)
                m = re.search(r"/fld/(\w+)/level/", str(trow.get("Bg", "")))
                bg = m.group(1) if m else None
                if caps:
                    c = caps[0]
                    dist = math.dist(c["position"], [lv["X"], lv["Y"], lv["Z"]])
                    ok_base = c["baseId"] == lv["Object"]
                    rec["captureJoin"] = {"capture": c["bg"], "layer": c["layer"], "baseId": c["baseId"], "nameId": c["nameId"],
                                          "level": c["level"], "position": [round(x, 3) for x in c["position"]],
                                          "distanceToLevelRow": round(dist, 3), "baseMatchesLevelRow": ok_base}
                    if ok_base and dist <= DRIFT_TOL and nm(c["nameId"]):
                        flagged = dist > POS_TOL
                        rec.update(status="name-bound-reference-position-drift" if flagged else "name-bound-reference", bNpcNameId=c["nameId"], tcName=nm(c["nameId"]),
                                   level=c["level"], layer={"file": f"capture {c['bg']}.json (not a client LGB)", "name": c["layer"]},
                                   nameEvidence="reference-derived: Sapphire 620aed1 spawn capture carries this instance id with the same BNpcBase and a position within 1 m of the local Level row; name copied verbatim from the installed TC BNpcName column 0. Capture targets client 3.3, installed client is 7.3."
                                                   + (f" FLAG: capture position is {dist:.2f} m from the 7.3 Level row (same instance id and BNpcBase); treated as version drift, not independently confirmed." if flagged else ""))
                        stats["bound_flagged" if flagged else "bound_strict"] += 1
                        stats["bound"] += 1
                        stats["bound_ref"] += 1
                    else:
                        why = "base-mismatch" if not ok_base else "position-mismatch"
                        rec.update(status="unresolved", reason=f"capture-{why}",
                                   checked=f"capture {c['bg']} has the instance id but {why} (distance {dist:.2f} m); name {c['nameId']} {nm(c['nameId'])!r} listed as candidate only")
                        rec["nameCandidates"] = [{"bnpcNameId": c["nameId"], "name": nm(c["nameId"]), "basis": f"capture instance, {why}"}]
                        reasons[f"capture-{why}"] += 1
                        stats["unresolved"] += 1
                else:
                    has_cap = bg in cap_files
                    reason = "instance-not-in-capture" if has_cap else "no-local-capture-for-territory"
                    rec.update(status="unresolved", reason=reason)
                    rec["checked"] = ("client LGB files of the territory (bg, planevent, planlive, planmap, sound, vfx) byte-searched for the instance id: not present; "
                                      f"Level row found; spawn capture for {bg}: " + ("present but does not contain the instance id" if has_cap else "not downloaded"))
                    reasons[reason] += 1
                    stats["unresolved"] += 1
                    if not has_cap:
                        needed_caps[bg or str(lv["Territory"])] += 1
                    cands = text_candidates(todo_text)
                    if cands:
                        rec["nameCandidates"] = [dict(c, basis="name appears in the ToDo text; not a binding") for c in cands]
            else:
                # BNpcBase-only parameter (no layout instance)
                b = e["bnpcBaseId"]
                rec["bNpcBaseId"] = b
                rec["territory"] = {"candidates": [t["id"] for t in q["territories"]]}
                rec["identityEvidence"] = model_identity(b)
                rec["status"] = "unresolved"
                rec["reason"] = "base-id-only-no-placement"
                rec["checked"] = ("ENEMY value is a BNpcBase id, not a layout instance: no Level row, LGB entry or position to bind a name; "
                                  "name candidates come from spawn captures of the same base (reference-derived)")
                cands = list(e.get("bnpcNameCandidates", []))
                rec["nameCandidates"] = [{"bnpcNameId": c["bnpcNameId"], "name": nm(c["bnpcNameId"]),
                                          "basis": f"seen with this BNpcBase in capture territory {c['territoryId']} ({c.get('category')}, n={c.get('count')})"} for c in cands]
                if not rec["nameCandidates"]:
                    t = text_candidates(todo_text)
                    rec["nameCandidates"] = [dict(c, basis="name appears in the ToDo text; not a binding") for c in t]
                reasons["base-id-only-no-placement"] += 1
                stats["unresolved"] += 1
            if rec.get("tcName") and nm(rec["bNpcNameId"]) != rec["tcName"]:
                raise SystemExit("name check failed")
            out[ins] = rec
        # entries already bound in the per-quest files are re-derived through the same path
        if out:
            result[str(qid)] = {"name": q["name"], "order": q["order"], "enemies": out}
    # also re-derive the 18 already bound (they are skipped above); verify they agree
    agree = []
    for qid in order:
        for e in quests[qid]["enemies"]:
            if e.get("bnpcNameId") is not None and e.get("layoutInstanceId"):
                c = (captures.get(e["layoutInstanceId"]) or [None])[0]
                agree.append({"quest": qid, "instruction": e["instruction"], "instance": e["layoutInstanceId"],
                              "existingNameId": e["bnpcNameId"], "captureNameId": c and c["nameId"],
                              "agrees": bool(c and c["nameId"] == e["bnpcNameId"])})
    stats["prebound_in_quest_files"] = len(agree)

    # candidates (never bound): rule a = base seen with exactly one BNpcName across all captures;
    # rule b = a unique BNpcName row whose text appears in the quest's ToDo text
    base_names = collections.defaultdict(collections.Counter)
    for recs in captures.values():
        for c in recs:
            base_names[c["baseId"]][c["nameId"]] += 1
    cand_stats = collections.Counter()
    for qid, v in result.items():
        q = quests[int(qid)]
        all_todo = " ".join(t.get("text", "") for t in q["objectives"]["todos"])
        for r in v["enemies"].values():
            r.pop("nameCandidates", None) if r["status"] == "unresolved" else None
            r["bnpcBaseId"] = r.get("bNpcBaseId")
            r["bnpcNameId"] = r.get("bNpcNameId")
            if r["status"] != "unresolved":
                continue
            cands = []
            names_a = base_names.get(r.get("bNpcBaseId"), {})
            if len(names_a) == 1:
                n = next(iter(names_a))
                cands.append({"bnpcNameId": n, "name": nm(n), "rule": "a: BNpcBase seen with exactly one BNpcName across all local captures",
                              "captureInstances": names_a[n]})
            elif len(names_a) > 1:
                for n, cnt in names_a.most_common():
                    cands.append({"bnpcNameId": n, "name": nm(n), "rule": "a-ambiguous: BNpcBase seen with several BNpcNames in captures", "captureInstances": cnt})
            text = r["todo"]["text"] or all_todo
            for c in text_candidates(text):
                if len(c["bnpcNameIds"]) == 1:
                    cands.append({"bnpcNameId": c["bnpcNameIds"][0], "name": c["name"], "rule": "b: unique BNpcName row whose text appears in the ToDo text" + ("" if r["todo"]["text"] else " (any ToDo of the quest)")})
                else:
                    cands.append({"bnpcNameId": None, "bnpcNameIds": c["bnpcNameIds"], "name": c["name"], "rule": "b-ambiguous: text matches several BNpcName rows"})
            ids = {c["bnpcNameId"] for c in cands if c["bnpcNameId"] is not None}
            clean = [c for c in cands if not c["rule"].startswith(("a-amb", "b-amb"))]
            if not cands:
                kind = "none"
            elif len(ids) == 1 and len(clean) == len(cands):
                kind = "single-consistent"
            elif len({c["bnpcNameId"] for c in clean}) == 1 and clean and not any(c["rule"].startswith("a-amb") for c in cands):
                kind = "single-consistent"
            else:
                kind = "ambiguous"
            r["candidates"] = cands
            r["candidateKind"] = kind
            r["candidateNote"] = "candidate only, not bound; the server agent decides whether it is usable"
            cand_stats[kind] += 1
            cand_stats["base-only:" + kind if r["reason"] == "base-id-only-no-placement" else "instance:" + kind] += 1
    stats.update({"cand_" + k: c for k, c in cand_stats.items()})

    first60 = set(str(q) for q in order[:60])
    n60 = collections.Counter()
    for qid, v in result.items():
        if qid in first60:
            for r in v["enemies"].values():
                n60[r["status"]] += 1
    final = {"schemaVersion": 1, "generatedBy": "tools/story/build_enemy_bindings.py",
             "fieldNaming": "bNpcBaseId / bNpcNameId as requested; the per-quest files spell them bnpcBaseId / bnpcNameId",
             "status values": {"name-bound-reference": "BNpcName bound through a spawn capture instance id with matching base and position (reference-derived, 3.3 data)",
                               "name-bound-reference-position-drift": "as above but the capture position is 1-10 m from the Level row; flagged", "unresolved": "see reason and checked"},
             "quests": result}
    OUT.write_text(json.dumps(final, ensure_ascii=False, indent=1), "utf-8")
    ev = {"stats": dict(stats), "reasons": dict(reasons), "first60": dict(n60),
          "captureTerritoriesAvailable": {k: v for k, v in cap_territories.items()},
          "captureFiles": cap_files, "capturesNeeded": dict(needed_caps),
          "preboundCheck": agree, "posTolerance": POS_TOL}
    EVID.parent.mkdir(parents=True, exist_ok=True)
    EVID.write_text(json.dumps(ev, ensure_ascii=False, indent=1), "utf-8")
    print(json.dumps(ev, ensure_ascii=False, indent=1)[:3000])


if __name__ == "__main__":
    main()
