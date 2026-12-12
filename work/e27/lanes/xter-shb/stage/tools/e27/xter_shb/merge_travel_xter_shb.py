"""Merge the travel supplements into the files ClientTravel.Load reads (data/original-client/travel/{zone-lines,aetherytes,territories}.json).

Supplements are every sibling file named zone-lines-<tag>.json, aetherytes-<tag>.json, territories-<tag>.json (tags: shb, xter-shb, ew, hw, sb ...).
Records are de-duplicated by key (exitInstanceId / aetheryteId / territory); a key already in the base file wins, a duplicate between supplements
must be identical or the run stops. Teleport-fee inputs (territories-<tag>.json teleportCostInputs) go to aetherytes.json teleportCost.inputsPerTerritory;
aetheryte aethernetGroups of supplements are unioned into aethernetGroups. Counts are recomputed. Idempotent.
Run: python -I -B -X utf8 tools/e27/xter_shb/merge_travel_xter_shb.py [--root REPO] [--dir DIR] [--out DIR]   (default: merge in place; --out writes copies)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--root", default=None)
ap.add_argument("--dir", default=None, help="travel directory (default data/original-client/travel)")
ap.add_argument("--out", default=None, help="write the merged files here instead of in place")
a = ap.parse_args()
ROOT = Path(a.root).resolve() if a.root else Path(__file__).resolve().parents[3]
D = Path(a.dir) if a.dir else ROOT / "data/original-client/travel"
O = Path(a.out) if a.out else D


def load(p): return json.loads(p.read_text("utf-8"))


def save(p, o):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(o, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")


def merge(records, supplements, key, what):
    base = {key(r) for r in records}
    added = {}
    out = list(records)
    for name, recs in supplements:
        for r in recs:
            k = key(r)
            if k in base: continue                       # the base file wins
            if k in added:
                if added[k] != r: sys.exit("%s: key %r differs between supplements (%s)" % (what, k, name))
                continue
            added[k] = r; out.append(r)
    return out


def supplements(prefix, field):
    res = []
    for p in sorted(D.glob(prefix + "-*.json")):
        d = load(p)
        res.append((p.name, d.get(field, []), d))
    return res


# zone lines
zl = load(D / "zone-lines.json")
sups = supplements("zone-lines", "zoneLines")
before = len(zl["zoneLines"])
zl["zoneLines"] = merge(zl["zoneLines"], [(n, r) for n, r, _ in sups], lambda r: r["exitInstanceId"], "zone-lines")
zl["counts"]["zoneLines"] = len(zl["zoneLines"])
zl["counts"]["withDestination"] = sum(1 for r in zl["zoneLines"] if r.get("destPosition"))
zl["counts"]["backgrounds"] = len({r["bg"] for r in zl["zoneLines"]})
zl["mergedSupplements"] = [n for n, _, _ in sups]
save(O / "zone-lines.json", zl)
print("zone-lines:", before, "->", len(zl["zoneLines"]), [n for n, _, _ in sups])

# aetherytes (+ teleport fee inputs from the territory supplements)
ae = load(D / "aetherytes.json")
sups = supplements("aetherytes", "aetherytes")
before = len(ae["aetherytes"])
ae["aetherytes"] = merge(ae["aetherytes"], [(n, r) for n, r, _ in sups], lambda r: r["aetheryteId"], "aetherytes")
groups = {str(k): list(v) for k, v in ae.get("aethernetGroups", {}).items()}
for _, _, d in sups:
    for g, members in d.get("aethernetGroups", {}).items():
        groups[str(g)] = sorted(set(groups.get(str(g), [])) | set(members))
ae["aethernetGroups"] = dict(sorted(groups.items(), key=lambda kv: int(kv[0])))
fee = ae["teleportCost"]["inputsPerTerritory"]
for p in sorted(D.glob("territories-*.json")):
    for t, v in load(p).get("teleportCostInputs", {}).get("inputsPerTerritory", {}).items():
        fee.setdefault(t, v)
ae["counts"].update({"rows": len(ae["aetherytes"]), "teleportListed": sum(1 for r in ae["aetherytes"] if r.get("teleportListed")),
                     "aethernetShards": sum(1 for r in ae["aetherytes"] if r.get("kind") == "aethernet-shard"),
                     "withArrival": sum(1 for r in ae["aetherytes"] if r.get("arrival")), "withoutArrival": sum(1 for r in ae["aetherytes"] if not r.get("arrival"))})
ae["mergedSupplements"] = [n for n, _, _ in sups]
save(O / "aetherytes.json", ae)
print("aetherytes:", before, "->", len(ae["aetherytes"]), "fee inputs", len(fee))

# territories
tr = load(D / "territories.json")
sups = supplements("territories", "territories")
before = len(tr["territories"])
tr["territories"] = merge(tr["territories"], [(n, r) for n, r, _ in sups], lambda r: r["territory"], "territories")
tr["counts"] = {"territories": len(tr["territories"]), "mountAllowed": sum(1 for t in tr["territories"] if t["mountAllowed"])}
tr["mergedSupplements"] = [n for n, _, _ in sups]
save(O / "territories.json", tr)
print("territories:", before, "->", len(tr["territories"]))
