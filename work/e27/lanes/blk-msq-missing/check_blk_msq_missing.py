"""Checker for data/original-client/quests/e27-blk-msq-missing/ (E27 lane blk-msq-missing).

Static only: re-reads the TC sheets, the decoded quest scripts (data/story/scenes) and the records, and checks every name, Level row,
scene number and kill binding written by the lane. It never starts a game, server or listener.

Run after apply:   python -I -B -X utf8 data/original-client/quests/e27-blk-msq-missing/check_blk_msq_missing.py
Run before apply:  python -I -B -X utf8 <this file> --root D:/Download/remake --data-dir work/e27/lanes/blk-msq-missing/stage/data/original-client/quests/e27-blk-msq-missing
Exit 0 = no error.
"""
import argparse, json, sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--root", default=None)
ap.add_argument("--data-dir", default=None)
ap.add_argument("--exd", default="D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
a = ap.parse_args()
HERE = Path(__file__).resolve().parent
ROOT = Path(a.root) if a.root else HERE.parents[3]
DATA = (ROOT / a.data_dir) if a.data_dir and not Path(a.data_dir).is_absolute() else (Path(a.data_dir) if a.data_dir else HERE)
EXD = Path(a.exd)
sys.path.insert(0, str(ROOT / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

ERR, INFO = [], []


def err(m):
    ERR.append(m)


def rd(p):
    return json.loads(Path(p).read_text("utf-8"))


ENPC = read_sheet(EXD, "ENpcResident", source_columns={0}).rows
EOBJ = read_sheet(EXD, "EObjName", source_columns={0}).rows
BNAME = read_sheet(EXD, "BNpcName", source_columns={0}).rows
LEVEL = read_sheet(EXD, "Level").rows
EMOTE = read_sheet(EXD, "Emote", row_ids={22}).rows
EVITEM = read_sheet(EXD, "EventItem", row_ids={2000596}).rows
MSQ = (66053, 66280, 66282)
QUEST = read_sheet(EXD, "Quest", row_ids=set(MSQ)).rows
SERVED = {"cutscene", "guild-join", "hand-over", "scene-zone-move"}


def check_level(where, row, obj=None, terr=None, pos=None):
    r = LEVEL.get(row)
    if r is None:
        return err("%s: Level row %s missing" % (where, row))
    if obj is not None and r["Column5"] != obj:
        err("%s: Level row %d Object %s != %s" % (where, row, r["Column5"], obj))
    if terr is not None and r["Column8"] != terr:
        err("%s: Level row %d territory %s != %s" % (where, row, r["Column8"], terr))
    if pos is not None and any(abs(round(r["Column%d" % i], 3) - pos[i]) > 0.002 for i in range(3)):
        err("%s: Level row %d position differs" % (where, row))


def speakers(sc):
    out = set()
    for s in sc["steps"]:
        if s["method"] == "Talk":
            x = s["args"][2]
            if isinstance(x, dict) and str(x.get("define", "")).startswith("TEXT_"):
                out.add(x["define"].split("_")[3])
        if s["method"] == "SystemTalk":
            out.add("SYSTEM")
    return sorted(out)


E25D = rd(ROOT / "data/original-client/quests/definitions-e25d.json")["quests"]


def ref_entry(step_type):
    return next(x for x in E25D if "definitionError" not in x and any(st["type"] == step_type for st in x["steps"]))


def shape(d):
    """e25d plan() shape: every key an e25d entry has must be present here with the same JSON type class"""
    for ty in {st["type"] for st in d["steps"]} & {"enter-area", "use-emote", "talk", "report", "accept"}:
        ref = ref_entry(ty)
        for k, v in ref.items():
            if k == "gates":
                continue
            if k not in d:
                err("%d: top-level key %s missing (e25d shape, ref %d)" % (d["questId"], k, ref["questId"]))
            elif v is not None and d[k] is not None and type(v) is not type(d[k]):
                err("%d: key %s type %s != e25d %s" % (d["questId"], k, type(d[k]).__name__, type(v).__name__))
        rst = next(st for st in ref["steps"] if st["type"] == ty)
        for st in d["steps"]:
            if st["type"] != ty:
                continue
            for k in rst:
                if k not in st:
                    err("%d seq %d: step key %s missing (e25d ref %d)" % (d["questId"], st["seq"], k, ref["questId"]))
            for ar, rar in zip(st["areaRows"], rst.get("areaRows") or []):
                for r, rr in zip(ar["rows"], rar["rows"]):
                    if set(rr) - set(r):
                        err("%d seq %d: areaRows row keys %s missing" % (d["questId"], st["seq"], sorted(set(rr) - set(r))))
            for x in st["interactions"]:
                for rx_ in (rst.get("interactions") or [])[:1]:
                    miss = set(rx_) - set(x)
                    if miss:
                        err("%d seq %d: interaction keys %s missing" % (d["questId"], st["seq"], sorted(miss)))


n_inter = 0
for q in MSQ:
    p = DATA / ("%d.json" % q)
    if not p.exists():
        err("%d: definition file missing" % q)
        continue
    d = rd(p)
    story = rd(ROOT / ("data/story/scenes/%d.json" % q))
    rec = rd(ROOT / "work/quest-data/cache/records.json")[str(q)]
    D = story["defines"]
    S = {s["scene"]: s for s in story["scenes"]}
    qr = QUEST[q]
    if d["name"] != qr["Column0"]:
        err("%d: name %r != Quest sheet %r" % (q, d["name"], qr["Column0"]))
    if d["level"] != qr["Column1477"] or d["rewards"]["gil"] != qr["Column1389"] or d["requirements"]["previous"] != [qr["Column1462"]]:
        err("%d: level / gil / previous differ from the Quest sheet" % q)
    for it in d["rewards"]["items"]:
        if (it["itemId"], it["count"]) != (qr["Column1392"], qr["Column1418"]):
            err("%d: reward item differs from Quest sheet columns 1392/1418" % q)
    if d.get("e27", {}).get("registrable") is not False or d["e27"].get("status") != "closed":
        err("%d: must stay closed / not registrable" % q)
    for role in ("issuer", "receiver"):
        r = d[role]
        if r["name"] != ENPC[r["enpcBaseId"]]["Column0"]:
            err("%d %s: name %r != ENpcResident" % (q, role, r["name"]))
        check_level("%d %s" % (q, role), r["levelRow"], r["enpcBaseId"], r["territoryId"], r["position"])
    shape(d)
    chain = rd(ROOT / "data/story/msq/chain.json")["routes"]
    want = next((chain[k].index(q) for k in ("uldah", "gridania", "limsa") if q in chain[k]), None)
    if type(d["routeOrder"]) is not int or d["routeOrder"] != want:
        err("%d: routeOrder %r != plan() first-route index %r" % (q, d["routeOrder"], want))
    used = []
    for st in d["steps"]:
        w = "%d seq %d" % (q, st["seq"])
        if not any(s.get("seq") == st["seq"] for s in rec["steps"]):
            err("%s: seq not in records" % w)
        for t in st["targetEnpc"]:
            if t["name"] != ENPC[t["enpcBaseId"]]["Column0"]:
                err("%s target %d: name %r" % (w, t["enpcBaseId"], t["name"]))
            if t["levelRow"]:
                check_level(w, t["levelRow"], t["enpcBaseId"], t["territoryId"], t["position"])
            else:
                err("%s target %d: no placement" % (w, t["enpcBaseId"]))
        for t in st.get("presentEnpc", []):
            if t["name"] != ENPC[t["enpcBaseId"]]["Column0"]:
                err("%s present %d: name %r (keep empty names empty)" % (w, t["enpcBaseId"], t["name"]))
        for e in st["targetEobj"]:
            if e["name"] != EOBJ[e["eobjId"]]["Column0"]:
                err("%s eobj %d name" % (w, e["eobjId"]))
            check_level(w, e["levelRow"], e["eobjId"], e["territoryId"], e["position"])
        for ar in st["areaRows"]:
            for r in ar["rows"]:
                check_level(w + " area", r["levelId"], r["object"], r["territoryId"], r["position"])
        if st.get("emoteIds"):
            for em in st["emoteIds"]:
                if st["emoteNames"][str(em)] != EMOTE[em]["Column0"]:
                    err("%s emote %d name" % (w, em))
        if st.get("eventRange"):
            r = st["eventRange"]
            check_level(w + " range", r["levelRow"], r["object"], r["territoryId"], r["position"])
            if D["EVENTRANGE0"]["value"] != r["levelRow"]:
                err("%s: EVENTRANGE0 define != %d" % (w, r["levelRow"]))
        comp = [x for x in st["interactions"] if x["completesStep"]]
        if len(comp) != 1:
            err("%s: %d completing interactions (want 1)" % (w, len(comp)))
        for x in st["interactions"]:
            n_inter += 1
            dn = x["actorDefine"]
            if dn not in D:
                err("%s: define %s not in the script" % (w, dn))
                continue
            v = D[dn]["value"]
            if dn.startswith("TERRITORYTYPE"):
                if x.get("territoryTypeId") != v or x["actorId"] is not None:
                    err("%s: territory define %s" % (w, dn))
            elif x["actorId"] != v:
                err("%s: %s actorId %s != define value %s" % (w, dn, x["actorId"], v))
            elif dn.startswith("EOBJECT"):
                if x["actorName"] != EOBJ[v]["Column0"]:
                    err("%s: eobj name" % w)
            elif v != 5010000 and x["actorName"] != ENPC[v]["Column0"]:
                err("%s: %s name %r != ENpcResident %r" % (w, dn, x["actorName"], ENPC[v]["Column0"]))
            for pp in x["playPlan"]:
                if pp["scene"] not in S:
                    err("%s: scene %d not in the script" % (w, pp["scene"]))
                used.append(pp["scene"])
            if x["headScene"] != x["playPlan"][0]["scene"]:
                err("%s: headScene != first playPlan scene" % w)
            got = sorted({k for pp in x["playPlan"] for k in speakers(S[pp["scene"]])})
            if got != x["speakers"]:
                err("%s %s: speakers %s != script %s" % (w, dn, x["speakers"], got))
            for b in x["e27"]["basis"]:
                if "speaker key" in b:
                    k = b.split("speaker key ")[1].split(" ")[0]
                    if k not in got:
                        err("%s %s: basis speaker %s absent from its scenes" % (w, dn, k))
                if "sapphire_quest_methods_all.jsonl:" in b:
                    path, ln = b.rsplit(":", 1)
                    path = path.split(": ")[-1]
                    lines = (ROOT / path).read_text("utf-8").splitlines()
                    if not ln.isdigit() or str(q) not in lines[int(ln) - 1]:
                        err("%s: reference line %s does not name quest %d" % (w, ln, q))
            if x["handsOverItems"]:
                for ti in x["tradeItems"]:
                    if ti["name"] != EVITEM[ti["eventItemId"]]["Column0"]:
                        err("%s: trade item name" % w)
    if sorted(used) != sorted(S):
        err("%d: scenes used %s != script scenes %s (each scene exactly once)" % (q, sorted(used), sorted(S)))
    if set(d["capabilities"]) <= SERVED:
        INFO.append("%d: all capabilities served" % q)

# re-examination file
rx = rd(DATA / "reexamine-34.json")
v2 = {x["id"]: x for x in rd(ROOT / "work/e27/lanes/arr-quest-status-v2.json")["quests"]}
PINNED = [65583, 65592, 65610, 65612, 65628, 65662, 65684, 65800, 65801, 65854, 65855, 65886, 65887, 65889, 65975, 65992, 66053, 66098, 66102, 66103,
          66280, 66282, 66585, 66587, 66601, 66611, 66613, 66614, 66617, 66627, 66629, 66894, 70058, 70127]   # v2 missing-data set of 2026-12-12
if sorted(e["questId"] for e in rx["quests"]) != PINNED:
    err("reexamine: quest set differs from the pinned 34")
nk = 0
for e in rx["quests"]:
    if e["name"] != v2[e["questId"]]["name"]:
        err("reexamine %d: name" % e["questId"])
    for f in e["findings"]:
        if f["kind"] != "kill-name":
            continue
        for r in f["rows"]:
            nk += 1
            check_level("reexamine %d kill" % e["questId"], r["levelRow"], r["bnpcBaseId"], r["territoryId"], r["position"])
            if LEVEL[r["levelRow"]]["Column9"] != 9:
                err("reexamine %d: Level row %d is not Type 9" % (e["questId"], r["levelRow"]))
            if r["result"] == "RESOLVED-INFERRED" and r["name"] != BNAME[r["bnpcNameId"]]["Column0"]:
                err("reexamine %d: BNpcName %d text %r != sheet %r" % (e["questId"], r["bnpcNameId"], r["name"], BNAME[r["bnpcNameId"]]["Column0"]))
# kill-name definitions (definitions-e25d copies with names bound per Level row)
nkd = 0
for p in sorted(DATA.glob("*.json")):
    if not p.stem.isdigit() or int(p.stem) in MSQ:
        continue
    d = rd(p)
    if d.get("e27", {}).get("registrable") is not False:
        err("%s: must stay closed" % p.name)
    for st in d["steps"]:
        for k in st["kills"]:
            if not str(k.get("nameEvidence", "")).startswith("INFERRED (e27 blk-msq-missing"):
                continue
            nkd += 1
            row = k["eventEnemy"]["levelRow"]
            check_level("%s seq %d kill" % (p.name, st["seq"]), row, k["bnpcBaseId"], k["eventEnemy"]["placement"]["territoryId"], k["eventEnemy"]["placement"]["position"])
            if LEVEL[row]["Column9"] != 9:
                err("%s: Level row %d not Type 9" % (p.name, row))
            if k["name"] != BNAME[k["bnpcNameId"]]["Column0"]:
                err("%s seq %d: BNpcName %d %r != sheet %r" % (p.name, st["seq"], k["bnpcNameId"], k["name"], BNAME[k["bnpcNameId"]]["Column0"]))
            ok = [r for e in rx["quests"] if e["questId"] == d["questId"] for f in e["findings"] if f["kind"] == "kill-name" for r in f["rows"]
                  if r["levelRow"] == row and r.get("bnpcNameId") == k["bnpcNameId"]]
            if not ok:
                err("%s seq %d: kill row %d / name %d not backed by reexamine-34.json evidence" % (p.name, st["seq"], row, k["bnpcNameId"]))
INFO.append("kill-name bindings checked in definition files: %d" % nkd)
reg = rd(DATA / "register.json")
if reg.get("enabled") is not False or reg.get("register"):
    err("register must be inert (enabled false, register [])")
print(json.dumps(dict(definitions=len(MSQ), interactions=n_inter, reexamined=len(rx["quests"]), killRows=nk, errors=ERR, info=INFO), ensure_ascii=False, indent=1))
sys.exit(1 if ERR else 0)
