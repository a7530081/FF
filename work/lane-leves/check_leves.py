"""lane-leves checker.  Re-reads the installed TC sheets with DIFFERENT readers than the builder:
  - tools/job_audit/local_excel (physical column order, no schema) for Leve names / Level coordinates / ENpcResident names
  - tools/story/_msq_schema with schema=None (Column<physical>) for BNpcName, Item, EventItem
  - the independent pack CSV exports work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/raw/tw_support/{Leve,BattleLeve}.csv (read as data)
and verifies names verbatim, ids resolve, the 〔…〕 macro marker is absent, row accounting and the structural invariants.
Run: python -I -B check_leves.py   -> prints counts and failures; exit 1 when failures > 0.  Writes out/check-result.json only."""
import sys, json, csv, re, collections
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools/story")); sys.path.insert(0, str(ROOT / "tools/job_audit"))
sys.stdout.reconfigure(encoding="utf-8")
import _msq_schema as S   # noqa: E402
import local_excel as L   # noqa: E402

EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
CSVD = ROOT / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/raw/tw_support"
fails, counts = [], collections.Counter()


def fail(m):
    fails.append(m)


def load_csv(p):
    rows = list(csv.reader(open(p, encoding="utf-8-sig", newline="")))
    names = rows[1][1:]
    out = {}
    for r in rows[3:]:
        if r and r[0].lstrip("-").isdigit():
            out[int(r[0])] = dict(zip(names, r[1:]))
    return out


data = json.load(open(HERE / "leves.json", encoding="utf-8"))
leves = data["leves"]
excl = json.load(open(HERE / "out/excluded.json", encoding="utf-8"))["excluded"]

# ---- independent readers
LV_PHYS = L.read_sheet(EXD, "Leve", None).rows                           # physical Column naming, row -> dict
LV_CSV = load_csv(CSVD / "Leve.csv")
BL_CSV = load_csv(CSVD / "BattleLeve.csv")
BNPC = S.read(EXD, "BNpcName", None, want={"Column0"})
EITEM = S.read(EXD, "EventItem", None, want={"Column0"})
ENPC = L.read_sheet(EXD, "ENpcResident", None).rows
_ITEM_IDS = set()

for _l in leves:
    for _g in _l["rewards"]["groups"]:
        for _i in _g["items"]:
            _ITEM_IDS.add(_i["item"]["id"])
    if _l["type"] == "crafting" and _l["objective"]:
        for _i in _l["objective"]["items"]:
            _ITEM_IDS.add(_i["item"]["id"])
_ITEM_PHYS = L.read_sheet(EXD, "Item", None, row_ids=_ITEM_IDS).rows


class _ItemView(dict):
    def get(self, k, d=None):
        r = _ITEM_PHYS.get(k)
        return None if r is None else {"Column9": r["Column3"]}   # local_excel names by physical position (Item.Name is position 3, Singular position 0); S names by EXH index (Name = 9)


ITEM = _ItemView()
need_levels = set()
for l in leves:
    for r in (l["levemete"]["levelRow"], l["start"]["levelRow"]):
        if r:
            need_levels.add(r["levelRow"])
LEVEL_PHYS = L.read_sheet(EXD, "Level", None, row_ids=need_levels).rows

# ---- 1. row accounting
ids = [l["id"] for l in leves]
if len(ids) != len(set(ids)):
    fail("duplicate leve ids")
if len(leves) + len(excl) != len(LV_PHYS):
    fail("built %d + excluded %d != Leve rows %d" % (len(leves), len(excl), len(LV_PHYS)))
counts["leve-rows"] = len(LV_PHYS); counts["built"] = len(leves); counts["excluded"] = len(excl)
for e in excl:
    r = LV_CSV.get(e["id"])
    if r is None or r["Name"] != "":
        fail("excluded %s is not blank in the CSV" % e["id"])
for lid in LV_PHYS:
    if lid not in set(ids) and lid not in {e["id"] for e in excl}:
        fail("Leve row %d neither built nor excluded" % lid)

# ---- 2. per leve checks
CSVF = {"classJobLevel": "ClassJobLevel", "timeLimitMinutes": "TimeLimit", "allowanceCost": "AllowanceCost", "dataId": "DataId"}
for l in leves:
    lid = l["id"]; w = "leve %d" % lid
    cs = LV_CSV.get(lid)
    ph = LV_PHYS.get(lid)
    if cs is None:
        fail(w + ": not in pack CSV"); continue
    counts["name-checks:leve"] += 1
    if cs["Name"] != l["name"]:
        fail("%s: name %r != CSV %r" % (w, l["name"], cs["Name"]))
    if l["name"] not in [v for k, v in ph.items() if isinstance(v, str)]:
        fail(w + ": name not found among local_excel string columns")
    if "〔…〕" in l["name"] or "〔…〕" in l["description"]:
        fail(w + ": macro marker in name/description")
    for k, c in CSVF.items():
        if str(l[k]) != cs[c]:
            fail("%s: %s %s != CSV %s" % (w, k, l[k], cs[c]))
    if int(cs["ExpReward"]) != l["rewards"]["expReward"] or int(cs["GilReward"]) != l["rewards"]["gil"] or int(cs["LeveRewardItem"]) != l["rewards"]["rewardItemRow"]:
        fail(w + ": reward scalars differ from CSV")
    if abs(float(cs["ExpFactor"]) - l["rewards"]["expFactor"]) > 1e-3:
        fail("%s: ExpFactor %s != CSV %s" % (w, l["rewards"]["expFactor"], cs["ExpFactor"]))
    lm = l["levemete"]["levelRow"]
    if lm["levelRow"] != int(cs["Level{Levemete}"]):
        fail(w + ": LevelLevemete differs from CSV")
    if (l["start"]["levelRow"] or {}).get("levelRow", 0) != int(cs["Level{Start}"]):
        fail(w + ": LevelStart differs from CSV")
    # type band + payload row
    band = {"battle": (65536, 131072), "gathering": (131072, 196608), "grand-company": (196608, 262144), "crafting": (917504, 1000000)}[l["type"]]
    if not (band[0] <= l["dataId"] < band[1]):
        fail(w + ": DataId outside type band")
    if l["objective"] is None:
        fail(w + ": payload row missing")
    # Level coordinates verbatim (independent reader): every float of the Level row must be present
    for key in ("levemete", "start"):
        r = l["levemete"]["levelRow"] if key == "levemete" else l["start"]["levelRow"]
        if r:
            counts["level-row-checks"] += 1
            if not r.get("resolved"):
                fail("%s: %s Level row %s does not resolve" % (w, key, r["levelRow"])); continue
            pr = LEVEL_PHYS.get(r["levelRow"])
            if pr is None:
                fail("%s: %s Level row %s missing in local_excel" % (w, key, r["levelRow"])); continue
            vals = [v for v in pr.values() if isinstance(v, float)]
            for c in ("x", "y", "z"):
                if not any(abs(v - r[c]) < 2e-3 for v in vals):
                    fail("%s: %s Level %s %s=%s not in local_excel row" % (w, key, r["levelRow"], c, r[c]))
    npc = l["levemete"]["npc"]
    if not npc:
        fail(w + ": no levemete NPC")
    else:
        counts["name-checks:enpc"] += 1
        pr = ENPC.get(npc["id"])
        sv = [v for v in (pr or {}).values() if isinstance(v, str)]
        if npc["name"] not in sv or (npc["title"] and npc["title"] not in sv):
            fail("%s: ENpcResident %s name/title mismatch" % (w, npc["id"]))
        if "〔…〕" in (npc["name"] or ""):
            fail(w + ": macro marker in NPC name")
        if not npc["handlers"]:
            fail("%s: levemete NPC %s has no leve event handler in ENpcBase.ENpcData" % (w, npc["id"]))
    # rewards: items resolve
    for g in l["rewards"]["groups"]:
        for it in g["items"]:
            counts["name-checks:item"] += 1
            row = ITEM.get(it["item"]["id"])
            if row is None or row["Column9"] != it["item"]["name"]:
                fail("%s: reward item %s name mismatch %r" % (w, it["item"]["id"], it["item"]["name"]))
    o = l["objective"]
    if l["type"] in ("battle", "grand-company") and o:
        for s in o["slots"]:
            if s["bnpcName"]:
                counts["name-checks:bnpcname"] += 1
                row = BNPC.get(s["bnpcName"]["id"])
                if row is None or row["Column0"] != s["bnpcName"]["name"]:
                    fail("%s: BNpcName %s mismatch %r" % (w, s["bnpcName"]["id"], s["bnpcName"]["name"]))
                if not s["bnpcName"]["name"]:
                    fail("%s: BNpcName %s has an empty TC name" % (w, s["bnpcName"]["id"]))
                if "〔…〕" in (s["bnpcName"]["name"] or ""):
                    fail(w + ": macro marker in BNpcName")
            if s["itemInvolved"]:
                counts["name-checks:eventitem"] += 1
                row = EITEM.get(s["itemInvolved"]["id"])
                if row is None or row["Column0"] != s["itemInvolved"]["name"]:
                    fail("%s: EventItem %s mismatch" % (w, s["itemInvolved"]["id"]))
    if l["type"] == "battle" and o:
        bc = BL_CSV.get(o["battleLeveRow"])
        if bc is None:
            fail(w + ": BattleLeve row not in pack CSV")
        else:
            counts["battle-slot-vs-csv"] += len(o["slots"])
            for s in o["slots"]:
                k = s["slot"]
                if int(bc["BaseID[%d]" % k]) != s["baseId"] or int(bc["EnemyLevel[%d]" % k]) != s["enemyLevel"] or int(bc["BNpcName[%d]" % k]) != (s["bnpcName"]["id"] if s["bnpcName"] else 0):
                    fail("%s: BattleLeve slot %d differs from pack CSV" % (w, k))
                counts["battle-appearance-vs-csv"] += 8
                if [int(bc["NumOfAppearance[%d][%d]" % (k, j)]) for j in range(8)] != s["numOfAppearance"]:
                    fail("%s: NumOfAppearance slot %d differs from pack CSV" % (w, k))
                if [int(bc["ToDoParam[%d][%d]" % (k, j)]) for j in range(5)] != s["toDoParam"]:
                    fail("%s: ToDoParam slot %d differs from pack CSV" % (w, k))
                if int(bc["ToDoNumberInvolved[%d]" % k]) != s["toDoNumberInvolved"]:
                    fail("%s: ToDoNumberInvolved slot %d differs from pack CSV" % (w, k))
    if l["type"] == "crafting" and o and o["leveBackRef"] != lid:
        fail("%s: CraftLeve %s back-reference %s != leve id" % (w, o["craftLeveRow"], o["leveBackRef"]))
    if l["type"] == "crafting" and o:
        for it in o["items"]:
            counts["name-checks:craftitem"] += 1
            row = ITEM.get(it["item"]["id"])
            if row is None or row["Column9"] != it["item"]["name"]:
                fail("%s: craft item %s mismatch" % (w, it["item"]["id"]))
    if l["type"] == "gathering" and o:
        for it in o["requiredItems"]:
            counts["name-checks:eventitem"] += 1
            row = EITEM.get(it["item"]["id"])
            if row is None or row["Column0"] != it["item"]["name"]:
                fail("%s: gathering EventItem %s mismatch" % (w, it["item"]["id"]))

# gate field: every non-craft leve must carry a sheet gate with named quests
for l in leves:
    g = l["levemete"]["gate"]
    if l["type"] != "crafting" and g["status"] != "sheet":
        fail("leve %d: no unlock gate" % l["id"])
    counts["gate-per-leve"] += 1

# ---- 3. levemete handlers resolve to GuildleveAssignment rows
GA = L.read_sheet(EXD, "GuildleveAssignment", None).rows
lm = json.load(open(HERE / "out/levemetes.json", encoding="utf-8"))
for e in lm["levemetesReferencedByLeves"]:
    for h in e["handlers"]:
        counts["handler-checks"] += 1
        if h["kind"] == "GuildLeveAssignment" and h["handlerId"] not in GA:
            fail("levemete %s handler %s not in GuildleveAssignment" % (e["enpcBaseId"], h["handlerId"]))
gates = json.load(open(HERE / "out/unlock-gates.json", encoding="utf-8"))
for g in gates["gates"]:
    for q in g["quests"]:
        if q["id"] and q["id"] != 65536 and not q["name"]:
            fail("gate %s quest %s has no name" % (g["handlerId"], q["id"]))
    counts["gate-checks"] += 1

res = {"counts": dict(counts), "failures": len(fails), "failureList": fails[:200]}
json.dump(res, open(HERE / "out/check-result.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(res["counts"], ensure_ascii=False))
print("FAILURES:", len(fails))
for f in fails[:40]:
    print(" -", f)
sys.exit(1 if fails else 0)
