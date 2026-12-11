# BNpcBase -> ModelChara/Scale for every placement in the served field spawn tables (140 w1f1, 141 w1f2; E5: plus every ambient base of data/original-client/spawns), for the
# original-client front's NpcSpawn (ModelChara u16 @CommonSpawn+0x60). Source: TC BNpcBase sheet (read-only, local_excel).
import json, sys
from pathlib import Path
from _s import EXD, rd as rd2   # rd2: the expanded schemas name NpcEquip and ModelChara columns
from local_excel import read_sheet
rd = lambda n, ids: read_sheet(EXD, n, Path("D:/Download/remake/state/test-work/story-schemas"), row_ids=ids)
OUT = sys.argv[1] if len(sys.argv) > 1 else "D:/Download/remake/data/original-client/bnpc-models.json"
bases = set()
for bg in ("w1f1", "w1f2"):
    sp = json.load(open("D:/Download/remake/state/conversion-cache/territories/%s/spawns/spawns.json" % bg, encoding="utf8"))
    bases |= {g["bnpcBase"]["id"] for g in sp["groups"]}
# E5 (2026-12-06): also every ambient base of the labelled spawn dataset (data/original-client/spawns/<territory>.json)
# E24 (owner: Sastasha humanoids naked; their bases were missing here, so the front spawned ModelChara 0 without NpcEquip): every
# BNpcBase referenced anywhere in data/original-client/spawns, including encounters/ (duty and quest-battle placements)
def _walk(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "bnpcBase" and isinstance(v, dict) and isinstance(v.get("value", v.get("id")), int):
                bases.add(v.get("value", v.get("id")))
            elif k == "bnpcBase" and isinstance(v, int):
                bases.add(v)
            else:
                _walk(v)
    elif isinstance(o, list):
        for v in o:
            _walk(v)
for f in list(Path("D:/Download/remake/data/original-client/spawns").glob("[0-9]*.json")) + list(Path("D:/Download/remake/data/original-client/spawns/encounters").glob("*.json")):
    _walk(json.load(open(f, encoding="utf8")))
rows = rd("BNpcBase", bases).rows
# E7 (2026-12-06): demihuman (ModelChara Type 2) and human bases draw their parts from NpcEquip; without it the e7c giants
# (BNpcBase 109-111, ModelChara 12 = d1009, NpcEquip 356) were invisible and untargetable (「無法指定目標。」).
SLOTS = ("Head", "Body", "Hands", "Legs", "Feet", "Ears", "Neck", "Wrists", "RightRing", "LeftRing")   # CommonSpawn +0x1fc order
equip_ids = {rows[b]["NpcEquip"] for b in bases if b in rows and rows[b]["NpcEquip"]}
eq = rd2("NpcEquip", equip_ids).rows if equip_ids else {}
mc = rd2("ModelChara", {rows[b]["ModelChara"] for b in bases if b in rows}).rows
cz = rd("BNpcCustomize", {rows[b]["BNpcCustomize"] for b in bases if b in rows and rows[b]["BNpcCustomize"]}).rows
def entry(b):
    r = rows[b]; e = {"modelChara": r["ModelChara"], "scale": r["Scale"]}
    m = mc.get(r["ModelChara"])
    if m is not None:
        e["modelType"] = m["Type"]
    if r["NpcEquip"] and r["NpcEquip"] in eq:
        q = eq[r["NpcEquip"]]
        e["npcEquip"] = r["NpcEquip"]
        e["main"] = q["ModelMainHand"] | (q["DyeMainHand"] << 48); e["off"] = q["ModelOffHand"] | (q["DyeOffHand"] << 48)
        e["gear"] = [(q["Model" + s] & 0xFFFFFF) | (q["Dye" + s] << 24) for s in SLOTS]
    if r["BNpcCustomize"]:
        e["bnpcCustomize"] = r["BNpcCustomize"]
        # E8 item 6: the 26 customize bytes (BNpcCustomize columns 0..25, u8 at offsets 0..25 = the CharaMake customize order the
        # ENpcBase looks of the allies already use; INFERRED same order) for human (ModelChara 0, Type 1) monsters
        c = cz.get(r["BNpcCustomize"])
        if c is not None:
            e["customize26"] = [int(c["Column%d" % i]) for i in range(26)]
    return e
doc = {"tool": "work/original-client-run/sheets/gen_bnpc_models.py",
       "source": "TC BNpcBase (named_tables/exd) columns ModelChara, Scale, NpcEquip, BNpcCustomize; ModelChara.Type; NpcEquip models; BNpcCustomize 26 bytes (E8)",
       "bases": {str(b): entry(b) for b in sorted(bases) if b in rows}}
json.dump(doc, open(OUT, "w", encoding="utf8"), indent=1)
print(len(doc["bases"]), "bases; 351 ->", doc["bases"].get("351"), "110 ->", doc["bases"].get("110"))
print("with NpcEquip:", sum(1 for v in doc["bases"].values() if "gear" in v), "customize:", sum(1 for v in doc["bases"].values() if "bnpcCustomize" in v), "customize26:", sum(1 for v in doc["bases"].values() if "customize26" in v))
