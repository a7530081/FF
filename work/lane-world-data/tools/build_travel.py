"""lane-world-data: out/travel-routes.json. Projects data/territories/travel-index.json (warps with holder NPC, dest, gil, quests, logic)
and data/original-client/travel/warps.json (chocobo porters) and re-reads ChocoboTaxiStand/ChocoboTaxi (names, fares, minutes) from the TC sheets."""
import sys, collections
sys.path.insert(0, "D:/Download/remake/work/lane-world-data/tools")
from common import *
import sh
ti = jl(ROOT / "data/territories/travel-index.json")
wp = jl(ROOT / "data/original-client/travel/warps.json")
stand = sh.raw("ChocoboTaxiStand").rows
taxi = sh.raw("ChocoboTaxi").rows
tt = sh.read("TerritoryType").rows
pn = sh.read("PlaceName").rows
CITY = {128, 129, 130, 131, 132, 133}
CAMPS = {144, 148, 152, 155, 339, 340, 341, 419, 401, 418}
KIND = {"fare-transport": "fare", "ship": "ship", "warp": "warp", "enter-area": "area", "leave-area": "area", "level-row-holder": "holder", "sheet-only": "sheet", "quest-script-entry": "quest-entry", "lift-floor": "lift"}
def tname(t):
    r = tt.get(t)
    return pn.get(r["Column9"], {}).get("Name") if r else None
routes = []
AIRSHIP_T = {128, 130, 132, 144, 401, 419}
AIR_DEST = {128, 130, 132, 144, 419, 963}
SHIPWORDS = ("船夫", "船員", "船長")
holders = collections.defaultdict(list)
for w in ti["warps"]:
    holders[w["sourceId"]].append(w)
# an NPC with any airship fare (city<->city / ->419 / ->963 / ->144 from an airship-stop territory) is an airship NPC (all its rows)
airship_npcs = {i for i, ws in holders.items() if any(x["territoryId"] in AIRSHIP_T and x["destTerritoryId"] in AIR_DEST and x["destTerritoryId"] != x["territoryId"] for x in ws)}
def classify(w):
    t, d = w["territoryId"], w["destTerritoryId"]
    if w["logic"] == "WarpRentalChocobo": return "chocobo-rental"
    if w["subtype"] == "lift-floor": return "lift"
    if w["sourceId"] in airship_npcs: return "airship"
    if w["sourceName"] in ("離艇接待員", "登艇接待員") : return "airship"
    if any(k in (w["sourceName"] or "") for k in SHIPWORDS) or w["subtype"] == "ship": return "ferry"
    if w["sourceKind"] == "ENpc" and t in {129, 137, 138, 140, 135} and d in {129, 135, 137, 138} and w["subtype"] == "fare-transport": return "ferry"
    return "warp-npc" if w["sourceKind"] == "ENpc" else "warp-object"
for w in ti["warps"]:
    if w["subtype"] in ("inn-room-entry", "inn-room-exit"):
        continue
    t, d = w["territoryId"], w["destTerritoryId"]
    cat = classify(w)
    routes.append(dict(warpRow=w["warpRow"], category=cat, subtype=w["subtype"], holder=dict(kind=w["sourceKind"], id=w["sourceId"], name=w["sourceName"], territory=t, territoryName=tname(t), placements=w.get("placements"), festivalOnly=w.get("festivalOnly")),
                       dest=dict(territory=d, territoryName=tname(d), popRange=w["destPopRangeId"], position=w.get("destPosition"), yaw=w.get("destYaw"), positionSource=w.get("destPositionSource")),
                       gil=w["gil"], gilTag="sheet(WarpCondition gil) via travel-index", requiredQuests=w["requiredQuests"], completeParam=w.get("completeParam"), warpCondition=w["warpCondition"], warpLogic=w["logic"] or None,
                       question=w.get("question"), servedSource=w["sourceServed"], servedDest=w["destServed"], origin=w.get("source"),
                       categoryTag="inferred (logic WarpRentalChocobo; holder with an airship fare; holder name/territory pair for ferries)", tag="project of data/territories/travel-index.json (sheet Warp/WarpCondition/WarpLogic + Level + LGB)"))
# chocobo
stands = {}
for sid, r in stand.items():
    stands[sid] = dict(standRow=sid, name=r["Column0"])
por = collections.defaultdict(list)
for p in wp["chocoboPorters"]:
    por[p["stand"]].append(dict(territory=p["territory"], territoryName=tname(p["territory"]), bg=p["bg"], enpcBaseId=p["enpcBaseId"], name=p["name"], positions=p["positions"]))
cho = []
for sid, r in sorted(stand.items()):
    tg = []
    for i in range(1, 9):
        tr = r.get("Column%d" % i)
        if not tr: continue
        x = taxi.get(tr)
        if not x or not x["Column0"]: continue
        tg.append(dict(taxiRow=tr, destStand=x["Column0"], destName=(stand.get(x["Column0"]) or {}).get("Column0"), fare=x["Column1"], minutes=x["Column3"], tag="sheet(ChocoboTaxiStand Column1-8 -> ChocoboTaxi Column0 dest stand, Column1 fare, Column3 minutes; column roles read by position, inferred)"))
    cho.append(dict(standRow=sid, name=r["Column0"], porters=por.get(sid, []), targets=tg, territory=(por[sid][0]["territory"] if sid in por else None),
                    tag="sheet(ChocoboTaxiStand); territory only for the 9 stands with a placed porter NPC (data/original-client/travel/warps.json), others unresolved"))
cnt = collections.Counter(r["category"] for r in routes)
jd(dict(schema="original-client-travel-routes/1", status="engineering data; nothing run in a client",
        counts=dict(routes=len(routes), byCategory=dict(cnt), chocoboStands=len(cho), chocoboStandsWithTargets=sum(1 for c in cho if c["targets"]), chocoboStandsWithTerritory=sum(1 for c in cho if c["territory"]),
                    chocoboTargets=sum(len(c["targets"]) for c in cho), routesFromArrCities=sum(1 for r in routes if r["holder"]["territory"] in CITY), routesFromFieldCamps=sum(1 for r in routes if r["holder"]["territory"] in CAMPS),
                    byCategoryArrCities=dict(collections.Counter(r["category"] for r in routes if r["holder"]["territory"] in CITY and not r["holder"].get("festivalOnly") and r["holder"]["territory"] != 133)), byCategoryCamps=dict(collections.Counter(r["category"] for r in routes if r["holder"]["territory"] in CAMPS))),
        notes=["teleport fee is not a sheet column (travel-index note); chocobo fares = ChocoboTaxi column 1, minutes column 3 (inferred by position)",
               "completeParam 2 with several quests = any-of (inferred, travel-index note)",
               "stand->territory known only for the 9 porter stands; stand names (e.g. 格里達尼亞) are sheet strings"],
        routes=routes, chocobo=cho), OUT / "travel-routes.json")
print(dict(cnt), len(cho), sum(1 for c in cho if c["targets"]), sum(1 for c in cho if c["territory"]))
