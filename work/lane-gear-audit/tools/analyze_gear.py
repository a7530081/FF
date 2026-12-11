"""Gear audit tables (read-only). Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/lane-gear-audit/tools/analyze_gear.py
Reads data/original-client/items/items.json (built from the TC Item sheet) and a few TC sheets through work/item-data/_lib.py
(read-only). Writes only under work/lane-gear-audit/data/.
"""
import sys, json, collections, csv
sys.path.insert(0, "D:/Download/remake/work/item-data")
from _lib import *
OUT = ROOT / "work/lane-gear-audit/data"
OUT.mkdir(parents=True, exist_ok=True)
W = lambda name, text: (OUT / name).write_text(text, encoding="utf-8", newline="\n")

items = json.loads((ROOT / "data/original-client/items/items.json").read_text("utf-8"))
rows = items["rows"]
byid = {r["id"]: r for r in rows}
eq = [r for r in rows if r.get("slots")]
SN = SLOT_INDEX_NAMES
log = []
P = lambda *a: log.append(" ".join(str(x) for x in a))

# ---------------------------------------------------------------- 1 EquipSlotCategory
esc, _ = by_src("EquipSlotCategory", schema=False)
cnt_by_cat = collections.Counter(r["slotCat"] for r in eq)
ex_by_cat = {}
for r in eq:
    ex_by_cat.setdefault(r["slotCat"], r["name"])
lines = ["row\toccupies(=1)\tblocks(=-1)\titems_in_sheet\texample"]
for rid in sorted(esc):
    v = esc[rid]
    occ = [SN[k] for k in range(14) if v[k] == 1]
    blk = [SN[k] for k in range(14) if v[k] == -1]
    lines.append(f"{rid}\t{'+'.join(occ)}\t{'+'.join(blk)}\t{cnt_by_cat.get(rid,0)}\t{ex_by_cat.get(rid,'')}")
W("equip_slot_category.tsv", "\n".join(lines) + "\n")

# ---------------------------------------------------------------- 2 equipment statistics
P("equipment rows", len(eq), "of", len(rows))
P("per first-slot:", {SN[k]: n for k, n in sorted(collections.Counter(r['slots'][0] for r in eq).items())})
P("rarity (equipment):", dict(sorted(collections.Counter(r.get("rarity", 0) for r in eq).items())))
P("canHq among equipment:", sum(1 for r in eq if r.get("canHq")), " with hq bonus list:", sum(1 for r in eq if r.get("hq")),
  " hq list but not canHq:", sum(1 for r in eq if r.get("hq") and not r.get("canHq")))
P("unique:", sum(1 for r in eq if r.get("unique")), "untradable:", sum(1 for r in eq if r.get("untradable")), "indisposable:", sum(1 for r in eq if r.get("indisposable")))
P("restrict (EquipRestriction) histogram:", dict(collections.Counter(r.get("restrict", 0) for r in eq)))
P("gc (GrandCompany) histogram:", dict(collections.Counter(r.get("gc", 0) for r in eq)))
P("pvp flag:", sum(1 for r in eq if r.get("pvp")), "pvpRank>0:", sum(1 for r in eq if r.get("pvpRank")))
P("glam flag (IsGlamorous):", sum(1 for r in eq if r.get("glam")), "of", len(eq))
P("materia slot count histogram:", dict(sorted(collections.Counter(r.get("materia", 0) for r in eq).items())), "advMeld:", sum(1 for r in eq if r.get("advMeld")))
P("set/special bonus rows:", sum(1 for r in eq if r.get("setBonus")), dict(collections.Counter(r["setBonus"][0] for r in eq if r.get("setBonus"))))
P("ARR(<=Lv50) set-bonus rows:", sum(1 for r in eq if r.get("setBonus") and r.get("lvEquip", 0) <= 50))
P("lvEquip>ilvl-sensible: ilvl histogram bands (lvEquip<=50):", dict(sorted(collections.Counter((r['ilvl'] // 10) * 10 for r in eq if r.get('lvEquip', 0) <= 50).items())))
pc = collections.Counter(p for r in eq for p, _ in r.get("params", []))
hqc = collections.Counter(p for r in eq for p, _ in r.get("hq", []))
bp, _ = by_src("BaseParam", schema=False)
P("BaseParam ids on equipment (NQ):", {f"{p}:{bp.get(p,{}).get(1,'?')}": n for p, n in sorted(pc.items())})
P("BaseParam ids on equipment (HQ bonus):", {f"{p}:{bp.get(p,{}).get(1,'?')}": n for p, n in sorted(hqc.items())})
PIPE = {1, 2, 3, 4, 5, 6, 19, 21, 22, 24, 27, 44, 45, 46, 12, 13}
P("ids present on equipment that PlayerStatPipeline ParamName ignores:", {p: bp.get(p, {}).get(1, "?") for p in pc if p not in PIPE})
# per-slot: how many items with any INT/MND/STR/DEX param
for k, nm in enumerate(SN):
    s = [r for r in eq if r["slots"][0] == k]
    P(f"slot {k} {nm}: items {len(s)}, with any BaseParam {sum(1 for r in s if r.get('params'))}, with defence {sum(1 for r in s if r.get('defPhys') or r.get('defMag'))}, lvEquip<=50 {sum(1 for r in s if r.get('lvEquip',0)<=50)}")

# ---------------------------------------------------------------- 3 stat caps (BaseParam percent x ItemLevel)
il, _ = by_src("ItemLevel", schema=False)
# BaseParam source columns: 4 OneHand,5 OffHand,6 Head,7 Chest,8 Hands,9 Waist,10 Legs,11 Feet,12 Ears,13 Neck,14 Wrists,15 Ring,16 TwoHand,
# then combined-slot columns whose values equal the sums of the single slots (18 = chest+head 220, 19 = chest+hands+legs+feet 440, 21 = legs+feet 220,
# 22 = head+chest+hands+legs+feet 525, 23 = chest+legs+hands 355, 24 = chest+legs+feet 355, 25 = chest+hands 220, 26 = chest+legs 270). INFERRED by sums.
PCT_COL = {"MainHand1H": 4, "OffHand": 5, "Head": 6, "Body": 7, "Hands": 8, "Waist": 9, "Legs": 10, "Feet": 11, "Ears": 12, "Neck": 13, "Wrists": 14,
           "Ring": 15, "TwoHand": 16}
SLOT_TO_COL = {0: 4, 1: 5, 2: 6, 3: 7, 4: 8, 5: 9, 6: 10, 7: 11, 8: 12, 9: 13, 10: 14, 11: 15, 12: 15}
CAT_TO_COL = {1: 4, 2: 5, 3: 6, 4: 7, 5: 8, 6: 9, 7: 10, 8: 11, 9: 12, 10: 13, 11: 14, 12: 15, 13: 16, 15: 18, 16: 19, 18: 21, 19: 22, 20: 23, 21: 24, 22: 25, 23: 26}
hdr = ["ilvl"] + [f"{bp[p][1]}({p})@{n}" for p in (1, 2, 3, 4, 5, 6) for n in ("Head", "Body", "Ears", "Ring", "1H", "2H")]
lines = ["\t".join(hdr)]
for lv in range(1, 131):
    row = [str(lv)]
    for p in (1, 2, 3, 4, 5, 6):
        base = il[lv][p - 1]
        for nm in ("Head", "Body", "Ears", "Ring", "1H", "2H"):
            col = {"Head": 6, "Body": 7, "Ears": 12, "Ring": 15, "1H": 4, "2H": 16}[nm]
            row.append(str(round(base * bp[p][col] / 1000)))
    lines.append("\t".join(row))
W("stat_cap_by_ilvl_1_130.tsv", "\n".join(lines) + "\n")
# secondary params (19 Tenacity, 22 DH, 27 Crit, 44 Det, 45 SkS, 46 SpS, 21 Def, 24 MagDef) per ilvl
lines = ["ilvl\tper-param ItemLevel-column value (col = BaseParam id - 1) for ids 19,21,22,24,27,44,45,46 and 12,13 (damage)"]
for lv in range(1, 131):
    lines.append(f"{lv}\t" + "\t".join(f"{p}={il[lv][p-1]}" for p in (19, 21, 22, 24, 27, 44, 45, 46, 12, 13)))
W("stat_cap_secondary_by_ilvl_1_130.tsv", "\n".join(lines) + "\n")
# percent table
lines = ["BaseParam id\tname\t" + "\t".join(f"col{c}" for c in range(4, 27))]
for p in sorted(bp):
    if p in (1, 2, 3, 4, 5, 6, 12, 13, 19, 21, 22, 24, 27, 44, 45, 46):
        lines.append(f"{p}\t{bp[p][1]}\t" + "\t".join(str(bp[p].get(c)) for c in range(4, 27)))
W("baseparam_slot_percent.tsv", "\n".join(lines) + "\n")

# fit test: observed NQ param value / predicted cap per slot category
over = collections.Counter(); tot = collections.Counter(); mx = {}
samples = []
for r in eq:
    col = CAT_TO_COL.get(r["slotCat"])
    if col is None or r["ilvl"] not in il:
        continue
    for p, v in r.get("params", []):
        if not (1 <= p <= 6 or p in (19, 22, 27, 44, 45, 46)):
            continue
        cap = round(il[r["ilvl"]][p - 1] * bp[p][col] / 1000)
        key = r["slotCat"]
        tot[key] += 1
        if v > cap:
            over[key] += 1
            if len(samples) < 12:
                samples.append((r["id"], r["name"], r["ilvl"], r["slotCat"], p, v, cap))
        mx[key] = max(mx.get(key, 0), v / cap if cap else 0)
P("stat-cap fit (NQ params vs ilvl x percent): slotCat -> (values over cap / total, max ratio)")
for k in sorted(tot):
    P(f"   cat {k} col {CAT_TO_COL[k]}: over {over[k]}/{tot[k]}  max ratio {mx[k]:.2f}")
P("over-cap samples:", samples)

# HQ: items with hq list; is NQ+HQ <= cap?
hqs = [r for r in eq if r.get("hq")]
hq_ok = hq_bad = 0
hq_samples = []
for r in hqs:
    col = CAT_TO_COL.get(r["slotCat"])
    if col is None or r["ilvl"] not in il:
        continue
    nq = dict(r.get("params", []))
    for p, v in r["hq"]:
        if 1 <= p <= 6 or p in (19, 22, 27, 44, 45, 46):
            cap = round(il[r["ilvl"]][p - 1] * bp[p][col] / 1000)
            if nq.get(p, 0) + v <= cap + 1:
                hq_ok += 1
            else:
                hq_bad += 1
for r in [x for x in hqs if x["lvEquip"] and x["lvEquip"] <= 50][:200:25]:
    hq_samples.append({"id": r["id"], "name": r["name"], "ilvl": r["ilvl"], "lv": r["lvEquip"], "nq": r.get("params"), "hq": r["hq"], "phys": r.get("phys"), "mag": r.get("mag"), "canHq": r.get("canHq")})
P("HQ bonus vs cap: ok", hq_ok, "over", hq_bad)
W("hq_sample_rows.json", json.dumps(hq_samples, ensure_ascii=False, indent=1))
# CanHq without bonus list (HQ = same stats) ; hq bonus relation types
P("canHq equipment with NO hq bonus list:", sum(1 for r in eq if r.get("canHq") and not r.get("hq")))
P("hq bonus on weapons includes damage ids 12/13:", sum(1 for r in eq if any(p in (12, 13) for p, _ in r.get("hq", []))))
P("Lv<=50 equipment: canHq", sum(1 for r in eq if r.get("lvEquip", 0) <= 50 and r.get("canHq")), "of", sum(1 for r in eq if r.get("lvEquip", 0) <= 50))
# accessories at Lv<=50: stats
for k in (8, 9, 10, 11):
    s = [r for r in eq if r["slots"][0] == k and r.get("lvEquip", 0) <= 50]
    P(f"accessory slot {SN[k]} Lv<=50: {len(s)} items, main stat (INT/MND/STR/DEX) >0: {sum(1 for r in s if any(p in (1,2,4,5) and v>0 for p,v in r.get('params',[])))}, "
      f"rarity hist {dict(collections.Counter(r.get('rarity',0) for r in s))}")

# ---------------------------------------------------------------- restrictions
erc, _ = by_src("EquipRaceCategory", schema=False)
lines = ["EquipRaceCategory row\tallowed races(col0..9 = Hyur Elezen Lalafell Miqote Roegadyn AuRa Hrothgar Viera? (order by Race sheet), gender cols 8=male 9=female per Lumina: Male,Female last two)"]
for rid in sorted(erc):
    lines.append(f"{rid}\t" + " ".join(f"{k}:{'Y' if erc[rid][k] else '-'}" for k in range(10)))
W("equip_race_category.tsv", "\n".join(lines) + "\n")
P("EquipRestriction values in use on equipment (row id = EquipRaceCategory):", dict(collections.Counter(r.get("restrict", 0) for r in eq)))
P("level range of THM-usable (cjc has THM) equipment lvEquip<=50:", sum(1 for r in eq if r.get("lvEquip", 0) <= 50 and r.get("cjc") and "THM" in items["classJobCategories"][str(r["cjc"])]["jobs"]))
# soul crystals
sc = [r for r in eq if r["slots"][0] == 13]
P("soul crystals:", len(sc), [(r["id"], r["name"], r.get("cjc"), r.get("lvEquip")) for r in sc[:30]])
# rarity -> typical flags
for rr in sorted({r.get("rarity", 0) for r in eq}):
    s = [r for r in eq if r.get("rarity", 0) == rr]
    P(f"rarity {rr}: n={len(s)} untradable {sum(1 for r in s if r.get('untradable'))} unique {sum(1 for r in s if r.get('unique'))} canHq {sum(1 for r in s if r.get('canHq'))} avg ilvl {sum(r['ilvl'] for r in s)/len(s):.0f}")

# Item sheet columns not in items.json
item, _ = by_src("Item")
dye = collections.Counter(item[r["id"]][28] for r in eq)
P("DyeCount (equipment):", dict(dye))
P("IsCrestWorthy equipment:", sum(1 for r in eq if item[r["id"]][29]), "IsCollectable:", sum(1 for r in eq if item[r["id"]][37]), "AetherialReduce>0:", sum(1 for r in eq if item[r["id"]][39]), "ItemGlamour>0:", sum(1 for r in eq if item[r["id"]][35]))
P("MaterializeType>0 equipment:", sum(1 for r in eq if item[r["id"]][85]), "SubStatCategory hist:", dict(collections.Counter(item[r["id"]][89] for r in eq)))
P("ItemSeries>0 equipment:", sum(1 for r in eq if r.get("series")))
# THM staples (ids from code)
for iid in (2055, 1995, 1749):
    r = byid.get(iid)
    P("row", iid, json.dumps(r, ensure_ascii=False)[:400], "DyeCount", item[iid][28], "canHq col27", item[iid][27])

# ---------------------------------------------------------------- materia / stain / mirage
mat, _ = by_src("Materia", schema=False)
mg, _ = by_src("MateriaGrade", schema=False)
P("Materia rows", len(mat), "sample", {k: [mat[k].get(i) for i in range(0, 12)] for k in (1, 2)})
P("MateriaGrade rows", len(mg), {k: [mg[k].get(i) for i in range(0, 6)] for k in list(mg)[:3]})
mj, _ = by_src("MateriaJoinRate", schema=False)
P("MateriaJoinRate rows", len(mj), {k: [mj[k].get(i) for i in range(0, 10)] for k in list(mj)[:2]})
st, _ = by_src("Stain", schema=False)
P("Stain rows", len(st), [(k, st[k].get(0), st[k].get(1), st[k].get(2), st[k].get(3)) for k in list(st)[:4]])
try:
    ms, _ = by_src("MirageStoreSetItem", schema=False)
    P("MirageStoreSetItem rows (glamour-dresser set rows)", len(ms), [ms[k] for k in list(ms)[:2]])
except Exception as e:
    P("MirageStoreSetItem read err", e)
try:
    ms, _ = by_src("MirageStoreSetItemLookup", schema=False)
    P("MirageStoreSetItemLookup rows", len(ms))
except Exception as e:
    P("MirageStoreSetItemLookup read err", e)
for sheet in ("Cabinet", "Glasses", "Ornament", "ItemSeries", "GrandCompany"):
    try:
        s, _ = by_src(sheet, schema=False)
        P(f"sheet {sheet}: rows {len(s)}")
    except Exception as e:
        P(f"sheet {sheet}: err {e}")
W("audit_numbers.txt", "\n".join(log) + "\n")
print("\n".join(log))
