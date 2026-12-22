"""Audit unresolved hunts using quest objectives, placement identities and count evidence.

This tool never generates a death event. A map hint, a name candidate or a
repeated placement is insufficient to certify a distinct combat target.
"""
from collections import Counter
import json
from pathlib import Path

from paired import ROOT, msq_batch
from locate import volume, catalog, check

HERE = Path(__file__).resolve().parent


def placements(mob):
    nested=mob.get("placement",{}).get("levelRows",[])
    if nested:
        return nested
    # Older definitions store a Level reference directly on each enemy.
    # Check the type against the native row below, never infer it from slot.
    return [mob] if mob.get("levelRow") else []


def native_levels(steps):
    # Read all referenced TC rows once, without enumerating unrelated assets.
    import ambient_expansion as tc
    ids = {p["levelRow"] for step in steps for mob in step["kills"]
           for p in placements(mob) if p.get("levelRow")}
    if not ids:
        return {}
    return tc.tc.read(tc.EXD, "Level", rows=ids)


def site_match(pos, base, raw):
    if not raw or (raw["Column5"],raw["Column6"],raw["Column9"]) != (9,base,pos.get("territoryId")):
        return False
    if pos.get("levelObject") not in (None, base) or pos.get("levelType") not in (None,9):
        return False
    point = pos.get("position") or []
    return len(point)==3 and all(abs(raw[f"Column{i}"]-value) <= 0.001 for i,value in enumerate(point))


def verify_receipt(receipt):
    source = (ROOT/"src/Reimagined.Runs/ChapterHunt.cs").read_text(encoding="utf-8-sig")
    required = {68056:6,68082:4,69979:3}
    check(sorted(r["id"] for r in receipt["results"])==sorted(required),"hunt coverage")
    for row in receipt["results"]:
        q=row["id"]
        seq=required[q]
        ctx=msq_batch.context(ROOT,q)
        step, = [s for s in ctx["definition"]["steps"] if s["seq"]==seq]
        sites=native_levels([step])
        expected=set()
        for mob in step["kills"]:
            for pos in mob["placement"]["levelRows"]:
                site=pos["levelRow"]
                base=mob["bnpcBaseId"]
                check(site_match(pos,base,sites.get(site)), "hunt placement mismatch")
                check(f"({q},{seq},{pos['territoryId']},{base},{site})" in source, "missing hunt rule")
                expected.add(site)
        check(row["paid"] and row["replayDenied"] and row["denied"]>=7*len(expected)
              and len(row["sites"])==len(expected)==step["todos"][0]["qty"]
              and set(row["sites"])==expected,"invalid hunt receipt")


def classify(step, levels):
    todo, = step["todos"]
    qty = todo["qty"]
    seen = set()
    ambiguous = set()
    ids = set()
    reasons = set()
    candidates = []
    if any(x.get("sheet")=="EventItem" for x in todo.get("textMacros",[])):
        reasons.add("item-outcome")
    if set(step.get("kinds",[]))-{"kill"} or step.get("targetEnpc") or step.get("targetEobj"):
        reasons.add("trigger-required")
    if not step["kills"]:
        reasons.add("missing-listener")
    for mob in step["kills"]:
        base = mob["bnpcBaseId"]
        names = mob.get("names") or []
        name = names[0].get("bnpcNameId") if len(names) == 1 else None
        status = mob.get("nameStatus")
        macro_ids={x.get("id") for x in todo.get("textMacros",[]) if x.get("sheet")=="BNpcName"}
        named_by_todo=(status=="bound-text-macro" and len(step["kills"])==1 and macro_ids=={name})
        if not name or not (status=="bound-reference-observation" or named_by_todo):
            reasons.add("unverified-name")
        if mob["todoIndex"] != todo["index"]:
            reasons.add("other-objective")
        sites = []
        recovered = []
        for pos in placements(mob):
            key = (pos.get("territoryId"), pos.get("levelRow"))
            if not all(key) or not site_match(pos,base,levels.get(key[1])):
                reasons.add("indirect-location")
                continue
            if pos.get("levelObject") is None:
                recovered.append(key[1])
            if key in seen:
                ambiguous.add(key)
            seen.add(key)
            sites.append(key)
        if not sites:
            reasons.add("missing-placement")
        ids.add(base)
        candidates.append(dict(base=base, nameSource=status, sites=sites, recovered=recovered))
    if ambiguous:
        reasons.add("shared-site")
    if not qty or len(seen) != qty:
        reasons.add("placement-count")
    if len(ids) != len(candidates) and not all(m.get("levelRow") for m in step["kills"]):
        reasons.add("repeated-base")
    return dict(quantity=qty, distinctSites=len(seen), flags=sorted(reasons), candidates=candidates)


def ambient_matches(inputs,checks):
    # Observation IDs may exceed UInt32. Keep them distinct from Level IDs.
    import hashlib
    import math
    root=ROOT/"data/original-client"
    index=json.loads((root/"ambient-expansion.json").read_bytes())
    paths={int(path.stem):path for pattern in ("spawns-shb","e27-xter-hw/spawns",
            "ew-territories/spawns-ew","spawns-dt") for path in (root/pattern).glob("*.json")
            if path.stem.isdecimal()}
    for (_,_,step),result in zip(inputs,checks,strict=True):
        if "missing-placement" not in result["flags"]:
            continue
        areas=step.get("areaRows",[])
        zones={x["territoryId"] for x in areas}
        if len(zones)!=1 or not zones.issubset(paths):
            continue
        zone,=zones
        data=paths[zone].read_bytes().replace(bytes([13,10]),bytes([10]))
        check(hashlib.sha256(data).hexdigest()==index["sources"][str(zone)].lower(),"spawn digest")
        doc=json.loads(data)
        check(doc["territory"]["territoryType"]==zone,"wrong spawn territory")
        for mob,target in zip(step["kills"],result["candidates"],strict=True):
            if target["sites"] or len(mob.get("names",[]))!=1:
                continue
            pair=[target["base"],mob["names"][0]["bnpcNameId"]]
            if pair not in index["zones"][str(zone)]:
                continue
            points=[point for group in doc["ambient"]
                    if [group["bnpcBase"]["value"],group["bnpcName"]["id"]["value"]]==pair
                    for point in group["points"]]
            check(len({p["instanceId"] for p in points})==len(points),"duplicate ambient id")
            ranges=[min(math.dist(a["position"],pt["position"])-a["radius"] for a in areas)
                    for pt in points]
            target["ambient"]=dict(zone=zone,name=pair[1],observed=len(points),
                inHint=sorted(pt["instanceId"] for dist,pt in zip(ranges,points) if dist<=0))
        if all(c.get("ambient",{}).get("observed") for c in result["candidates"]):
            result["flags"].remove("missing-placement")
            result["flags"].append("ambient-only")
            result["flags"].sort()


def audit():
    pending = json.loads((HERE/"remaining.json").read_bytes())
    check(catalog()[0] == json.loads((HERE/"offline.json").read_bytes())["catalog"], "catalog changed")
    ids = [i for batch in pending["marginalBatches"] for i in batch["potential"]]
    check(len(ids) == len(set(ids)) == pending["remainingAfterSource"], "bad work queue")
    by_id = {q: row for v in catalog()[1] for q,row in volume(v).items()}
    inputs = []
    for q in ids:
        stages = [s["seq"] for s in by_id[q]["steps"] if s["block"] == "kill"]
        if not stages:
            continue
        ctx = msq_batch.context(ROOT,q)
        for seq in stages:
            step, = [s for s in ctx["definition"]["steps"] if s["seq"] == seq]
            inputs.append((q,seq,step))
    levels=native_levels([s for _,_,s in inputs])
    checks=[dict(quest=q,seq=seq,**classify(step,levels)) for q,seq,step in inputs]
    ambient_matches(inputs,checks)
    return dict(quests=len({r["quest"] for r in checks}), stages=len(checks),
                reviewOnly=[[r["quest"],r["seq"]] for r in checks if not r["flags"]],
                overlappingFlags=Counter(k for r in checks for k in r["flags"]), rows=checks)


if __name__ == "__main__":
    print(json.dumps(audit(),sort_keys=True))
