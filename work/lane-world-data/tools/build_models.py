"""out/bnpc-models-additions.json: bnpc-models.json style entries (BNpcBase -> ModelChara/Scale/NpcEquip/BNpcCustomize, same derivation as
work/original-client-run/sheets/gen_bnpc_models.py) for the BNpcBase ids that out/quest-kills.json, out/spawns/*.json and the quest-battle files use and
data/original-client/bnpc-models.json lacks. Identity/appearance only; placement evidence stays in the spawn data."""
import sys, glob, os
sys.path.insert(0, "D:/Download/remake/work/lane-world-data/tools")
sys.path.insert(0, "D:/Download/remake/work/original-client-run/sheets")
from common import *
from _s import EXD as _E, rd as rd2
from local_excel import read_sheet
have = set(jl(ROOT / "data/original-client/bnpc-models.json")["bases"])
ids = set()
for k in jl(OUT / "quest-kills.json")["kills"]:
    ids.add(k["bnpcBaseId"])
for f in glob.glob(str(OUT / "spawns/*.json")):
    ids |= {r["bnpcBaseId"] for r in jl(f)["levelSheet"]}
for f in glob.glob(str(ROOT / "data/original-client/quest-battles/*.json")):
    d = jl(f)
    if "questBattleId" in d:
        for side in ("allies", "enemies"):
            ids |= {e["bnpcBaseId"] for e in d.get(side, {}).get("layout", []) if e.get("bnpcBaseId")}
need = {i for i in ids if str(i) not in have}
rd = lambda n, i: read_sheet(_E, n, Path("D:/Download/remake/state/test-work/story-schemas"), row_ids=i)
rows = rd("BNpcBase", need).rows
SLOTS = ("Head", "Body", "Hands", "Legs", "Feet", "Ears", "Neck", "Wrists", "RightRing", "LeftRing")
eq_ids = {rows[b]["NpcEquip"] for b in need if b in rows and rows[b]["NpcEquip"]}
eq = rd2("NpcEquip", eq_ids).rows if eq_ids else {}
mc = rd2("ModelChara", {rows[b]["ModelChara"] for b in need if b in rows}).rows if rows else {}
cz = rd("BNpcCustomize", {rows[b]["BNpcCustomize"] for b in need if b in rows and rows[b]["BNpcCustomize"]}).rows
out, missing = {}, []
for b in sorted(need):
    if b not in rows:
        missing.append(b)
        continue
    r = rows[b]; e = {"modelChara": r["ModelChara"], "scale": r["Scale"]}
    m = mc.get(r["ModelChara"])
    if m is not None:
        e["modelType"] = m["Type"]
    if r["NpcEquip"] and r["NpcEquip"] in eq:
        q = eq[r["NpcEquip"]]
        e["npcEquip"] = r["NpcEquip"]; e["main"] = q["ModelMainHand"] | (q["DyeMainHand"] << 48); e["off"] = q["ModelOffHand"] | (q["DyeOffHand"] << 48)
        e["gear"] = [(q["Model" + s] & 0xFFFFFF) | (q["Dye" + s] << 24) for s in SLOTS]
    if r["BNpcCustomize"]:
        e["bnpcCustomize"] = r["BNpcCustomize"]
        c = cz.get(r["BNpcCustomize"])
        if c is not None:
            e["customize26"] = [int(c["Column%d" % i]) for i in range(26)]
    out[str(b)] = e
jd(dict(tool="work/lane-world-data/tools/build_models.py", source="TC BNpcBase/ModelChara/NpcEquip/BNpcCustomize (named_tables/exd); same derivation as gen_bnpc_models.py",
        merge="add every key of bases into data/original-client/bnpc-models.json bases (none of them exists there)", checkedIds=len(ids), alreadyPresent=len(ids) - len(need), bases=out, baseRowMissing=missing), OUT / "bnpc-models-additions.json", 1)
print(len(ids), len(need), len(out), missing)
