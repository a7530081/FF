"""Checker for data/original-client/quests/e27-gap-data-6 (lane gap-data-6). Engineering checks only; nothing is run in client or server.

Run from the repo root:  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/quests/e27-gap-data-6/check_gap_data_6.py
Options: --root <repo root>   --tables <TC named_tables/exd> (or E27_TC_TABLES)   --akutrack (also re-read the AkuTrack observation catalogue, ~1 min)   --allow-drift (definitions-e25d changed: report only)
Validates every entry against local sources: quest-status.json slice, definitions-e25d.json (sha), data/story/scenes/<id>.json (scenes, text keys,
YesNoQuestBattle, actor defines), TC exd sheets ENpcResident / BNpcName / BNpcBase / Level / quest text, Sapphire 3.3 reference scripts.
"""
import gzip, hashlib, json, math, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[sys.argv.index("--root") + 1]).resolve() if "--root" in sys.argv else HERE.parents[3]
sys.path.insert(0, str(ROOT / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

import os  # noqa: E402
EXD = Path(sys.argv[sys.argv.index("--tables") + 1] if "--tables" in sys.argv else os.environ.get("E27_TC_TABLES", "D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd"))  # read-only TC named_tables
GROUP_RE = r"no scene mapping|no BNpcName|spawn group|not placed|placement"   # same predicate as gap-data-1/2/3/5
SAPDIR = ROOT / "work/world-evidence-pack/v2/research_completion/rewards_scripts/sources/Sapphire/src/scripts/quest"
SAPFILE = {66519: "subquest/coerthas_central/GaiUsc408.cpp"}
AKU = ROOT / "work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz"
# (quest, BNpcBase, Level row) -> (BNpcName id, AkuTrack record ids cited)
AKU_CLAIMS = {(65884, 166, 4074126): (1177, [14705873]), (65884, 1238, 4184413): (1177, [8326866]),
              (65904, 3566, 5589315): (3118, [54194345])}
RETIRED = {66060: ("勞班緩衝地找勞班", (70058, 1006657)), 66211: ("沉溺海豚亭找巴德龍", (65781, 1000972)), 66718: ("喪靈鐘找斯拉佛伯恩", None)}
RET = "retired variant (issuer ENpc 1034221 has no name and no Level row; ToDo asks to abandon and re-accept): never offer"
errs, notes = [], []
def bad(m): errs.append(m)
def load(p): return json.load(open(p, encoding="utf8"))
def sha(o): return hashlib.sha256(json.dumps(o, ensure_ascii=False, sort_keys=True).encode("utf8")).hexdigest()

status = load(ROOT / "work/codex/arr-base/quest-status.json")
group = sorted([e for e in status if e["status"] != "等實機" and re.search(GROUP_RE, e["reason"], re.I)], key=lambda e: e["id"])
slice_ids = [e["id"] for i, e in enumerate(group) if i % 6 == 5]
defs = {q["questId"]: q for q in load(ROOT / "data/original-client/quests/definitions-e25d.json")["quests"]}
reg = load(HERE / "register.json")
if reg["selection"]["ids"] != slice_ids: bad(f"slice changed: register {reg['selection']['ids']} vs now {slice_ids}")
done = [c["questId"] for c in reg["covered"]] + [x["questId"] for x in reg["quests"]] + [x["questId"] for x in reg.get("retired", [])]
if sorted(done) != sorted(slice_ids): bad("covered + quests + retired must partition the slice")
if sorted(x["questId"] for x in reg.get("retired", [])) != sorted(reg.get("outOfScope", [])): bad("outOfScope != retired")
for x in reg.get("retired", []):
    if (HERE / ("%d.json" % x["questId"])).exists(): bad(f"{x['questId']}: retired variant must not ship a definition file")
lanes = ROOT / "work/e27/lanes"
for c in reg["covered"]:
    hit = False
    for lane in [x.split(" ")[0] for x in c["coveredBy"]]:
        for p in (lanes / lane).glob("*.patch") if (lanes / lane).exists() else []:
            if re.search(r"^\+\+\+ b/\S*/%d\.json$" % c["questId"], p.read_text(encoding="utf8", errors="replace"), re.M): hit = True
    if lanes.exists() and not hit: bad(f"covered {c['questId']}: no per-quest definition found in {c['coveredBy']}")

enpc = read_sheet(EXD, "ENpcResident", source_columns={0}).rows
bnn = read_sheet(EXD, "BNpcName", source_columns={0}).rows
level = read_sheet(EXD, "Level").rows            # Column0-2 position, Column5 Object, Column8 territory, Column9 type
bnb_ids = set(read_sheet(EXD, "BNpcBase").rows)
quest_sheet = read_sheet(EXD, "Quest", source_columns={0}).rows
qtext = {}
def text_rows(sub, nid):
    k = (sub, nid)
    if k not in qtext: qtext[k] = read_sheet(EXD, f"quest/{sub}/{nid}").rows
    return qtext[k]

def ints_by(d):
    return {(s["seq"], i["actorId"], i["headScene"]): i for s in d["steps"] for i in s["interactions"]}

for ent in reg["quests"]:
    q = ent["questId"]; f = load(HERE / ent["file"]); d0 = defs[q]; d = f["definition"]
    if f["questId"] != q or f["name"] != d0["name"] or d["name"] != d0["name"]: bad(f"{q}: id/name not verbatim from definitions-e25d")
    if f["baseDefinitionSha256"] != sha(d0):
        (notes if "--allow-drift" in sys.argv else errs).append(f"{q}: definitions-e25d entry changed since this lane was built (regenerate)")
    rm, add = f["gatesRemoved"], f["gatesAdded"]
    for g in rm:
        if g not in d0["gates"]: bad(f"{q}: removed gate not in base: {g}")
    exp = []
    for g in [g for g in d0["gates"] if g not in rm] + add:
        if g not in exp: exp.append(g)
    if d["gates"] != exp or f["closedBecause"]["remainingGates"] != exp or ent["remainingGates"] != exp: bad(f"{q}: gate bookkeeping differs")
    if not f["closed"] or not ent["closed"]: bad(f"{q}: must stay closed")
    if not (exp or d0["capabilities"]): bad(f"{q}: nothing left closing it; it should not be in this lane")
    # ---- capabilities: base, plus eobj-interact only when the definition has an interact-eobj interaction (closing-only)
    extra = set(d["capabilities"]) - set(d0["capabilities"])
    has_eobj = any(i["trigger"] == "interact-eobj" for s in d["steps"] for i in s["interactions"])
    if not set(d0["capabilities"]) <= set(d["capabilities"]) or extra - {"eobj-interact"}: bad(f"{q}: capabilities {d['capabilities']} not base {d0['capabilities']} (+eobj-interact)")
    if has_eobj and "eobj-interact" not in d["capabilities"]: bad(f"{q}: interact-eobj interaction without eobj-interact")
    if d["capabilities"] != f["closedBecause"]["capabilities"] or d["capabilities"] != ent["capabilities"]: bad(f"{q}: capability bookkeeping differs")
    st = load(ROOT / f"data/story/scenes/{q}.json")
    scenes = {s["scene"]: s for s in st["scenes"]}
    dvals = {v.get("value") for k, v in st["defines"].items() if re.match(r"(ACTOR|EOBJECT)\d+$", k)}
    qb0 = (st["defines"].get("QUESTBATTLE0") or {}).get("value")
    # ---- edits log against base and result
    b, a = ints_by(d0), ints_by(d)
    for e in f["edits"]:
        if "removed" in e:
            k = (e["seq"], e["removed"]["actorId"], e["removed"]["headScene"])
            if k not in b: bad(f"{q}: removed interaction {k} not in base")
        else:
            k = (e["seq"], e["added"]["actorId"], e["added"]["headScene"])
            if k not in a: bad(f"{q}: added interaction {k} missing in definition")
    for k, it in a.items():
        if "e27" not in it:
            if k not in b or b[k] != it: bad(f"{q}: interaction {k} changed without an e27 record")
            continue
        seq, actor, head = k
        if actor not in dvals: bad(f"{q}: actor {actor} not an ACTOR/EOBJECT define of the client script")
        if actor < 2000000 and it["actorName"] != (enpc.get(actor) or {}).get("Column0"): bad(f"{q}: actor {actor} name not verbatim ENpcResident")
        plan = [p["scene"] for p in it["playPlan"]]
        if plan[0] != head or any(s not in scenes for s in plan): bad(f"{q}: scene(s) {plan} not in data/story/scenes/{q}.json")
        keys = [x["define"] for s in plan for stp in scenes[s]["steps"] for x in (stp.get("args") or []) if isinstance(x, dict) and str(x.get("define", "")).startswith("TEXT_")]
        if keys != it["e27"]["sceneTextKeys"]: bad(f"{q}: text keys of {plan} differ")
        yn = any(stp["method"] == "YesNoQuestBattle" for s in plan for stp in scenes[s]["steps"])
        sq = it["startsQuestBattle"]
        if yn != bool(sq) or (sq and sq["questBattleId"] != qb0): bad(f"{q}: startsQuestBattle of {k} inconsistent with YesNoQuestBattle/QUESTBATTLE0")
        if it["confidence"] == "reference":
            src = (SAPDIR / SAPFILE[q]).read_text(encoding="utf8", errors="replace").splitlines()
            name = None
            for ln in src:
                m = re.search(r"auto (\w+) = (\d+);", ln) or re.search(r"QuestEobject (\w+) = \{ (\d+),", ln)
                if m and int(m.group(2)) == actor: name = m.group(1)
            if not name: bad(f"{q}: Sapphire has no constant for {actor}"); continue
            want = "Scene%05d" % head
            ok = False
            for i, ln in enumerate(src):
                if re.search(r"case %s(\.id)?:" % name, ln):
                    if any(want in x for x in src[i:i + 16]): ok = True
            if not ok: bad(f"{q}: Sapphire case {name} does not reach {want}")
    # ---- kills / receiver
    for s0, s in zip(d0["steps"], d["steps"]):
        for k0, k in zip(s0["kills"], s["kills"]):
            if k0 == k: continue
            if k["bnpcBaseId"] not in bnb_ids: bad(f"{q}: BNpcBase {k['bnpcBaseId']} not in sheet")
            if k["name"] != (bnn.get(k["bnpcNameId"]) or {}).get("Column0"): bad(f"{q}: BNpcName {k['bnpcNameId']} text not verbatim")
            lv = level.get(k["eventEnemy"]["levelRow"])
            if not lv or lv["Column5"] != k["bnpcBaseId"]: bad(f"{q}: Level row of BNpcBase {k['bnpcBaseId']} differs")
            if (q, k["bnpcBaseId"], k["eventEnemy"]["levelRow"]) not in AKU_CLAIMS: bad(f"{q}: kill change without AkuTrack claim")
    if d["receiver"] != d0["receiver"]:
        r = d["receiver"]; lv = level.get(r["levelRow"])
        if not lv or lv["Column5"] != r["enpcBaseId"] or lv["Column8"] != r["territoryId"] or lv["Column9"] != 8: bad(f"{q}: receiver Level row mismatch")
        elif max(abs(lv[f"Column{i}"] - r["position"][i]) for i in range(3)) > 0.002: bad(f"{q}: receiver position mismatch")
        others = [i for i, x in level.items() if x.get("Column5") == r["enpcBaseId"] and i != r["levelRow"]]
        if others: bad(f"{q}: receiver Level row not unique {others}")
        if r["name"] != (enpc.get(r["enpcBaseId"]) or {}).get("Column0"): bad(f"{q}: receiver name not verbatim")
    # ---- cited quest-text rows
    for res in f["resolutions"]:
        for ev in res["evidence"]:
            for sub, nid, row, key in re.findall(r"exd quest/(\d{3})/(\w+) row (\d+) \((\w+)\)", ev["ref"]):
                c0 = (text_rows(sub, nid).get(int(row)) or {}).get("Column0") or ""
                if not c0.endswith("_" + key): bad(f"{q}: cited text row {nid} {row} is {c0}, not {key}")
            if ev["label"] not in ("MEASURED", "INFERRED", "OPEN"): bad(f"{q}: bad evidence label {ev['label']}")
    # ---- retired variants: issuer facts
    if RET in d["gates"]:
        if d0["issuer"]["enpcBaseId"] != 1034221 or (enpc.get(1034221) or {}).get("Column0"): bad(f"{q}: retired gate but issuer is not the unnamed 1034221")
        if any(x.get("Column5") == 1034221 for x in level.values()): bad(f"{q}: 1034221 has a Level row; retired-variant claim wrong")
        frag, succ = RETIRED[q]
        nid = d0["nativeId"]
        t = text_rows(nid.split("_")[1][:3], nid).get(24) or {}
        if t.get("Column0", "").split("_")[-2:] != ["TODO", "00"] or "本任務已經過調整" not in t.get("Column1", "") or frag not in t.get("Column1", ""):
            bad(f"{q}: TODO_00 row 24 does not carry the retired notice / {frag}")
        qs = [i for i, r in quest_sheet.items() if r.get("Column0") == quest_sheet[q]["Column0"] and i != q]
        if qs != ([succ[0]] if succ else []): bad(f"{q}: same-name Quest rows {qs} != {succ}")
        if succ and (defs.get(succ[0]) or {}).get("issuer", {}).get("enpcBaseId") != succ[1]: bad(f"{q}: successor issuer mismatch")
    # ---- one quest-battle prompt per interaction; chains after YesNo/Menu must be conditional
    owners = {}
    for s in d["steps"]:
        for it in s["interactions"]:
            plan = it["playPlan"]
            for i, p in enumerate(plan):
                sc = scenes.get(p["scene"])
                if sc and any(stp["method"] == "YesNoQuestBattle" for stp in sc["steps"]):
                    owners.setdefault(p["scene"], []).append((s["seq"], it["actorId"]))
                if i and scenes.get(plan[i - 1]["scene"]) and any(stp["method"] in ("YesNo", "Menu", "YesNoQuestBattle") for stp in scenes[plan[i - 1]["scene"]]["steps"]) \
                        and (p["when"] or {}).get("op") in (None, "any") and "e27" in it:
                    bad(f"{q}: scene {p['scene']} chained after a choice scene without a condition")
    for sc, o in owners.items():
        if len(o) > 1: bad(f"{q}: quest-battle prompt scene {sc} claimed by {o}")

# ---- retired variants (no definition file): facts re-checked against the base definition and the sheets
for x in reg.get("retired", []):
    q = x["questId"]; d0 = defs[q]
    if x["baseDefinitionSha256"] != sha(d0):
        (notes if "--allow-drift" in sys.argv else errs).append(f"{q}: definitions-e25d entry changed since this lane was built (regenerate)")
    if x["name"] != d0["name"] or x["nativeId"] != d0["nativeId"] or x["gatesInBase"] != d0["gates"]: bad(f"{q}: retired entry differs from definitions-e25d")
    if d0["issuer"]["enpcBaseId"] != 1034221 or (enpc.get(1034221) or {}).get("Column0"): bad(f"{q}: retired but issuer is not the unnamed 1034221")
    if any(v.get("Column5") == 1034221 for v in level.values()): bad(f"{q}: 1034221 has a Level row; retired-variant claim wrong")
    frag, succ = RETIRED[q]
    nid = d0["nativeId"]
    t = text_rows(nid.split("_")[1][:3], nid).get(24) or {}
    if t.get("Column0", "").split("_")[-2:] != ["TODO", "00"] or "本任務已經過調整" not in t.get("Column1", "") or frag not in t.get("Column1", ""):
        bad(f"{q}: TODO_00 row 24 does not carry the retired notice / {frag}")
    qs = [i for i, r in quest_sheet.items() if r.get("Column0") == quest_sheet[q]["Column0"] and i != q]
    if qs != ([succ[0]] if succ else []): bad(f"{q}: same-name Quest rows {qs} != {succ}")
    if succ and (defs.get(succ[0]) or {}).get("issuer", {}).get("enpcBaseId") != succ[1]: bad(f"{q}: successor issuer mismatch")
    r = x["receiverFound"]; lv = level.get(r["levelRow"])
    if not lv or lv["Column5"] != r["enpcBaseId"] or lv["Column8"] != r["territoryId"] or lv["Column9"] != 8: bad(f"{q}: receiver Level row mismatch")
    elif max(abs(lv[f"Column{i}"] - r["position"][i]) for i in range(3)) > 0.002: bad(f"{q}: receiver position mismatch")
    if [i for i, v in level.items() if v.get("Column5") == r["enpcBaseId"] and i != r["levelRow"]]: bad(f"{q}: receiver Level row not unique")
    if r["name"] != (enpc.get(r["enpcBaseId"]) or {}).get("Column0") or r["enpcBaseId"] != d0["receiver"]["enpcBaseId"]: bad(f"{q}: receiver name/id not verbatim")
    for res in x["resolutions"]:
        for ev in res["evidence"]:
            for sub, nid2, row, key in re.findall(r"exd quest/(\d{3})/(\w+) row (\d+) \((\w+)\)", ev["ref"]):
                c0 = (text_rows(sub, nid2).get(int(row)) or {}).get("Column0") or ""
                if not c0.endswith("_" + key): bad(f"{q}: cited text row {nid2} {row} is {c0}, not {key}")

if "--akutrack" in sys.argv:
    want = {i: (q, b, lv, n) for (q, b, lv), (n, ids) in AKU_CLAIMS.items() for i in ids}
    seen = set()
    with gzip.open(AKU, "rt", encoding="utf8") as fh:
        for line in fh:
            o = json.loads(line)
            if o["id"] in want:
                q, b, lv, n = want[o["id"]]; L = level[lv]
                dist = math.dist((o["x"], o["y"], o["z"]), (L["Column0"], L["Column1"], L["Column2"]))
                if int(o["base_id"]) != b or o["nid"] != n or o["zone_id"] != L["Column8"] or dist > 5.0: bad(f"AkuTrack record {o['id']} does not support {q}/{b}->{n} (d={dist:.1f})")
                seen.add(o["id"])
    if seen != set(want): bad(f"AkuTrack records missing: {sorted(set(want) - seen)}")
else:
    notes.append("AkuTrack claims not re-read (pass --akutrack)")

print("slice:", slice_ids, "| covered:", [c["questId"] for c in reg["covered"]], "| files:", len(reg["quests"]), "| retired:", [x["questId"] for x in reg.get("retired", [])], "| all closed")
for n in notes: print("NOTE", n)
for e in errs: print("FAIL", e)
print("RESULT", "FAIL %d" % len(errs) if errs else "PASS")
sys.exit(1 if errs else 0)
