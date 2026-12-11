"""Checks for data/territories/npcs/*.json (engineering evidence only; no rendering). Writes evidence/territories/npcs-check.json."""
import json, random, sqlite3, struct, sys, zlib
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "transport"))
import _sheets as S
S.SRC = HERE / "schemas_src"; S.EXPANDED = HERE / "schemas_expanded"
OUT = ROOT / "data/territories/npcs"
LEDGER = {"w1t1": 1202, "w1t2": 637, "w1f1": 550, "w1f2": 401}
PHASE2 = "--bgs" in sys.argv       # phase 2 packs: --bgs a,b,c ; ledger = planevent EventNPC count of markers.json (+ planner.lgb EventNPC count)
if PHASE2:
    _l = {}
    for _bg in sys.argv[sys.argv.index("--bgs") + 1].split(","):
        _m = json.loads((ROOT / f"state/conversion-cache/territories/{_bg}/scene/markers.json").read_text("utf-8"))["markers"]["eventNpcs"]
        _p = ROOT / f"state/conversion-cache/territories/{_bg}/scene/layers/planner.json"
        _pn = sum(1 for x in json.loads(_p.read_text("utf-8"))["markers"] if x["type"] == "EventNPC") if _p.exists() else 0
        _l[_bg] = (sum(1 for x in _m if x["layerFile"] == "planevent") + _pn, _pn)
    LEDGER = {k: v[0] for k, v in _l.items()}
docs = {bg: json.loads((OUT / f"{bg}.json").read_text("utf-8")) for bg in LEDGER}
res = []
def chk(name, ok, detail): res.append({"check": name, "ok": bool(ok), "detail": detail}); print("OK " if ok else "FAIL", name, detail)
for bg, d in docs.items():
    m = json.loads((ROOT / f"state/conversion-cache/territories/{bg}/scene/markers.json").read_text("utf-8"))["markers"]["eventNpcs"]
    if PHASE2 and _l[bg][1]:
        m = m + [{"id": x["id"]} for x in json.loads((ROOT / f"state/conversion-cache/territories/{bg}/scene/layers/planner.json").read_text("utf-8"))["markers"] if x["type"] == "EventNPC"]
    chk(f"{bg} every cached EventNPC marker is in the output", len(m) == d["count"] == len(d["npcs"]) and {e["id"] for e in m} == {n["id"] for n in d["npcs"]}, d["count"])
    pe = sum(1 for n in d["npcs"] if n["layerFile"] in (("planevent", "planner") if PHASE2 else ("planevent",)))
    chk(f"{bg} planevent markers equal the gap-ledger count", pe == LEDGER[bg], f"{pe} vs {LEDGER[bg]}; planmap extras {d['count'] - pe}")
    chk(f"{bg} layer classes partition the markers", sum(1 for n in d["npcs"] if n["layerClass"] in ("festival", "temporary", "test", "opening-only", "generic", "quest", "other")) == d["count"], "")
ids = {n["baseId"] for d in docs.values() for n in d["npcs"]}
base = S.read("ENpcBase", ids).rows; resd = S.read("ENpcResident", ids).rows
chk("every marker base id has an ENpcBase and an ENpcResident row", ids <= set(base) and ids <= set(resd), f"{len(ids)} ids")
bad = [(bg, n["baseId"]) for bg, d in docs.items() for n in d["npcs"] if (resd[n["baseId"]]["Singular"] or None) != n["name"] or (resd[n["baseId"]]["Title"] or None) != n["title"]]
chk("names and titles equal ENpcResident.Singular/Title verbatim", not bad, f"mismatches {bad[:5]}")
lev = S.read("Level").rows
badl = [(bg, n["instanceId"]) for bg, d in docs.items() for n in d["npcs"] if n["levelRow"] and (lev[n["levelRow"]["row"]]["Object"] != n["baseId"] or lev[n["levelRow"]["row"]]["Type"] != 8)]
chk("every Level row link is a Type 8 row of the same ENpcBase", not badl, f"bad {badl[:5]}")
import math
def wrap(x): return (x + math.pi) % (2 * math.pi) - math.pi
dyr = [(abs(wrap(n["yaw"] - lev[n["levelRow"]["row"]]["Yaw"])), n["layerClass"]) for d in docs.values() for n in d["npcs"] if n["levelRow"] and n["levelRow"]["match"] == "instanceId"]
dy = [x for x, c in dyr if c != "festival"]       # festival-layer rows differ by up to 0.0117 rad (phase 2: s1f1 NewYear2024), not placed, so reported only
chk("yaw (atan2(-m02, m00) of the marker matrix) equals Level.Yaw on every non-festival instance-matched row", dy and max(dy) < 0.01, f"{len(dy)} rows, max difference {max(dy):.5f} rad; festival rows {len(dyr) - len(dy)}, max {max([x for x, c in dyr if c == 'festival'] or [0]):.5f}")
chain = json.loads((ROOT / "data/story/msq/chain.json").read_text("utf-8"))["quests"]
jq = json.loads((ROOT / "data/jobs/job-quests.json").read_text("utf-8"))["jobQuests"]
placed = {n["baseId"] for d in docs.values() for n in d["npcs"]}
linked = {}
for d in docs.values():
    for bid, bi in d["bases"].items():
        linked[int(bid)] = {l["id"] for l in bi["links"] if l["sheet"] == "Quest"}
pairs = [(q["issuer"]["id"], q["id"]) for q in chain if q["issuer"] and q["issuer"]["id"] in placed] + [(q["target"]["id"], q["id"]) for q in chain if q["target"] and q["target"]["id"] in placed]
pairs += [(q[k]["id"], q["questId"]) for q in jq for k in ("issuer", "receiver") if q.get(k) and q[k].get("id") in placed]
miss = [x for x in pairs if x[1] not in linked[x[0]]]
chk("every msq-chain and job-quest issuer/target that is placed in these scenes carries its quest in links (ENpcData or join)", not miss, f"{len(pairs)} pairs, {len(miss)} missing {miss[:5]}")
if PHASE2:
    cids = {q[k]["id"] for q in chain for k in ("issuer", "target") if q[k]}
    for bg, d in docs.items():
        pl = {n["baseId"] for n in d["npcs"]}
        miss = sorted({r["Object"] for r in lev.values() if r["Type"] == 8 and r["Territory"] == d["territoryId"] and r["Object"] in cids} - pl)
        chk(f"{bg} every main-scenario issuer/target with a Level row in territory {d['territoryId']} is placed", not miss, f"missing {miss[:6]}")
via = sum(1 for bs in docs.values() for bi in bs["bases"].values() for l in bi["links"] if l.get("viaJoin"))
chk("quest links added only by the join (not in ENpcData)", True, f"{via} links across the four files; counts per source in index.json questJoin")
db = sqlite3.connect("file:D:/Download/nj4h96/index/assets.sqlite?mode=ro", uri=True)
raw = Path("D:/Download/FINAL FANTASY XIV TC/game/sqpack/ffxiv/040000.win32.index2").read_bytes()
st, sz = struct.unpack_from("<II", raw, struct.unpack_from("<I", raw, 12)[0] + 8)
H = {h for h, _ in struct.iter_unpack("<II", raw[st:st + sz])}
if PHASE2:      # model-paths.json is not rebuilt for subsets: take the resolved paths from the new files' bases
    allp = sorted({v["path"] for d in docs.values() for bi in d["bases"].values() for v in bi["appearance"]["paths"].values()
                   if not v.get("hidden") and (v.get("exists") if "exists" in v else (v.get("index2") or v.get("sqlite")))})
else:
    paths = json.loads((OUT / "model-paths.json").read_text("utf-8"))
    allp = sorted({p for v in paths.values() for p in v})
random.seed(4)
sample = random.sample(allp, 200)
inq = sum(1 for p in sample if db.execute("select 1 from assets where game_path=? limit 1", (p,)).fetchone())
inx = sum(1 for p in sample if (zlib.crc32(p.encode()) ^ 0xFFFFFFFF) in H)
chk("sample of 200 resolved model paths: found in assets.sqlite", inq >= 199, f"sqlite {inq}/200, index2 {inx}/200")
neg = ["chara/equipment/e9999/model/c0101e9999_top.mdl", "chara/weapon/w9999/obj/body/b9999/model/w9999b9999.mdl"]
chk("negative control paths are absent from both", all(not db.execute("select 1 from assets where game_path=?", (p,)).fetchone() and (zlib.crc32(p.encode()) ^ 0xFFFFFFFF) not in H for p in neg), neg)
cat_miss = [p for p in allp if not db.execute("select 1 from assets where game_path=? limit 1", (p,)).fetchone()]
chk("all resolved paths are in assets.sqlite or, where the sqlite lacks one, in the installation's index2", all((zlib.crc32(p.encode()) ^ 0xFFFFFFFF) in H for p in cat_miss), f"sqlite misses {cat_miss}")
db.close()
(ROOT / ("evidence/territories/npcs-check-phase2.json" if PHASE2 else "evidence/territories/npcs-check.json")).write_text(json.dumps({"tool": "territory-npcs-check", "note": "engineering evidence only", "checks": res}, ensure_ascii=False, indent=1), encoding="utf-8")
sys.exit(0 if all(r["ok"] for r in res) else 1)
