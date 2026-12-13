"""Static checker for the doh-GSM lane (data/original-client/quests/e27-doh-GSM). Read-only; writes nothing.

  python -I -B -X utf8 tools/e27/check_doh_gsm.py [--root R] [--folder DIR] [--sheets [--tc TCDIR]] [--json]

Checks (each failure is one line starting with FAIL):
  served   register.servedCapabilities equals SUPPORTED_CAPABILITIES parsed from work/original-client-run/event_flow.py
  register a registered quest must have a definition file whose needed capabilities are all served; the lane ships none
  quest    every definition equals the local Quest record (name, level, previous, RITEM ids, rewards) when data/story is present
  blockers a closed definition lists a blocker for every unserved capability; no definition is marked servable
  cand     the two playable-shape candidates carry every key of the definitions-e25d.json entries they were modelled on
  recipes  recipes-gsm.json rows are internally consistent; with --sheets they equal the installed Recipe/RecipeLevelTable/Item rows
Nothing here proves client behaviour.
"""
import argparse, json, re, sys
from pathlib import Path

DEFAULT_FOLDER = "data/original-client/quests/e27-doh-GSM"


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf8"))


def served_caps(root):
    t = (Path(root) / "work/original-client-run/event_flow.py").read_text(encoding="utf8")
    m = re.search(r"^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", t, re.M)
    return set(re.findall(r"'([^']+)'", m.group(1))) if m else set()


def check(root, folder=DEFAULT_FOLDER, sheets=False, tc=None):
    root = Path(root); base = root / folder; errs = []
    reg = jload(base / "register.json")
    served = served_caps(root)
    cs = (root / "src/Reimagined.Runs/ClientQuests.cs").read_text("utf8")
    declaration = re.search(r"FrontServedCapabilities\s*=[^{]*\{([^}]+)\}", cs)
    rules = set(re.findall(r'"([^"]+)"', declaration[1])) if declaration else set()
    if not served or served != rules:
        errs.append("FAIL served: front and rules disagree")
    job = reg["classJob"]
    if json.dumps(job["abbr"]) + ", " + str(job["id"]) + ", " + json.dumps(job["name"], ensure_ascii=False) not in cs or 'GetEnvironmentVariable("OF_DOH") == "1"' not in cs:
        errs.append("FAIL GSM: opt-in class lookup missing")
    if reg.get("register") != []:
        errs.append("FAIL register: GSM requires live validation")
    if set(reg.get("servedCapabilities", [])) != served:
        errs.append("FAIL served: register.servedCapabilities %s != event_flow.py %s (regenerate)" % (sorted(reg.get("servedCapabilities", [])), sorted(served)))
    defs = {}
    for q in reg["quests"]:
        p = root / q["definitionFile"]
        if not p.exists(): errs.append("FAIL register: missing %s" % q["definitionFile"]); continue
        d = jload(p); defs[q["questId"]] = d
        if d["questId"] != q["questId"] or Path(q["definitionFile"]).stem != str(q["questId"]): errs.append("FAIL register: id mismatch %s" % q["definitionFile"])
        missing = set(d["capabilities"]["needed"]) - served
        if set(q["unserved"]) != missing or set(d["capabilities"]["unserved"]) != missing:
            errs.append("FAIL capability gap: %s" % q["questId"])
        if d.get("servable"): errs.append("FAIL blockers: %d marked servable" % q["questId"])
    for qid in reg["register"]:
        d = defs.get(qid)
        if d is None: errs.append("FAIL register: %s registered without a definition" % qid); continue
        if d["blockers"] or set(d["capabilities"]["needed"]) - served: errs.append("FAIL register: %d registered but blocked / needs %s" % (qid, sorted(set(d["capabilities"]["needed"]) - served)))
    # quests vs local records
    story = root / "data/story/quests/quests"
    if story.exists():
        chain = {c["id"]: c for c in jload(root / "data/story/jobquests/GSM.json")["chain"]}
        for qid, d in defs.items():
            r = jload(story / ("%d.json" % qid))
            if d["name"] != r["name"]: errs.append("FAIL quest: %d name %r != %r" % (qid, d["name"], r["name"]))
            if qid in chain and d["level"] != chain[qid]["level"]: errs.append("FAIL quest: %d level" % qid)
            if d["requirements"]["previous"] != [p["id"] for p in r["requirements"]["previousQuests"]]: errs.append("FAIL quest: %d previous" % qid)
            rit = [(p["instruction"], p["value"]) for p in r["questParams"] if re.fullmatch(r"RITEM\d+", p["instruction"])]
            if rit != [(x["param"], x["itemId"]) for x in d["requiredItems"]]: errs.append("FAIL quest: %d RITEM %s != %s" % (qid, rit, [(x["param"], x["itemId"]) for x in d["requiredItems"]]))
            if [(i["itemId"], i["count"]) for i in r["rewards"]["items"]] != [(i["itemId"], i["count"]) for i in d["reward"]["items"]]: errs.append("FAIL quest: %d reward items" % qid)
            if r["rewards"]["gil"] != d["reward"]["gil"] or r["rewards"]["expFactor"] != d["reward"]["expFactor"]: errs.append("FAIL quest: %d gil/expFactor" % qid)
            if d["classJob"]["id"] != 11 or d["classJob"]["abbr"] != "GSM": errs.append("FAIL quest: %d classJob" % qid)
    # blockers per unserved capability
    for qid, d in defs.items():
        kinds = {b["kind"] for b in d["blockers"]}
        for c in d["capabilities"]["needed"]:
            if c not in served and c not in kinds: errs.append("FAIL blockers: %d needs %s without a blocker" % (qid, c))
        if set(d["capabilities"]["frontServed"]) != served: errs.append("FAIL served: %d definition frontServed is stale" % qid)
        if not d["blockers"]: errs.append("FAIL blockers: %d closed without any blocker" % qid)
    # candidates
    ref = root / "data/original-client/quests/definitions-e25d.json"
    if ref.exists():
        refd = {q["questId"]: q for q in jload(ref)["quests"]}
        for qid, model in ((65723, 65719), (66144, 65882)):
            c = jload(base / ("%d.playable.json" % qid)); m = refd[model]
            miss = sorted(set(m) - set(c) - {"e27"})
            if miss: errs.append("FAIL cand: %d lacks keys %s of %d" % (qid, miss, model))
            if set(c["capabilities"]) - served: errs.append("FAIL cand: %d capability not served" % qid)
            for s in c["steps"]:
                ms = [x for x in m["steps"] if x["type"] == s["type"] or True][0]
                if set(ms) - set(s): errs.append("FAIL cand: %d step %s lacks %s" % (qid, s["seq"], sorted(set(ms) - set(s))))
            sm = jload(base / ("scenes/%d.json" % qid))
            if sm["questId"] != qid or sm["sequences"] != [s["seq"] for s in c["steps"]]: errs.append("FAIL cand: %d scene map sequences" % qid)
    # recipes
    rd = jload(base / "recipes-gsm.json"); ids = set()
    for r in rd["rows"]:
        ids.add(r["id"])
        if r["quantity"] <= 0 or not r["materials"] or any(m["quantity"] <= 0 for m in r["materials"]): errs.append("FAIL recipes: row %d materials" % r["id"])
        if r["simple"] != (not any(r["requirements"].values())): errs.append("FAIL recipes: row %d simple flag" % r["id"])
    for qid, d in defs.items():
        def walk(n):
            for x in n.get("recipes", []):
                if x["recipe"] not in ids: errs.append("FAIL recipes: %d uses recipe %d not in recipes-gsm.json" % (qid, x["recipe"]))
                for a in x["ingredients"]:
                    if "sub" in a: walk(a["sub"])
        for it in d["requiredItems"]: walk(it["craft"])
    if sheets:
        sys.path.insert(0, str(root / "tools/job_audit"))
        from local_excel import read_sheet
        tcroot = Path(tc) if tc else root.parent / "FINAL FANTASY XIV TC"
        assets = tcroot / "素材提取/named_tables/exd"
        schema = tcroot / "FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema"
        import hashlib

        def tab(name, keys, rows):
            lay = json.loads((schema / (name + ".json")).read_bytes())
            if hashlib.sha256((assets / (name + ".exh")).read_bytes()).hexdigest() != lay["header_sha256"]: raise ValueError("EXH differs " + name)
            f = {x["name"]: x for x in lay["fields"] if x["name"] in keys}
            sh = read_sheet(assets, name, row_ids=set(rows), source_columns={x["original_index"] for x in f.values()})
            ph = {c["sourceColumn"]: c for c in sh.columns}
            mp = {}
            for k, x in f.items():
                c = ph[x["original_index"]]
                if (c["offset"], c["type"]) != (x["original_offset"], x["original_type_code"]): raise ValueError((name, k))
                mp[k] = c["name"]
            return {i: {k: d[v] for k, v in mp.items()} for i, d in sh.rows.items()}
        keys = ["CraftType", "ItemResult", "AmountResult", "RecipeLevelTable"] + ["Ingredient[%d]" % i for i in range(8)] + ["AmountIngredient[%d]" % i for i in range(8)]
        rec = tab("Recipe", keys, ids)
        lev = tab("RecipeLevelTable", ["ClassJobLevel"], {r["levelRow"] for r in rd["rows"]})
        for r in rd["rows"]:
            s = rec.get(r["id"])
            if s is None: errs.append("FAIL recipes: sheet has no row %d" % r["id"]); continue
            mats = [(s["Ingredient[%d]" % i], s["AmountIngredient[%d]" % i]) for i in range(8) if s["AmountIngredient[%d]" % i]]
            if (s["CraftType"], s["ItemResult"], s["AmountResult"], lev[s["RecipeLevelTable"]]["ClassJobLevel"], mats) != (r["craftType"], r["result"], r["quantity"], r["level"], [(m["item"], m["quantity"]) for m in r["materials"]]):
                errs.append("FAIL recipes: row %d differs from the installed sheet" % r["id"])
    return errs


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[2]))
    ap.add_argument("--folder", default=DEFAULT_FOLDER)
    ap.add_argument("--sheets", action="store_true")
    ap.add_argument("--tc", default=None, help="TC install root (default: <root>/../FINAL FANTASY XIV TC); read-only")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    errs = check(a.root, a.folder, a.sheets, a.tc)
    if a.json: print(json.dumps({"errors": errs}, ensure_ascii=False, indent=1))
    else:
        for e in errs: print(e)
        print("doh-GSM check: %s (%d failures)" % ("FAIL" if errs else "PASS", len(errs)))
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
