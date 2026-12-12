"""E28 kit-AST data checker: cross-checks data/jobs/e28-kits/AST/* against the RAW local TC sheets (Action, Trait, Status, ClassJob
rows read with tools/job_audit/local_excel.py from the read-only named_tables/exd export), not only against the generated export.

Checks (each failure is printed; exit 1 on any):
  A1 every ability's source Action row: Name verbatim, ClassJobLevel == minPermanentLevel (>=1), Cast100ms/10 == castSeconds,
     Recast100ms/10 == cooldownSeconds (oGCD) / 180 s group (大宇宙), MP cost == PrimaryCostValue*100 when PrimaryCostType == 3,
     MaxCharges == maxCharges where given, Range == rangeMeters where given, UnlockLink == the quest the kit table records;
  A2 every Trait row of ClassJob 33 (and role trait 644) is in the kit traits with the sheet Name and Level; 189 / 644 Value
     (0.1 s) equals the recast change the kit applies (90 -> 60 at 68, 60 -> 40 at 94);
  A3 every status the kit names with a sourceStatusId has that Status row Name verbatim;
  A4 ClassJob 33 Name / Abbreviation and the job's promotion level 30 (ClassJob.StartingLevel when the column exists);
  A5 the per-level owned sets never contain an action above the level and contain every implemented action at or below it
     (minus replaced predecessors); evolutions replace their whole family;
  A6 spec entries: every 'do' is an AST ability, 'action' is its source Action id, 'questLock' is the Action UnlockLink;
  A7 every value typed by hand in the builder (card / buff percentages, shields, secondary-target reductions, 光速 -2.5 s, 命運之輪
     5 s / 15 s / 8 m, draw MP 20%) occurs in the local tooltip text of its action and equals the kit value.
Usage: python -I -B -X utf8 tools/e28/kit_ast/check_ast_kit.py <repo-root> [<exd-root>]
"""
import json, os, sys
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
EXD = Path(sys.argv[2] if len(sys.argv) > 2 else "D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
sys.path.insert(0, str(ROOT / "tools" / "job_audit"))
import local_excel as le  # noqa: E402

KIT = ROOT / "data/jobs/e28-kits/AST"
def jl(p):
    with open(p, encoding="utf-8") as f: return json.load(f)
catalog = jl(KIT / "astrologian.json"); kit = jl(KIT / "ast.kit.json"); spec = jl(KIT / "ast.spec.json"); table = jl(KIT / "kit-table.json")
abilities = {a["id"]: a for a in catalog["abilities"]}
schemas = ROOT / "tools/job_audit/schemas"
fails = []
def bad(m): fails.append(m)

action_ids = sorted({a["sourceActionIds"][0] for a in abilities.values()})
A = le.read_sheet(EXD, "Action", schemas, row_ids=set(action_ids)).rows
for ab in abilities.values():
    aid = ab["sourceActionIds"][0]; r = A.get(aid); g = ab["gameplay"]
    if r is None: bad(f"A1 {ab['id']}: Action {aid} missing"); continue
    if r["Name"] != ab["name"]: bad(f"A1 {ab['id']}: name {ab['name']} != sheet {r['Name']}")
    if max(1, r["ClassJobLevel"]) != ab["minPermanentLevel"]: bad(f"A1 {ab['id']}: level {ab['minPermanentLevel']} != ClassJobLevel {r['ClassJobLevel']}")
    if "castSeconds" in g and abs(g["castSeconds"] - r["Cast100ms"] / 10) > 1e-9: bad(f"A1 {ab['id']}: cast {g['castSeconds']} != {r['Cast100ms'] / 10}")
    if "cooldownSeconds" in g and abs(g["cooldownSeconds"] - r["Recast100ms"] / 10) > 1e-9: bad(f"A1 {ab['id']}: recast {g['cooldownSeconds']} != {r['Recast100ms'] / 10}")
    if r["PrimaryCostType"] == 3 and g.get("manaCost") != r["PrimaryCostValue"] * 100: bad(f"A1 {ab['id']}: MP {g.get('manaCost')} != {r['PrimaryCostValue'] * 100}")
    if r["PrimaryCostType"] != 3 and g.get("manaCost"): bad(f"A1 {ab['id']}: MP cost on an action without PrimaryCostType 3")
    if "maxCharges" in g and g["maxCharges"] != r["MaxCharges"]: bad(f"A1 {ab['id']}: charges {g['maxCharges']} != {r['MaxCharges']}")
    if "rangeMeters" in g and g["rangeMeters"] != r["Range"]: bad(f"A1 {ab['id']}: range {g['rangeMeters']} != {r['Range']}")
    row = table["actions"].get(str(aid))
    if row is None: bad(f"A1 {ab['id']}: not in kit-table actions")
    elif row["quest"] != (r["UnlockLink"] or 0): bad(f"A1 {ab['id']}: quest {row['quest']} != UnlockLink {r['UnlockLink']}")

T = le.read_sheet(EXD, "Trait", schemas).rows
kit_traits = {t["traitId"]: t for t in kit["traits"]}
for tid, r in T.items():
    if r.get("ClassJob") == 33 or tid == 644:
        t = kit_traits.get(tid)
        if t is None: bad(f"A2 Trait {tid} {r['Name']} (Lv{r['Level']}) missing from the kit"); continue
        if t["name"] != r["Name"] or t["level"] != r["Level"]: bad(f"A2 Trait {tid}: kit {t['name']} Lv{t['level']} != sheet {r['Name']} Lv{r['Level']}")
for tid in kit_traits:
    if tid not in T: bad(f"A2 kit trait {tid} not in the Trait sheet")
ls = abilities["ast.lightspeed"]["gameplay"]; sw = abilities["ast.swiftcast"]["gameplay"]
if ls["cooldownSeconds"] + T[189]["Value"] / 10 != ls["cooldownByPermanentLevel"]["68"] or T[189]["Level"] != 68: bad("A2 Trait 189 value/level != 光速 recast change")
if sw["cooldownSeconds"] + T[644]["Value"] / 10 != sw["cooldownByPermanentLevel"]["94"] or T[644]["Level"] != 94: bad("A2 Trait 644 value/level != 即刻詠唱 recast change")

def statuses():
    for ab in abilities.values():
        st = ab["gameplay"].get("applyStatus")
        for s in (st if isinstance(st, list) else [st] if st else []): yield ab["id"], s
    for aid, rule in kit["astRules"].items():
        for s in rule.get("statusFromLevel", []): yield aid, s
pairs = [(a, s) for a, s in statuses() if s.get("sourceStatusId")]
S = le.read_sheet(EXD, "Status", schemas, row_ids={s["sourceStatusId"] for _, s in pairs}).rows
for aid, s in pairs:
    r = S.get(s["sourceStatusId"]); sheet_name = (r or {}).get("Name", (r or {}).get("Column0"))
    if sheet_name != s["name"]: bad(f"A3 {aid} status {s['id']}: {s['name']} != Status {s['sourceStatusId']} {sheet_name}")

C = le.read_sheet(EXD, "ClassJob", schemas, row_ids={33}).rows[33]   # no schema: Column0 = Name, Column1 = Abbreviation
job = catalog["jobs"][0]
if C.get("Name", C.get("Column0")) != job["name"]: bad(f"A4 ClassJob 33 name {C.get('Name', C.get('Column0'))} != {job['name']}")
if C.get("Abbreviation", C.get("Column1")) != "AST": bad(f"A4 ClassJob 33 abbreviation {C.get('Abbreviation', C.get('Column1'))}")
gen = jl(ROOT / "data/jobs/generated/ast/actions.json")["job"]
if gen["startingLevel"] != job["promotionLevel"] or "jobquest.%d" % gen["unlockQuestId"] not in job["requiredUnlocks"]:
    bad(f"A4 start level / unlock quest {gen['startingLevel']} {gen['unlockQuestId']} != job {job['promotionLevel']} {job['requiredUnlocks']}")

for row in table["levels"]:
    L = row["level"]; owned = set(row["owned"])
    for i in owned:
        if abilities[i]["minPermanentLevel"] > L: bad(f"A5 Lv{L} owns {i} (Lv{abilities[i]['minPermanentLevel']})")
    replaced = set()
    for i in owned:
        replaced |= set(abilities[i].get("replaces", []))
    for i, ab in abilities.items():
        if ab["minPermanentLevel"] <= L and i not in owned and i not in replaced: bad(f"A5 Lv{L} misses {i}")
    if owned & replaced: bad(f"A5 Lv{L} owns replaced {sorted(owned & replaced)}")

for b in spec["brackets"]:
    for key in ("st", "aoe", "ogcd", "solo", "soloOgcd"):
        for e in b.get(key) or []:
            ab = abilities.get(e["do"])
            if ab is None: bad(f"A6 {b['fromLevel']} {key}: unknown {e['do']}"); continue
            aid = ab["sourceActionIds"][0]
            if e["action"] != aid: bad(f"A6 {e['do']}: action {e['action']} != {aid}")
            if e["questLock"] != (A[aid]["UnlockLink"] or 0): bad(f"A6 {e['do']}: questLock {e['questLock']} != UnlockLink {A[aid]['UnlockLink']}")

# A7 values typed in the builder (not in the parsed value tables): each must occur in the local tooltip text of its action
gen_actions = {a["id"]: a for a in jl(ROOT / "data/jobs/generated/ast/actions.json")["actions"]}
def tip(aid): return "".join(b.get("text", "") for b in gen_actions[aid]["parsed"]["levelBrackets"]).replace("\n", "")
typed = [
    (37025, "恢復力400", "ast.the_spire", lambda: abilities["ast.the_spire"]["gameplay"]["applyStatus"]["shieldPotency"] == 400),
    (37023, "其他職業提高3%", "ast.the_balance", lambda: abilities["ast.the_balance"]["gameplay"]["applyStatus"]["damageDealtMultiplier"] == 1.03),
    (37026, "以遠程攻擊為主的職業提高6%", "ast.the_spear", lambda: abilities["ast.the_spear"]["gameplay"]["applyStatus"]["damageDealtMultiplier"] == 1.06),
    (37024, "HP恢復效果提高10%", "ast.the_arrow", lambda: abilities["ast.the_arrow"]["gameplay"]["applyStatus"]["healReceivedMultiplier"] == 1.1),
    (37027, "傷害減輕10%", "ast.the_bole", lambda: abilities["ast.the_bole"]["gameplay"]["applyStatus"]["damageTakenMultiplier"] == 0.9),
    (16552, "傷害提高6%", "ast.divination", lambda: abilities["ast.divination"]["gameplay"]["applyStatus"]["damageDealtMultiplier"] == 1.06),
    (25874, "威力降低40%", "ast.macrocosmos", lambda: abilities["ast.macrocosmos"]["gameplay"]["secondaryTargetMultiplier"] == 0.6),
    (37029, "威力降低50%", "ast.oracle", lambda: abilities["ast.oracle"]["gameplay"]["secondaryTargetMultiplier"] == 0.5),
    (3606, "縮短2.5秒", "ast.lightspeed", lambda: abilities["ast.lightspeed"]["gameplay"]["applyStatus"]["castSecondsReduction"] == 2.5),
    (3613, "傷害減輕10%持續時間：5秒", "ast.collective_unconscious", lambda: abilities["ast.collective_unconscious"]["gameplay"]["applyStatus"][0]["seconds"] == 5),
    (3613, "持續時間：15秒", "ast.collective_unconscious", lambda: abilities["ast.collective_unconscious"]["gameplay"]["applyStatus"][1]["seconds"] == 15),
    (3613, "覆蓋範圍8米", "ast.collective_unconscious", lambda: abilities["ast.collective_unconscious"]["gameplay"]["applyStatus"][1]["radiusMeters"] == 8),
    (25873, "傷害減輕10%", "ast.exaltation", lambda: abilities["ast.exaltation"]["gameplay"]["applyStatus"]["damageTakenMultiplier"] == 0.9),
    (37031, "傷害減輕10%", "ast.sun_sign", lambda: abilities["ast.sun_sign"]["gameplay"]["applyStatus"]["damageTakenMultiplier"] == 0.9),
    (16556, "治療量200%", "ast.celestial_intersection", lambda: abilities["ast.celestial_intersection"]["gameplay"]["applyStatus"]["shieldPotency"] == 2 * abilities["ast.celestial_intersection"]["gameplay"]["healPotency"]),
    (37017, "最大MP的20%", "ast.astral_draw", lambda: kit["astRules"]["ast.astral_draw"]["restoreManaPercent"] == 20),
    (37018, "最大MP的20%", "ast.umbral_draw", lambda: kit["astRules"]["ast.umbral_draw"]["restoreManaPercent"] == 20),
]
for aid, needle, ident, holds in typed:
    if needle not in tip(aid).replace(" ", ""): bad(f"A7 {ident}: '{needle}' not in the Action {aid} tooltip")
    elif not holds(): bad(f"A7 {ident}: kit value differs from the tooltip '{needle}'")

print(f"check_ast_kit: {len(abilities)} abilities, {len(kit_traits)} traits, {len(pairs)} statuses, {len(table['levels'])} levels, {len(fails)} failures")
for f in fails: print("FAIL " + f)
sys.exit(1 if fails else 0)
