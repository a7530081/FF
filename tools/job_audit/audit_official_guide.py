"""Cross-check the official TC guide extraction against the local TC sheet data, and audit quest gating.

Reads data/jobs/reference/official-guide/*.json, data/jobs/generated/**, catalogs, curated kits.
Writes data/jobs/reference/official-guide-crosscheck.json and data/jobs/reference/acquisition-audit.json.
Reference data only; touches nothing else.
"""
import json, re, glob, unicodedata, difflib, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
G = ROOT / "data/jobs/generated"
OFF = ROOT / "data/jobs/reference/official-guide"
J = ROOT / "data/jobs"
def load(p): return json.load(open(p, encoding="utf8"))

gindex = load(G / "index.json")["jobs"]
BY_ABBR = {j["abbr"]: j for j in gindex}
NAME2ABBR = {j["name"]: j["abbr"] for j in gindex}
ROLE_NAMES = {"防護職業": "tank", "近戰職業": "melee", "遠程物理職業": "ranged-physical", "遠程魔法職業": "caster", "治療職業": "healer", "魔法職業": "caster", "遠程職業": "ranged"}

VARIANTS = {"残": "殘", "隠": "隱"}  # Japanese/simplified glyph variants seen in the page text
def norm(s):
    s = unicodedata.normalize("NFKC", s or "").replace(" ", "").replace("　", "")
    return "".join(VARIANTS.get(ch, ch) for ch in s)

# ---------- full Action sheet (for page rows the generated membership does not carry) ----------
import sys
sys.path.insert(0, str(ROOT / "tools/job_audit"))
from _skilldefs_sheets import DEFAULT_SCHEMAS, DEFAULT_TABLES, load as _load_sheet
_ACT = _load_sheet(DEFAULT_TABLES, "Action", DEFAULT_SCHEMAS)
ACT_BY_NAME = collections.defaultdict(list)
for _rid, _r in _ACT.rows.items():
    if _r.get("Name"): ACT_BY_NAME[_r["Name"]].append((_rid, _r))
_Q = _load_sheet(DEFAULT_TABLES, "Quest", DEFAULT_SCHEMAS)
QNAME = {rid: r.get("Column0") for rid, r in _Q.rows.items()}
def sheet_lookup(name, level):
    out = []
    for rid, r in ACT_BY_NAME.get(name, []):
        if r.get("IsPvP"): continue
        if r.get("ClassJobLevel") == level:
            out.append({"actionId": rid, "classJob": r.get("ClassJob"), "classJobLevel": r.get("ClassJobLevel"),
                        "isPlayerAction": r.get("IsPlayerAction"), "classJobCategory": r.get("ClassJobCategory"),
                        "unlockLink": r.get("UnlockLink")})
    return out

# ---------- our data ----------
manifest = load(J / "catalog-manifest.json")["files"]
catalog_abil = []   # (file, ability)
catalog_jobs = {}
for f in manifest:
    d = load(J / f)
    for a in d.get("abilities", []): catalog_abil.append((f, a))
    for j in d.get("jobs", []): catalog_jobs.setdefault(j["id"], []).append((f, j))
ABIL_BY_ID = {}
for f, a in catalog_abil: ABIL_BY_ID.setdefault(a["id"], []).append((f, a))
ABIL_BY_ACTION = collections.defaultdict(list)
for f, a in catalog_abil:
    for aid in a.get("sourceActionIds", []): ABIL_BY_ACTION[aid].append((f, a))
curated = {}
for p in glob.glob(str(J / "curated/*.json")):
    if p.endswith(".kit.json"): continue
    c = load(p); curated[c["job"]] = c
kits = {}
for p in glob.glob(str(J / "curated/*.kit.json")):
    k = load(p); kits[k["job"]] = k
# action -> (curated job file, pool minPermanentLevel); action -> kit ability ids
POOL = collections.defaultdict(list)
for jb, c in curated.items():
    for e in c["draftPool"]["entries"]: POOL[e["actionId"]].append((jb, e.get("minPermanentLevel")))
KITBIND = collections.defaultdict(list)
for jb, k in kits.items():
    for b in k.get("levelBindings", []): KITBIND[b["actionId"]].append((jb, b["abilityId"]))
    for pa in k.get("projectAbilities", []): pass
DISP = collections.defaultdict(list)
for jb, c in curated.items():
    for d in c["dispositions"]: DISP[d["actionId"]].append((jb, d["disposition"]))
jq = load(J / "job-quests.json")["jobQuests"]
JQ_BY_ID = {q["questId"]: q for q in jq}
UNLOCKS = collections.defaultdict(set)
for _jid, _lst in catalog_jobs.items():
    for _f, _j in _lst: UNLOCKS[_jid].update(_j.get("requiredUnlocks", []))
promo = {j["id"]: j for j in load(J / "job-promotions.json")["jobs"]}
PROMO_QUESTS = {}
for jid, j in promo.items():
    for u in j.get("requiredUnlocks", []): PROMO_QUESTS[jid] = u

def our_state(action_id, name, abbr_list):
    """What our data does with a TC action id."""
    abil = ABIL_BY_ACTION.get(action_id, [])
    kitab = KITBIND.get(action_id, [])
    pool = POOL.get(action_id, [])
    resolved = []
    for f, a in abil:
        resolved.append({"file": f, "abilityId": a["id"], "requiredQuestId": a.get("requiredQuestId", 0),
                         "minPermanentLevel": a.get("minPermanentLevel"), "sourceUnlockLevel": a.get("sourceUnlockLevel"),
                         "jobIds": a.get("jobIds")})
    for jb, aid in kitab:
        if aid in ABIL_BY_ID and not any(r["abilityId"] == aid for r in resolved):
            for f, a in ABIL_BY_ID[aid]:
                resolved.append({"file": f, "abilityId": aid, "requiredQuestId": a.get("requiredQuestId", 0),
                                 "minPermanentLevel": a.get("minPermanentLevel"), "sourceUnlockLevel": a.get("sourceUnlockLevel"),
                                 "jobIds": a.get("jobIds"), "via": "kit levelBinding"})
    return {"abilities": resolved, "curatedPool": [{"job": j, "minPermanentLevel": m} for j, m in pool],
            "kitBindings": [{"job": j, "abilityId": a} for j, a in kitab],
            "dispositions": [{"job": j, "disposition": d} for j, d in DISP.get(action_id, [])],
            "implemented": bool(resolved or pool or kitab)}

# ---------- helpers for value extraction ----------
def pots(text): return [int(x) for x in re.findall(r"威力[:：]\s*(\d+)", text or "")]
def bracket100(a):
    bs = a.get("parsed", {}).get("levelBrackets", [])
    best = None
    for b in bs:
        if b["fromLevel"] <= 100 <= b["toLevel"]: best = b
    return best or (bs[-1] if bs else None)

def local_cost_mp(s):
    c = s.get("primaryCost")
    if not c: return None, None
    it = c.get("interpretation") or {}
    if c["type"] == 3 and it.get("resource") == "MP": return it["amount"], "MP"
    return None, f"type{c['type']}"

cross = {"generatedAt": None, "jobs": {}}
audit = {"jobs": {}, "notes": []}

pages = {p.stem.upper(): load(p) for p in OFF.glob("*.json") if p.stem != "index"}
gated_totals = {}
class_rows = collections.defaultdict(list)  # base-class audit rows

def role_or_class(learned_by, page_abbr):
    if learned_by is None: return ("none", None)
    if learned_by in ROLE_NAMES: return ("role", learned_by)
    ab = NAME2ABBR.get(learned_by)
    if ab: return ("class" if BY_ABBR[ab]["isBaseClass"] else "job", ab)
    return ("unknown", learned_by)

for abbr, pg in sorted(pages.items()):
    if pg["pageType"] != "job":
        continue
    gen = BY_ABBR[abbr]
    actions = load(G / gen["files"]["actions"])["actions"]
    traits = load(G / gen["files"]["traits"])["traits"]
    by_name = collections.defaultdict(list)
    for a in actions: by_name[a["name"]].append(a)
    by_nname = collections.defaultdict(list)
    for a in actions: by_nname[norm(a["name"])].append(a)
    tby = collections.defaultdict(list)
    for t in traits: tby[t["name"]].append(t)
    tnby = collections.defaultdict(list)
    for t in traits: tnby[norm(t["name"])].append(t)

    page_rows = []
    for sect, rows in (("action", pg["actions"]), ("roleAction", pg["roleActions"])):
        for r in rows: page_rows.append((sect, r))
    for k, rows in pg.get("extraTables", {}).items():
        for r in rows:
            if r["level"] is not None: page_rows.append(("extra:" + k, r))
    cc = {"page": {"actions": len(pg["actions"]), "roleActions": len(pg["roleActions"]), "traits": len(pg["traits"]),
                   "roleTraits": len(pg["roleTraits"]), "extraRows": {k: len(v) for k, v in pg.get("extraTables", {}).items()}},
          "local": {"actions": len(actions), "traits": len(traits)},
          "nameMismatch": [], "pageOnly": [], "localOnly": [], "levelDiff": [], "valueDiff": [], "kindDiff": [],
          "acquisitionVsSheetQuest": [], "effectTextDiffCount": 0, "effectTextDiffNames": [], "matched": 0, "matchedNormalized": 0}
    used = set()
    arows = []
    def match(sect, r):
        cands = by_name.get(r["name"])
        how = "exact"
        if not cands:
            cands = by_nname.get(norm(r["name"]))
            how = "normalized"
        if not cands: return None, None
        free = [c for c in cands if c["id"] not in used] or cands
        lv = [c for c in free if c["sheet"]["unlockLevel"] == r["level"]]
        c = (lv or free)[0]
        return c, how
    for sect, r in page_rows:
        c, how = match(sect, r)
        row = {"section": sect, "name": r["name"], "pageLevel": r["level"], "learnedBy": r["learnedBy"],
               "pageAcquisition": r["acquisition"], "pageNote": r["acquisitionNote"]}
        if c is None:
            sug = difflib.get_close_matches(r["name"], [a["name"] for a in actions], n=2, cutoff=0.6)
            cc["pageOnly"].append({"name": r["name"], "level": r["level"], "section": sect, "learnedBy": r["learnedBy"], "closeLocalNames": sug,
                                   "inFullActionSheet": sheet_lookup(r["name"], r["level"])})
            row["sheetActionId"] = None
            row["matched"] = False
            fl = [x for x in sheet_lookup(r["name"], r["level"]) if x["classJobCategory"]]
            if fl:
                row["sheetActionId"] = fl[0]["actionId"]; row["fullSheetOnly"] = True
                row["fullSheetCandidates"] = [x["actionId"] for x in fl]
                ul = fl[0]["unlockLink"]
                row["sheetQuest"] = {"id": ul, "name": QNAME.get(ul)} if ul else None
                c = {"id": fl[0]["actionId"], "name": r["name"]}
        else:
            used.add(c["id"])
            cc["matched"] += 1
            if how == "normalized":
                cc["matchedNormalized"] += 1; cc["nameMismatch"].append({"page": r["name"], "local": c["name"], "actionId": c["id"]})
            s = c["sheet"]
            row.update({"matched": True, "sheetActionId": c["id"], "sheetLevel": s["unlockLevel"], "sheetOwnerAbbr": c["owner"]["abbr"]})
            if s["unlockLevel"] != r["level"]:
                cc["levelDiff"].append({"name": r["name"], "actionId": c["id"], "page": r["level"], "local": s["unlockLevel"]})
            if s["actionCategory"]["name"] != r["kind"]:
                cc["kindDiff"].append({"name": r["name"], "actionId": c["id"], "page": r["kind"], "local": s["actionCategory"]["name"]})
            # values
            diffs = []
            ls = bracket100(c)
            if abs(s["castSeconds"] - (r["castSeconds"] or 0)) > 1e-6:
                diffs.append(("cast", r["castSeconds"], s["castSeconds"]))
            if r["recastSeconds"] is not None and abs(s["recastSeconds"] - r["recastSeconds"]) > 1e-6:
                diffs.append(("recast", r["recastSeconds"], s["recastSeconds"]))
            mp, res = local_cost_mp(s)
            pmp = r["mpValue"]
            if res == "MP" or pmp is not None:
                if (mp or 0) != (pmp or 0) and res in ("MP", None):
                    diffs.append(("mp", pmp, mp))
            if s["rangeMeters"] is not None and s["rangeMeters"] >= 0 and r["range"] is not None and abs(s["rangeMeters"] - r["range"]) > 1e-6:
                diffs.append(("range", r["range"], s["rangeMeters"]))
            if r["radius"] is not None and s["effectRangeMeters"] is not None and abs(s["effectRangeMeters"] - r["radius"]) > 1e-6:
                diffs.append(("radius", r["radius"], s["effectRangeMeters"]))
            pp = pots(r.get("effect")); lp = pots(ls["text"]) if ls else []
            if pp != lp: diffs.append(("potency", pp, lp))
            if ls and norm(ls["text"]).replace("\n", "") != norm(r.get("effect") or "").replace("\n", ""):
                cc["effectTextDiffCount"] += 1; cc["effectTextDiffNames"].append(r["name"])
            for d in diffs:
                cc["valueDiff"].append({"name": r["name"], "actionId": c["id"], "field": d[0], "page": d[1], "local": d[2],
                                        "localHasTraitLink": bool(c.get("traitLinks")), "chargesLocal": s.get("maxCharges")})
            row["valueDiffFields"] = [d[0] for d in diffs]
            uq = s.get("unlockQuest")
            row["sheetQuest"] = {"id": uq["id"], "name": uq["name"]} if uq else None
            row["sheetUnlockLink"] = s.get("unlockLink")
            gated_page = r["acquisition"] != "level"
            if gated_page != bool(uq):
                cc["acquisitionVsSheetQuest"].append({"name": r["name"], "actionId": c["id"], "level": r["level"], "pageAcquisition": r["acquisition"],
                                                      "sheetQuest": row["sheetQuest"], "sheetUnlockLink": s.get("unlockLink")})
        arows.append((sect, r, c, row))
    # local only
    for a in actions:
        if a["id"] in used: continue
        cc["localOnly"].append({"id": a["id"], "name": a["name"], "level": a["sheet"]["unlockLevel"], "owner": a["owner"]["abbr"],
                                "roleAction": a["flags"]["roleAction"], "limitBreak": a["flags"]["limitBreakTier"],
                                "conditionalOnly": a["flags"]["conditionalOnly"], "membership": a["membership"]})
    # traits
    cc["traits"] = {"nameMismatch": [], "pageOnly": [], "localOnly": [], "levelDiff": [], "matched": 0, "acquisitionVsSheetQuest": [], "effectTextDiffCount": 0}
    tused = set(); trows = []
    for sect, rows in (("trait", pg["traits"]), ("roleTrait", pg["roleTraits"])):
        for r in rows:
            cands = tby.get(r["name"]); how = "exact"
            if not cands: cands = tnby.get(norm(r["name"])); how = "normalized"
            row = {"section": sect, "name": r["name"], "pageLevel": r["level"], "learnedBy": r["learnedBy"],
                   "pageAcquisition": r["acquisition"], "pageNote": r["acquisitionNote"]}
            if not cands:
                cc["traits"]["pageOnly"].append({"name": r["name"], "level": r["level"], "close": difflib.get_close_matches(r["name"], [t["name"] for t in traits], n=2, cutoff=0.6)})
                row["matched"] = False; row["sheetTraitId"] = None; trows.append((sect, r, None, row)); continue
            free = [c for c in cands if c["id"] not in tused] or cands
            lv = [c for c in free if c["sheet"]["level"] == r["level"]]
            t = (lv or free)[0]; tused.add(t["id"]); cc["traits"]["matched"] += 1
            if how == "normalized": cc["traits"]["nameMismatch"].append({"page": r["name"], "local": t["name"], "traitId": t["id"]})
            if t["sheet"]["level"] != r["level"]:
                cc["traits"]["levelDiff"].append({"name": r["name"], "traitId": t["id"], "page": r["level"], "local": t["sheet"]["level"]})
            if norm(t["description"]).replace("\n", "") != norm(r.get("effect") or "").replace("\n", ""): cc["traits"]["effectTextDiffCount"] += 1
            q = t["sheet"].get("quest")
            row.update({"matched": True, "sheetTraitId": t["id"], "sheetLevel": t["sheet"]["level"], "sheetQuest": ({"id": q["id"], "name": q["name"]} if q else None)})
            if (r["acquisition"] != "level") != bool(q):
                cc["traits"]["acquisitionVsSheetQuest"].append({"name": r["name"], "traitId": t["id"], "level": r["level"], "pageAcquisition": r["acquisition"], "sheetQuest": row["sheetQuest"]})
            trows.append((sect, r, t, row))
    for t in traits:
        if t["id"] not in tused:
            cc["traits"]["localOnly"].append({"id": t["id"], "name": t["name"], "level": t["sheet"]["level"], "classJobId": t["sheet"]["classJobId"]})
    cross["jobs"][abbr] = cc

    # ---------- audit rows ----------
    def finish(sect, r, c, row, is_trait):
        kind, owner = role_or_class(r["learnedBy"], abbr)
        row["ownerKind"] = kind; row["ownerClass"] = owner
        row["gatedByPage"] = r["acquisition"] != "level"
        q = row.get("sheetQuest")
        row["gatedBySheet"] = bool(q)
        row["gated"] = row["gatedByPage"] or bool(q)
        if q:
            qq = JQ_BY_ID.get(q["id"])
            row["boundQuest"] = {"id": q["id"], "name": q["name"], "source": "TC Trait.Quest" if is_trait else "TC Action.UnlockLink",
                                 "inProjectJobQuests": qq is not None, "projectQuestKind": qq["kind"] if qq else None,
                                 "projectQuestPlayable": qq.get("playable") if qq else None}
        elif row["gatedByPage"]:
            row["boundQuest"] = "unbound"
            row["unboundChecked"] = ["generated sheet data: Action.UnlockLink / Trait.Quest empty" if row.get("matched") else "no matching local row by name"]
        else:
            row["boundQuest"] = None
        if is_trait:
            row["ourData"] = None
            row["problems"] = []
            row["verdict"] = "n/a (traits are not individually gated in our data)" if row["gated"] else "n/a"
            return row
        if c is None:
            row["ourData"] = None; row["verdict"] = "no local match"; row["problems"] = ["no-local-match"]; return row
        st = our_state(c["id"], c["name"], [abbr])
        row["ourData"] = st
        probs = []
        want = q["id"] if q else None
        if not st["implemented"]:
            probs.append("not-implemented")
        else:
            for ab in st["abilities"]:
                rq = ab["requiredQuestId"] or 0
                job_gate = want is not None and any(("jobquest.%d" % want) in UNLOCKS.get(jid, set()) for jid in (ab.get("jobIds") or []))
                if want and rq != want and not job_gate:
                    probs.append("missing-gate" if rq == 0 else "wrong-quest")
                elif want and rq == 0 and job_gate:
                    row["gateNote"] = "covered by the job's requiredUnlocks (promotion quest)"
                elif row["gatedByPage"] and not want and rq == 0:
                    probs.append("gated-but-quest-unbound")
                elif (not want) and rq and not row["gatedByPage"]:
                    probs.append("extra-gate")
                lv = ab.get("minPermanentLevel") if ab.get("minPermanentLevel") is not None else ab.get("sourceUnlockLevel")
                if lv is not None and lv != r["level"]:
                    probs.append("wrong-level(ours %s, page %s)" % (lv, r["level"]))
            if not st["abilities"]:
                for pl in st["curatedPool"]:
                    if pl["minPermanentLevel"] is not None and pl["minPermanentLevel"] != r["level"]:
                        probs.append("wrong-level(pool %s, page %s)" % (pl["minPermanentLevel"], r["level"]))
                if row["gated"]: probs.append("missing-gate (no catalog ability carries requiredQuestId)")
        probs = sorted(set(probs))
        row["problems"] = probs
        order = ["not-implemented", "missing-gate", "wrong-quest", "gated-but-quest-unbound", "wrong-level", "extra-gate"]
        if not probs: row["verdict"] = "ok"
        else:
            for o in order:
                if any(p.startswith(o) for p in probs): row["verdict"] = {"not-implemented": "not implemented", "missing-gate": "missing gate", "wrong-quest": "wrong quest", "gated-but-quest-unbound": "gated, quest unbound", "wrong-level": "wrong level", "extra-gate": "extra gate"}[o]; break
        return row
    out = []
    for sect, r, c, row in arows: out.append(finish(sect, r, c, row, False))
    for sect, r, t, row in trows: out.append(finish(sect, r, t, row, True))
    audit["jobs"][abbr] = {"page": pg["nameTc"], "rows": out}

# ---------- entities (31 combat classes/jobs) ----------
def key(row): return (row["section"].split(":")[0] if row["section"].startswith("trait") or row["section"] == "roleTrait" else "action", row.get("sheetActionId") or row.get("sheetTraitId") or row["name"], row["pageLevel"], row["name"])
entities = {}
for j in gindex:
    ab = j["abbr"]
    entities[ab] = {"abbr": ab, "name": j["name"], "classJobId": j["id"], "role": j["role"], "isBaseClass": j["isBaseClass"], "isLimitedJob": j["isLimitedJob"],
                    "pageSlug": None, "rows": {}, "roleRows": {}, "sourcePages": []}
SLUG = {p["abbr"]: p["slug"] for p in pages.values()}
for pa, ad in audit["jobs"].items():
    for row in ad["rows"]:
        if row["section"] in ("roleAction", "roleTrait"):
            entities[pa]["roleRows"][key(row)] = row; continue
        o = row["ownerClass"]
        if o is None or o not in entities:
            o = pa  # e.g. pet/summon sub-actions with no learn-by icon
            row["ownerNote"] = "no or unknown learn-by icon; attributed to page job"
        if pa not in entities[o]["sourcePages"]: entities[o]["sourcePages"].append(pa)
        entities[o]["rows"].setdefault(key(row), row)
for ab, e in entities.items():
    e["pageSlug"] = SLUG.get(ab)

# ---------- job acquisition ----------
jq_by_target = collections.defaultdict(list)
for q in jq: jq_by_target[q["targetJobId"]].append(q)
def quest_brief(q):
    return {"questId": q["questId"], "name": q["name"], "kind": q["kind"], "baseJobId": q["baseJobId"], "requiredLevel": q["requiredLevel"],
            "requiredClassQuestId": q.get("requiredClassQuestId"), "requiredMsqId": q.get("requiredMsqId"),
            "issuer": (q.get("issuer") or {}).get("name"), "receiver": (q.get("receiver") or {}).get("name"), "playable": q.get("playable")}
def acquisition(ab):
    g = BY_ABBR[ab]; pg = pages.get(ab)
    a = {"startingClass": g["parentAbbr"], "sheetStartingLevel": g["startingLevel"], "sheetUnlockQuestId": g["unlockQuestId"],
         "pageStartingClassText": pg.get("startingClassText") if pg else None, "promotionInPromotionsJson": None, "projectQuests": [], "notes": []}
    pr = promo.get(ab)
    if pr: a["promotionInPromotionsJson"] = {"baseJobId": pr.get("baseJobId"), "promotionLevel": pr.get("promotionLevel"), "requiredUnlocks": pr.get("requiredUnlocks")}
    for q in jq_by_target.get(ab, []): a["projectQuests"].append(quest_brief(q))
    uq = g["unlockQuestId"]
    if uq:
        qq = JQ_BY_ID.get(uq)
        a["sheetUnlockQuestInProjectData"] = quest_brief(qq) if qq else "not found locally in job-quests.json"
    if g["isBaseClass"]: a["notes"].append("Base class: available from the start (sheet startingLevel 1, no unlock quest).")
    return a
for ab, e in entities.items():
    e["acquisition"] = acquisition(ab)

# BLU
blu = pages.get("BLU")
entities["BLU"]["acquisition"]["pageStatement"] = blu["proseText"][:3000] if blu else None
entities["BLU"]["acquisition"]["pageNotes"] = {
    "limitedJob": "設限特職 (page); no starting class; level 1 start, level cap 80 (page); cannot advance the main scenario",
    "unlock": "Job quest 「自稱青魔道士的男人」 given by 利薩姆羅敏薩下層甲板 (X:9.9 Y:11.0); page lists requirement: main scenario quest 「超越幻想，究極武器」 done, 戰鬥精英/魔法導師 Lv50 shown as the NPC label (page prose)",
    "spells": "Spells are learned with the skill 「學習」: defeat a monster after it used a learnable spell (chance to learn). Level-ups do not teach spells, level does not matter for learning/using. Spells go into the 青魔法書; up to 24 active spells; 5 saved active-spell sets. 天青圖騰 (item, quest 「藍色假面誕生」 then NPC 嘎希加) teaches some spells."}
bl = load(G / BY_ABBR["BLU"]["files"]["actions"])["actions"]
entities["BLU"]["localActions"] = {"count": len(bl), "withUnlockQuest": sum(1 for a in bl if a["sheet"].get("unlockQuest")),
                                   "unlockLevels": sorted(set(a["sheet"]["unlockLevel"] for a in bl))}

# ---------- counts + serialise ----------
def vc(rows):
    c = collections.Counter(r["verdict"] for r in rows); return dict(c)
final = {"generatedBy": "tools/job_audit/audit_official_guide.py", "source": "data/jobs/reference/official-guide/*.json vs data/jobs/generated/** and catalogs",
         "verdictLegend": {"ok": "gate and level match (or covered by the job's promotion quest)", "missing gate": "implemented but no requiredQuestId (or not expressed through requiredUnlocks)",
                           "wrong quest": "requiredQuestId differs from the sheet quest", "wrong level": "our unlock level differs from sheet/page level",
                           "not implemented": "no catalog ability / curated pool / kit binding for this TC action id", "extra gate": "gated in our data but not by sheet or page"},
         "entities": {}}
for ab, e in entities.items():
    rows = list(e["rows"].values()); acts = [r for r in rows if r["section"] in ("action",) or r["section"].startswith("extra:")]
    trs = [r for r in rows if r["section"] in ("trait",)]
    gated_a = [r for r in acts if r["gated"]]
    cnt = {"actions": len(acts), "traits": len(trs),
           "questGatedActionsByPage": sum(1 for r in acts if r["gatedByPage"]), "questGatedActionsBySheet": sum(1 for r in acts if r["gatedBySheet"]),
           "questGatedActionsAny": len(gated_a),
           "boundToQuestRow": sum(1 for r in gated_a if isinstance(r["boundQuest"], dict)),
           "unbound": sum(1 for r in gated_a if r["boundQuest"] == "unbound"),
           "questGatedTraits": sum(1 for r in trs if r["gated"]),
           "implementedInOurData": sum(1 for r in acts if r.get("ourData") and r["ourData"]["implemented"]),
           "gatedVerdicts": vc(gated_a), "allVerdicts": vc(acts),
           "roleActions": sum(1 for r in e["roleRows"].values() if r["section"] == "roleAction"),
           "roleTraits": sum(1 for r in e["roleRows"].values() if r["section"] == "roleTrait")}
    final["entities"][ab] = {k: v for k, v in e.items() if k not in ("rows", "roleRows")}
    final["entities"][ab]["counts"] = cnt
    final["entities"][ab]["rows"] = sorted(rows, key=lambda r: (r["pageLevel"] or 0, r["name"]))
    final["entities"][ab]["roleRows"] = sorted(e["roleRows"].values(), key=lambda r: (r["pageLevel"] or 0, r["name"]))

json.dump(cross, open(ROOT / "data/jobs/reference/official-guide-crosscheck.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
json.dump(final, open(ROOT / "data/jobs/reference/acquisition-audit.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
for a, e in final["entities"].items():
    print(a, e["counts"]["actions"], e["counts"]["traits"], "gatedAny", e["counts"]["questGatedActionsAny"], "page", e["counts"]["questGatedActionsByPage"], "unbound", e["counts"]["unbound"], e["counts"]["gatedVerdicts"], "role", e["counts"]["roleActions"])
