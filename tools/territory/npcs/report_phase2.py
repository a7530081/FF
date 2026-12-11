"""Per-pack accounting of the phase-2 NPC appearance conversion (2026-12-05).  Reads the manifests only.
Rules: an appearance key is `new` for the first pack in list order that uses it, `reused` if the four first manifests or an earlier pack use it.
Disk = sum of sceneBytes of the keys that are new for the pack (textures live in the shared store and are not counted per pack).
Writes evidence/territories/town-npcs/phase2-report.json and prints a table.  Run: python -B -I -X utf8 tools/territory/npcs/report_phase2.py
"""
import collections, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
OLD = ("w1t1", "w1t2", "w1f1", "w1f2")
NEW = ["w1e4", "s1t1", "s1t2", "f1t1", "f1t2", "s1f4", "f1f1", "w1e6", "w1f3", "w1f4", "f1f2", "f1f3", "s1f5", "f1f4", "s1f2", "s1f3", "r1f1", "l1f1", "w1f5", "s1f1"]
M = lambda b: json.loads((ROOT / f"data/territories/npcs/{b}.appearance.json").read_text("utf-8"))
seen, races_seen = set(), set()
for b in OLD:
    m = M(b)
    seen |= set(m["appearances"]); races_seen |= {a.get("raceModel") for a in m["appearances"].values() if a.get("raceModel")}
rep = {}
for b in NEW:
    m = M(b)
    pl = m["placements"]; ap = m["appearances"]
    tiers = collections.Counter(p["tier"] for p in pl)
    new = [k for k in ap if k not in seen]
    races = collections.Counter(a.get("raceModel") for a in ap.values() if a.get("raceModel"))
    newraces = sorted(r for r in races if r not in races_seen)
    wf = collections.Counter(); wg = collections.Counter()
    for a in ap.values():
        if a.get("weaponAttach"):
            wf[f"{a['weaponAttach']['family']}:{a['weaponAttach']['evidence'].split(':')[0]}"] += 1
        if a.get("weaponGap"):
            wg[f"{a['weaponGap']['kind']}:{a['weaponGap']['detail'][:90]}"] += 1
    nonhuman = [p for p in pl if p["modelKind"] in ("monster", "demihuman")]
    rep[b] = {"placements": len(pl), "byTier": dict(sorted(tiers.items())), "withAppearance": sum(1 for p in pl if p["appearance"]),
              "noAppearance": [(p["baseId"], p["name"], p["skipReason"]) for p in pl if not p["appearance"]][:12], "noAppearanceCount": sum(1 for p in pl if not p["appearance"]),
              "distinct": len(ap), "new": len(new), "reused": len(ap) - len(new), "newRaceModels": newraces,
              "nonHumanPlacements": len(nonhuman), "nonHumanWithAppearance": sum(1 for p in nonhuman if p["appearance"]),
              "posed": sum(1 for p in pl if p["pose"] != "standing"), "weaponFamilies": dict(wf), "weaponGaps": dict(wg),
              "diskNewMB": round(sum(ap[k].get("sceneBytes") or 0 for k in new) / 1e6, 1)}
    seen |= set(ap); races_seen |= set(races)
(ROOT / "evidence/territories/town-npcs/phase2-report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), "utf-8")
for b, r in rep.items():
    print(b, r["placements"], r["byTier"], "app", r["withAppearance"], "none", r["noAppearanceCount"], "distinct", r["distinct"], "new", r["new"], "reused", r["reused"], "newRace", r["newRaceModels"],
          "nonhuman", r["nonHumanWithAppearance"], "/", r["nonHumanPlacements"], "posed", r["posed"], "MB", r["diskNewMB"])
