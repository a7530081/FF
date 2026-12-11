"""NPCs required by the leve / job-quest data whose territory has no layout cache here (Ishgard, Idyllshire, later towns): placement = TC Level
sheet row only (type 8), name = ENpcResident. No appearance (missing). Writes out/npcs/<territory>.json (schema original-client-npcs/1, mode level-only)."""
import sys, collections
sys.path.insert(0, "D:/Download/remake/work/lane-world-data/tools")
from common import *
import needs, sh
need = needs.collect()
have = needs.have_index()
by = collections.defaultdict(list)
for (b, t), e in need.items():
    if b not in have[t]:
        by[t].append(e)
# territories that build_npcs_world covers itself
SKIP = {134, 180, 418, 419}
rows = level_rows()
for t, es in sorted(by.items()):
    if t in SKIP:
        continue
    ids = {e["enpcBaseId"] for e in es}
    res = sh.read("ENpcResident", ids).rows
    npcs, miss = [], []
    for e in es:
        b = e["enpcBaseId"]
        lr = [(k, r) for k, r in rows.items() if r["type"] == 8 and r["object"] == b and r["territory"] == t]
        nm = res.get(b, {}).get("Singular") or res.get(b, {}).get("Column0")
        if not lr:
            miss.append(dict(enpcBaseId=b, name=nm, reason="no Level type 8 row for this base in territory %d" % t))
            continue
        for k, r in lr:
            npcs.append(dict(enpcBaseId=b, name=nm, title=None, instanceId=k, levelRow=dict(row=k, territory=t, match="levelRowOnly", distance=0.0, yaw=r["yaw"], eventId=r["eventId"], radius=r["radius"]),
                             layer=None, layerClass="level-only", position=[r4(r["x"]), r4(r["y"]), r4(r["z"])], yaw=r["yaw"], scale=1.0,
                             spawn=dict(policy="standing", reason="levemete/job-quest NPC; placement from the TC Level sheet only (territory has no layout cache in this lane)", questIds=sorted(e["quests"])),
                             handlers=[], appearance=None,
                             evidence=dict(name="client-sheet", position="sheet(Level)", handlers="missing", appearance="missing", territory="sheet: Level row Territory=%d" % t),
                             neededBy=sorted(e["sources"])))
    jd(dict(schema="original-client-npcs/1", territory=t, bg=None, territoryTypes=[t], mode="level-only", status="engineering data; nothing spawned or seen in the client",
            note="No layout cache for this territory in the repository: only Level-sheet placements of the needed NPCs; handlers/appearance missing (read ENpcBase when this territory is built).",
            counts=dict(npcs=len(npcs), missing=len(miss)), npcs=npcs, aetherytes=[], eobjs=[], levelOnlyNpcs=[], levelOnlyEobjs=[], unattributed=[], missing=miss),
       OUT / "npcs" / ("%d.json" % t))
    print(t, len(npcs), miss)
