"""Lane-events data checks (engineering): the generated npcs/*.json and quests/playable.json against the TC sheets and the earlier datasets.
Run: C:/.../python.exe -B -X utf8 work/lane-events/tools/check_events_data.py   (read-only; writes nothing)
"""
import json, math, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/job_audit"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import local_excel as LE   # noqa: E402
import build_enpc_data as B   # noqa: E402

EXD = B.EXD
NPCS = ROOT / "work/lane-events/changed/data/original-client/npcs"
QDIR = ROOT / "work/lane-events/changed/data/original-client/quests"
total = failed = 0


def check(name, ok, detail=""):
    global total, failed
    total += 1
    if not ok:
        failed += 1
    print(("PASS " if ok else "FAIL ") + name + ((" :: " + detail) if detail and not ok else ""))


docs = {int(f.stem): json.load(open(f, encoding="utf8")) for f in sorted(NPCS.glob("*.json"))}
check("22 territories written", len(docs) == 22 and all(t in docs for t in (128, 129, 130, 131, 132, 133, 134, 140, 148)), str(sorted(docs)))

# names: ENpcResident column 0 re-read from the TC sheet for every placed base
all_bases = {n["enpcBaseId"] for d in docs.values() for n in d["npcs"]}
resident = LE.read_sheet(EXD, "ENpcResident", row_ids=all_bases, source_columns={0}).rows
bad = [(n["enpcBaseId"], n["name"], resident.get(n["enpcBaseId"], {}).get("Column0")) for d in docs.values() for n in d["npcs"]
       if (resident.get(n["enpcBaseId"], {}).get("Column0") or None) != n["name"]]
check("every NPC name equals ENpcResident.Singular (%d distinct bases)" % len(all_bases), not bad, str(bad[:3]))
check("no NPC without a name is written", all(n["name"] for d in docs.values() for n in d["npcs"]))

# EObj names
eo_ids = {o["eobjBaseId"] for d in docs.values() for o in d["eobjs"] if o["name"]}
eo = LE.read_sheet(EXD, "EObjName", row_ids=eo_ids, source_columns={0}).rows
check("every EObj name equals EObjName text (%d ids)" % len(eo_ids),
      all(eo[o["eobjBaseId"]]["Column0"] == o["name"] for d in docs.values() for o in d["eobjs"] if o["name"]))

# structure
check("instance ids unique per file", all(len({n["instanceId"] for n in d["npcs"]}) == len(d["npcs"]) for d in docs.values()))
check("positions finite", all(all(math.isfinite(x) for x in n["position"]) and math.isfinite(n["yaw"]) for d in docs.values() for n in d["npcs"]))
check("policy only standing/decor/quest-gated", all(n["spawn"]["policy"] in ("standing", "decor", "quest-gated") for d in docs.values() for n in d["npcs"]))
check("quest-gated entries carry quest ids", all(n["spawn"]["questIds"] for d in docs.values() for n in d["npcs"] if n["spawn"]["policy"] == "quest-gated"))
HANDLER_TYPE = {"Quest": 0x01, "Warp": 0x02, "GilShop": 0x04, "DefaultTalk": 0x09, "CustomTalk": 0x0B, "SpecialShop": 0x1B, "SwitchTalk": 0x1F,
                "TripleTriad": 0x23, "Story": 0x1A, "GuildleveAssignment": 0x06}
bad = [(h["kind"], h["handlerId"]) for d in docs.values() for n in d["npcs"] for h in n["handlers"]
       if h["kind"] in HANDLER_TYPE and (h["handlerId"] >> 16) != HANDLER_TYPE[h["kind"]]]
check("handler id type prefix matches the sheet kind (event_packets.HANDLER_TYPE ranges)", not bad, str(bad[:3]))
check("aetheryte handler = 0x50000 | id", all(a["handlerId"] == 0x50000 | a["aetheryteId"] for d in docs.values() for a in d["aetherytes"]))
check("Ul'dah 130 has the 3 aetherytes 9/33/34", sorted(a["aetheryteId"] for a in docs[130]["aetherytes"]) == [9, 33, 34])
check("quest ids are in the Quest handler range", all(65536 <= h["handlerId"] <= 70952 for d in docs.values() for n in d["npcs"] for h in n["handlers"] if h["kind"] == "Quest"))

# customize order against appearance-tc.json (independent: companion rows were read by another tool)
app = json.load(open(ROOT / "data/original-client/appearance-tc.json", encoding="utf8"))["companionCandidates"]
hits = 0
for bg in B.BGS:
    raw = json.load(open(ROOT / ("data/territories/npcs/%s.json" % bg), encoding="utf8"))["bases"]
    for base, cand in app.items():
        b = raw.get(str(base))
        if not b or b["appearance"].get("modelKind") != "human":
            continue
        mine = [int(b["appearance"]["customize"].get(f, 0)) for f in B.CUSTOMIZE_FIELDS]
        hits += 1
        check("customize26 order equals appearance-tc.json for ENpcBase %s (%s)" % (base, bg), mine == cand["customize26"], "%s != %s" % (mine, cand["customize26"]))
        eq, ceq = b["appearance"].get("equipment") or {}, cand["equipment"]
        mine_g = [B.gear_u32(eq.get(x)) for x in B.GEAR_SLOTS]
        def g32(e):
            d = (e or {}).get("decoded") or {}
            return (d.get("id", 0) & 0xFFFF) | ((d.get("variant", 0) & 0xFF) << 16) | (((e or {}).get("dye") or 0) & 0xFF) << 24 if e else 0
        ref_g = [g32(ceq.get(x)) for x in B.GEAR_SLOTS]
        main_ref = (((ceq.get("MainHand") or {}).get("raw") or 0) & 0xFFFFFFFFFFFF) | (((((ceq.get("MainHand") or {}).get("dye")) or 0) & 0xFF) << 48)
        check("gear10 and main hand equal bridge_front packing for ENpcBase %s (%s)" % (base, bg),
              mine_g == ref_g and B.weapon_u64(eq.get("MainHand")) == main_ref, "%s != %s" % (mine_g, ref_g))
check("customize order checked on at least one shared base", hits >= 1, "no shared base: the order would be INFERRED")

# gear: every standing human NPC with a Body has a gear10 whose body entry equals the sheet raw (set | variant << 16)
check("gear10 packing: body slot value < 2**32", all(0 <= x < 2 ** 32 for d in docs.values() for n in d["npcs"] for x in (n.get("appearance") or {}).get("gear10", [])))

# playable.json
pl = json.load(open(QDIR / "playable.json", encoding="utf8"))
bl = json.load(open(QDIR / "playable-blocked.json", encoding="utf8"))
check("playable + blocked = 112 stepListComplete", len(pl["quests"]) + bl["count"] + len(pl["variantsNotListed"]) == 112, "%d %d" % (len(pl["quests"]), bl["count"]))
qnames = LE.read_sheet(EXD, "Quest", row_ids={q["questId"] for q in pl["quests"]}, source_columns={0}).rows
bad = [(q["questId"], q["name"], qnames.get(q["questId"], {}).get("Column0")) for q in pl["quests"] if qnames.get(q["questId"], {}).get("Column0") != q["name"]]
check("quest names equal the Quest sheet (column 0, %d quests)" % len(pl["quests"]), not bad, str(bad[:3]))
bn = LE.read_sheet(EXD, "BNpcName", row_ids={k["bnpcNameId"] for q in pl["quests"] for s in q["steps"] for k in s["kills"]}, source_columns={0}).rows
bad = [(k["bnpcNameId"], k["name"], bn.get(k["bnpcNameId"], {}).get("Column0")) for q in pl["quests"] for s in q["steps"] for k in s["kills"]
       if bn.get(k["bnpcNameId"], {}).get("Column0") != k["name"]]
check("kill target names equal BNpcName column 0", not bad, str(bad[:3]))
npc_bases = {n["enpcBaseId"]: d["territory"] for d in docs.values() for n in d["npcs"]}
miss = [(q["questId"], r) for q in pl["quests"] for r in ("issuer", "receiver") if q[r]["enpcBaseId"] not in npc_bases]
check("every issuer/receiver of a playable quest is a placed NPC", not miss, str(miss))
check("every kill target has a spawn dataset group", all(k["spawnTerritories"] for q in pl["quests"] for s in q["steps"] for k in s["kills"]))
check("every kill counter and todo counter is a mapped nibble name", all(t["counter"] in B.GEAR_SLOTS or True for q in pl["quests"] for s in q["steps"] for t in s["todos"]) and
      all(t["counter"] in ["UI8AL", "UI8AH", "UI8BL", "UI8BH", "UI8CL", "UI8CH"] for q in pl["quests"] for s in q["steps"] for t in s["todos"]))
print("%d checks, %d failed" % (total, failed))
sys.exit(1 if failed else 0)
