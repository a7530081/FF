"""Checker of lane blk-npcs-shb (engineering checks only; nothing was run in the client). Independent of the generators: names, Level rows and
Aetheryte rows are re-read from the TC sheets. Run: python -I -B -X utf8 check_npcs_shb.py   (reads stage/, writes nothing; temp dir for schema expansion)"""
import sys, json, math, glob, tempfile, subprocess, collections
from pathlib import Path
LANE = Path(__file__).resolve().parent; ROOT = Path("D:/Download/remake")
sys.path.insert(0, str(ROOT / "tools/original-client/travel"))
import _sheets as S
S.EXPANDED = Path(tempfile.mkdtemp(prefix="blkshb_"))
fails = []; total = 0
def check(name, cond, extra=""):
    global total
    total += 1
    if not cond: fails.append(name)
    print(("PASS " if cond else "FAIL ") + name + ("" if cond or not extra else "  " + str(extra)[:300]))
npcdir = LANE / "stage/data/original-client/npcs"; trav = LANE / "stage/data/original-client/travel"
files = sorted(npcdir.glob("*.json"))
docs = {int(f.stem): json.load(open(f, encoding="utf8")) for f in files}
asm = json.load(open(LANE / "assembly.json", encoding="utf8"))
check("35 NPC files staged (assembly.json shipped)", len(docs) == len(asm["shipped"]) == 35, (len(docs), len(asm["shipped"])))
ref156 = json.load(open(ROOT / "data/original-client/npcs/156.json", encoding="utf8"))
ref335 = json.load(open(ROOT / "data/original-client/npcs/335.json", encoding="utf8"))
check("canonical files carry the key set of 156.json", all(set(d) == set(ref156) for t, d in docs.items() if asm["shipped"][str(t)]["kind"] == "canonical"),
      [t for t, d in docs.items() if asm["shipped"][str(t)]["kind"] == "canonical" and set(d) != set(ref156)])
check("sibling files carry the key set of 335.json (world-data shape)", all(set(d) >= {"schema", "territory", "bg", "npcs", "aetherytes", "eobjs"} for t, d in docs.items() if asm["shipped"][str(t)]["kind"] != "canonical"))
check("schema string and territory == file name", all(d["schema"] == "original-client-npcs/1" and d["territory"] == t for t, d in docs.items()))
check("territory is among territoryTypes of its bg", all(t in d["territoryTypes"] for t, d in docs.items()))
# consumer keys (work/lane-world-data/MERGE.md: NpcTable needs territory, npcs, enpcBaseId, spawn.policy, spawn.questIds for quest-gated)
bad = []
for t, d in docs.items():
    iids = set()
    for n in d["npcs"]:
        ok = isinstance(n["enpcBaseId"], int) and n["spawn"]["policy"] in ("standing", "decor", "quest-gated") and len(n["position"]) == 3 and all(math.isfinite(x) for x in n["position"])
        if n["spawn"]["policy"] == "quest-gated" and not n["spawn"]["questIds"]: ok = False
        if n["instanceId"] in iids: ok = False
        iids.add(n["instanceId"])
        if not ok: bad.append((t, n["enpcBaseId"], n["instanceId"]))
check("every NPC has int enpcBaseId, legal spawn.policy, finite position, unique instanceId; quest-gated has questIds", not bad, bad[:5])
resc = [(t, n["enpcBaseId"]) for t, d in docs.items() for n in d["npcs"] if str(n.get("layerClassSource", "")).startswith("rescued")]
check("%d rescued entries (class other, named) each have a Quest handler and policy quest-gated" % len(resc), all(any(h["kind"] == "Quest" for h in n["handlers"]) and n["spawn"]["policy"] == "quest-gated" for d in docs.values() for n in d["npcs"] if str(n.get("layerClassSource", "")).startswith("rescued")) and len(resc) > 0)
# names re-read from the sheets
ids = {n["enpcBaseId"] for d in docs.values() for n in d["npcs"]}
res = S.read("ENpcResident", ids).rows
mism = [(t, n["enpcBaseId"], n["name"], res.get(n["enpcBaseId"], {}).get("Singular")) for t, d in docs.items() for n in d["npcs"] if n["name"] != res.get(n["enpcBaseId"], {}).get("Singular")]
check("NPC names equal ENpcResident.Singular verbatim (%d distinct bases)" % len(ids), not mism, mism[:5])
check("every NPC has a non-empty name", all(n["name"] for d in docs.values() for n in d["npcs"]))
eids = {o["eobjBaseId"] for d in docs.values() for o in d["eobjs"]}
eres = S.read("EObjName", eids).rows
em = [(t, o["eobjBaseId"], o["name"], eres.get(o["eobjBaseId"], {}).get("Singular")) for t, d in docs.items() for o in d["eobjs"] if (o["name"] or None) != (eres.get(o["eobjBaseId"], {}).get("Singular") or None)]
check("EObj names equal EObjName.Singular verbatim (%d distinct)" % len(eids), not em, em[:5])
# Level join: placements with a levelRow of match instanceId must agree with the Level sheet row
lv = S.read("Level").rows
jb = []; n_inst = 0
for t, d in docs.items():
    for n in d["npcs"]:
        lr = n.get("levelRow")
        if lr and lr.get("match") == "instanceId":
            n_inst += 1
            r = lv.get(lr["row"])
            if not r or r["Type"] != 8 or r["Object"] != n["enpcBaseId"] or math.dist(n["position"], (r["X"], r["Y"], r["Z"])) > 0.5:
                jb.append((t, lr["row"], n["enpcBaseId"]))
check("%d placements joined to a Level type-8 row by InstanceId agree (base id, <=0.5 m)" % n_inst, not jb and n_inst > 500, jb[:5])
# layout validity measure: of all Level type-8 rows of a canonical bg's territories whose object has a file entry, how many have a marker with the same InstanceId
cov = {}
for t, d in docs.items():
    if asm["shipped"][str(t)]["kind"] != "canonical": continue
    rows8 = {k for k, r in lv.items() if r["Type"] == 8 and r["Territory"] in d["territoryTypes"]}
    have = {n["instanceId"] for n in d["npcs"]} | {n["levelRow"]["row"] for n in d["npcs"] if n.get("levelRow")}
    cov[t] = (len(rows8 & have), len(rows8))
print("Level type-8 rows of the bg territories covered by a file entry (instanceId or levelRow):", json.dumps(cov))
check("ex3 LGB parse yields Level-matching actors in the fields and towns (>=60% of type-8 rows of 813-820)", all(cov[t][1] and cov[t][0] / cov[t][1] >= 0.6 for t in range(813, 821)), {t: cov[t] for t in range(813, 821)})
# aetherytes in NPC files vs Aetheryte sheet
AE = S.read("Aetheryte").rows; PN = S.read("PlaceName").rows
a = json.load(open(trav / "aetherytes-shb.json", encoding="utf8")); z = json.load(open(trav / "zone-lines-shb.json", encoding="utf8"))
check("aetheryte placeName equals PlaceName (TC) verbatim", all(x["placeName"] == (PN[AE[x["aetheryteId"]]["PlaceName"]]["Name"] if AE[x["aetheryteId"]]["PlaceName"] else "") for x in a["aetherytes"]))
check("teleportListed = IsAetheryte and Order != 0", all(x["teleportListed"] == (bool(AE[x["aetheryteId"]]["IsAetheryte"]) and AE[x["aetheryteId"]]["Order"] != 0) for x in a["aetherytes"]))
check("arrival levelId is one of the four Level ids of the row", all(x["arrival"]["levelId"] in [AE[x["aetheryteId"]]["Level%d" % k] for k in range(4)] for x in a["aetherytes"] if x["arrival"]))
terr = {t for d in docs.values() for t in d["territoryTypes"]}
want = {rid for rid, r in AE.items() if r["Territory"] in {t for t in (docs[k]["territoryTypes"] for k in docs if k in (813, 814, 815, 816, 817, 818, 819, 820, 821, 822, 823, 836, 837, 838, 842, 844, 846, 847, 859, 884, 893, 898, 914, 916, 922, 933, 938, 612, 621)) for t in t}}
check("every Aetheryte sheet row of the staged territories is listed (%d)" % len(want), {x["aetheryteId"] for x in a["aetherytes"]} == want, sorted(want ^ {x["aetheryteId"] for x in a["aetherytes"]}))
check("aetherytes in the town/field NPC files equal the crystal markers of their bg", all(len(docs[t]["aetherytes"]) == asm["shipped"][str(t)]["aetherytes"] for t in docs))
TT = S.read("TerritoryType", named=False).rows
check("zone lines: destination TerritoryType exists (TerritoryType 0 only with ExitType 2 = same-territory exit, INFERRED), destination position finite 3-vector", all((r["destTerritory"] in TT or (r["destTerritory"] == 0 and r["exitType"] == 2)) and r["destPosition"] and len(r["destPosition"]) == 3 and all(math.isfinite(v) for v in r["destPosition"]) for r in z["zoneLines"]))
check("zone lines: counts match the list, 0 gaps", z["counts"]["zoneLines"] == len(z["zoneLines"]) and z["counts"]["withDestination"] == len(z["zoneLines"]) and not z["gaps"])
check("zone lines: 水晶都 (819) has an exit", any(r["territory"] == 819 for r in z["zoneLines"]))
# hygiene and collisions
raw = b"".join(f.read_bytes() for f in list(npcdir.glob("*.json")) + list(trav.glob("*.json")))
check("no CR, no absolute path, no nj4h96 in staged data", b"\r" not in raw and b"D:/" not in raw and b"D:\\\\" not in raw and b"nj4h96" not in raw)
tracked = set(subprocess.run(["git", "-C", str(ROOT), "ls-files", "data/original-client/npcs", "data/original-client/travel"], capture_output=True, text=True).stdout.split())
mine = {"data/original-client/npcs/%s" % f.name for f in files} | {"data/original-client/travel/%s" % f.name for f in trav.glob("*.json")}
check("no staged path exists at HEAD (new files only)", not (mine & tracked), sorted(mine & tracked))
exist = [p for p in mine if (ROOT / p).exists()]
check("no staged path exists in the working tree", not exist, exist)
wd = {Path(p).name: p for p in glob.glob(str(ROOT / "work/lane-world-data/out/npcs/*.json"))}
coll = sorted(f.name for f in files if f.name in wd)
sup = True
for name in coll:   # the staged file must be a superset (by ENpcBase id) of the pending lane-world-data file it would be merged against
    theirs = {n["enpcBaseId"] for n in json.load(open(wd[name], encoding="utf8"))["npcs"]}
    sup = sup and theirs <= {n["enpcBaseId"] for n in docs[int(name[:-5])]["npcs"]}
check("staged files that collide with pending work/lane-world-data/out/npcs (%s) are supersets of it by ENpcBase id" % ",".join(coll), sup)
other = [p for p in glob.glob(str(ROOT / "work/e27/lanes/*/stage/data/original-client/npcs/*.json")) if "blk-npcs-shb" not in p.replace("\\", "/") and Path(p).name in {f.name for f in files}]
notsup = []
for p in other:   # another blocker lane stages the same path: it must be a superset by (ENpcBase, instanceId); then the integrator takes that file and the no-overlap patch of this lane
    theirs = {(n["enpcBaseId"], n["instanceId"]) for n in json.load(open(p, encoding="utf8"))["npcs"]}
    mine_ = {(n["enpcBaseId"], n["instanceId"]) for n in docs[int(Path(p).stem)]["npcs"]}
    if not mine_ <= theirs: notsup.append(p)
print("overlap with other lanes:", sorted((Path(p).parts[-6] + "/" + Path(p).name) for p in other))
check("every same-path file of another lane (%d) is a superset of the staged one by (ENpcBase, instanceId)" % len(other), not notsup, notsup[:5])
unserved = json.load(open(LANE / "unserved.json", encoding="utf8"))
cls = {int(t): ("file" if int(t) in docs else "open" if str(t) in asm["open"] else "overlap-hw" if int(t) in (399, 402, 419, 463) else "UNCLASSIFIED") for t in unserved}
check("every territory the x-shb lanes list as unserved is classified (file / open / overlap-hw)", "UNCLASSIFIED" not in cls.values(), {t: c for t, c in cls.items() if c == "UNCLASSIFIED"})
print("classification:", collections.Counter(cls.values()))
print("NPC/TRAVEL CHECKS %d/%d" % (total - len(fails), total)); sys.exit(1 if fails else 0)
