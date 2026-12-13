"""Checker for lane blk-npcs-sb.  usage: check_blk_npcs_sb.py [--root <tree holding data/original-client>] [--repo <repo>] [--selftest]
Re-derives from the raw LGB (nj4h96 index) and the TC sheets; does not trust the generated files."""
import sys, json, glob, os, re, math, copy, sqlite3, importlib.util
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import sblayout as L

def arg(n, d):
    return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
REPO = Path(arg("--repo", Path(__file__).resolve().parents[3])).resolve(); ROOT = Path(arg("--root", str(REPO)))
UNION = [144, 292, 399, 403, 612, 613, 614, 620, 621, 622, 628, 634, 635, 639, 659, 665, 670, 671, 674, 679, 680, 681, 682, 683, 684, 685, 686, 687, 688,
         719, 727, 737, 738, 744, 757, 759, 769, 778, 786, 797, 829, 830, 1142, 1143, 1144, 1145, 1146, 1172, 1173, 1174]

def load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path)); m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(Path(path).parent)); spec.loader.exec_module(m); sys.path.pop(0); return m
TS = load_mod("ts_c", REPO / "tools/territory/transport/_sheets.py")
TS.SRC = REPO / "tools/territory/npcs/schemas_src"
import tempfile
TS.EXPANDED = Path(tempfile.mkdtemp(prefix="blk_npcs_sb_schemas_"))
TV = load_mod("tv_c", REPO / "tools/original-client/travel/_sheets.py")
TV.EXPANDED = TS.EXPANDED / "travel"
db = sqlite3.connect(L.SQLITE, uri=True)
TT = TV.read("TerritoryType", named=False).rows
AE = TV.read("Aetheryte").rows
_cache = {}
def raw(bgd):
    if bgd not in _cache:
        r = {}
        for f in ("planevent", "planmap", "planlive"):
            b, why = L.read_raw(db, "%s/%s.lgb" % (bgd, f))
            r[f] = L.parse(b) if b else None
        _cache[bgd] = r
    return _cache[bgd]
def instances(bgd):
    out = {}
    for f, layers in raw(bgd).items():
        for l in layers or []:
            for i in l["instances"]:
                out[i["id"]] = (f, l, i)
    return out
_res = {}
def resident(ids):
    need = set(ids) - set(_res)
    if need:
        _res.update(TS.read("ENpcResident", need).rows)
    return _res

def check(root, quiet=False):
    errs = []
    def E(m): errs.append(m)
    npc_dir = Path(root) / "data/original-client/npcs"
    rep = json.load(open(npc_dir.parent / "npcs-sb-report.json", encoding="utf8"))
    docs = {}
    for t in UNION:
        p = npc_dir / ("%d.json" % t)
        if not p.exists():
            E("missing npcs/%d.json" % t); continue
        docs[t] = json.load(open(p, encoding="utf8"))
    stat = collections_counter()
    for t, d in docs.items():
        if d.get("schema") != "original-client-npcs/1" or d.get("territory") != t:
            E("%d: schema/territory header" % t)
        bgd = "bg/" + TT[t]["Column1"].rsplit("/", 1)[0]
        ins = instances(bgd)
        bases = {n["enpcBaseId"] for n in d["npcs"]}
        res = resident(bases)
        c = d["counts"]
        if c["npcs"] != len(d["npcs"]) or c["aetherytes"] != len(d["aetherytes"]) or c["eobjs"] != len(d["eobjs"]):
            E("%d: counts differ from lists" % t)
        for n in d["npcs"]:
            stat["npcs"] += 1
            r = res.get(n["enpcBaseId"])
            if r is None or r.get("Singular") != n["name"]:
                E("%d: base %s name %r != ENpcResident %r" % (t, n["enpcBaseId"], n["name"], r and r.get("Singular")))
            if n["spawn"]["policy"] not in ("standing", "decor", "quest-gated"):
                E("%d: policy %s" % (t, n["spawn"]["policy"]))
            if n["spawn"]["policy"] == "quest-gated" and not n["spawn"]["questIds"]:
                E("%d: quest-gated without questIds (%s)" % (t, n["enpcBaseId"]))
            if n["layerClass"] != "level-only":
                x = ins.get(n["instanceId"])
                if not x or x[2]["type"] != "EventNPC" or x[2]["baseId"] != n["enpcBaseId"]:
                    E("%d: instance %s is not an EventNPC of base %s in the raw layout" % (t, n["instanceId"], n["enpcBaseId"]))
                elif max(abs(a - b) for a, b in zip(x[2]["pos"], n["position"])) > 1e-3 or x[1]["name"] != n["layer"]:
                    E("%d: instance %s position/layer differs from the raw layout" % (t, n["instanceId"]))
                elif x[1]["layerSets"] != n["layerSets"]:
                    E("%d: instance %s layerSets differ from the raw LayerSetReferencedList" % (t, n["instanceId"]))
            else:
                lv = n["levelRow"]
                if lv is None or lv["territory"] != t:
                    E("%d: level-only entry %s without a Level row of the territory" % (t, n["instanceId"]))
        for a in d["aetherytes"]:
            x = ins.get(a["instanceId"])
            if not x or x[2]["type"] != "Aetheryte" or x[2]["baseId"] != a["aetheryteId"] or a["aetheryteId"] not in AE:
                E("%d: aetheryte %s not in raw layout / Aetheryte sheet" % (t, a["aetheryteId"]))
        for o in d["eobjs"]:
            x = ins.get(o["instanceId"])
            if not x or x[2]["type"] != "EventObject" or x[2]["baseId"] != o["eobjBaseId"]:
                E("%d: eobj %s not in raw layout" % (t, o["instanceId"]))
    # zone lines
    z = json.load(open(Path(root) / "data/original-client/travel/zone-lines-sb.json", encoding="utf8"))
    if z["counts"]["zoneLines"] != len(z["zoneLines"]) or z["counts"]["withDestination"] != sum(1 for r in z["zoneLines"] if r["destPosition"]):
        E("zone-lines counts")
    for r in z["zoneLines"]:
        stat["zonelines"] += 1
        bgd = "bg/" + TT[r["territory"]]["Column1"].rsplit("/", 1)[0]
        x = instances(bgd).get(r["exitInstanceId"])
        if not x or x[2]["type"] != "ExitRange":
            E("zone line %s not an ExitRange in the raw layout" % r["exitInstanceId"]); continue
        e = x[2]["exit"]
        if e["territory"] != r["destTerritory"] or e["dest"] != r["destInstanceId"] or e["ret"] != r["returnInstanceId"]:
            E("zone line %s destination differs from the raw ExitRange" % r["exitInstanceId"])
        if r["destPosition"]:
            dd = instances("bg/" + TT[r["destTerritory"] or r["territory"]]["Column1"].rsplit("/", 1)[0]).get(r["destInstanceId"])
            if not dd or dd[2]["type"] != "PopRange" or max(abs(a - b) for a, b in zip(dd[2]["pos"], r["destPosition"])) > 1e-2:
                E("zone line %s destPosition differs from the raw PopRange" % r["exitInstanceId"])
    a = json.load(open(Path(root) / "data/original-client/travel/aetherytes-sb.json", encoding="utf8"))
    for r in a["aetherytes"]:
        stat["aetheryteRows"] += 1
        s = AE.get(r["aetheryteId"])
        if not s or s["Territory"] != r["territory"] or r["name"] != (TV.read("PlaceName", {s["PlaceName"]}).rows.get(s["PlaceName"], {}).get("Name") or r["name"]):
            E("aetheryte row %s differs from the sheet" % r["aetheryteId"])
    # the territory list is the union of the four x-sb lanes' lists
    txt = ""
    for i in (1, 2, 3, 4):
        p = REPO / ("work/e27/lanes/x-sb-%d/STATUS.md" % i)
        if p.exists():
            txt += p.read_text("utf-8")
    if txt:
        for t in UNION:
            if not re.search(r"(?<!\d)%d(?!\d)" % t, txt):
                E("territory %d is not mentioned by any x-sb STATUS" % t)
    # loadable by the front
    try:
        sys.path.insert(0, str(REPO / "work/original-client-run"))
        import event_flow as EF
        for t, d in docs.items():
            tb = EF.NpcTable(d)
            if len(tb.npcs) != len(d["npcs"]):
                E("%d: NpcTable" % t)
    except Exception as ex:  # noqa: BLE001
        E("event_flow.NpcTable import/load failed: %s" % ex)
    # layout gaps are reported, not hidden
    for sh, b in rep["bgs"].items():
        for f, why in b["layoutFiles"].items():
            if why != "ok" and f == "planevent" and b["eventNpcMarkers"] != 0:
                E("%s: planevent unavailable but markers counted" % sh)
    if not quiet:
        print("checked", dict(stat), "errors", len(errs))
        for e in errs[:30]:
            print("  FAIL", e)
    return errs

def collections_counter():
    import collections
    return collections.Counter()

def selftest():
    import tempfile, shutil
    tmp = Path(tempfile.mkdtemp(prefix="blk_npcs_sb_selftest_"))
    src = Path(ROOT) / "data/original-client"
    target = tmp / "data/original-client/npcs"
    target.mkdir(parents=True)
    for t in UNION:
        shutil.copyfile(src / "npcs" / f"{t}.json", target / f"{t}.json")
    (tmp / "data/original-client/travel").mkdir(parents=True)
    for f in ("zone-lines-sb.json", "aetherytes-sb.json"):
        shutil.copyfile(src / "travel" / f, tmp / "data/original-client/travel" / f)
    shutil.copyfile(src / "npcs-sb-report.json", tmp / "data/original-client/npcs-sb-report.json")
    base = check(tmp, quiet=True)
    assert not base, "clean tree has errors: %s" % base[:3]
    muts = []
    def mut(name, fn, path):
        p = tmp / path; d = json.load(open(p, encoding="utf8")); fn(d); json.dump(d, open(p, "w", encoding="utf8"), ensure_ascii=False)
        e = check(tmp, quiet=True); muts.append((name, bool(e)))
        d2 = json.load(open(src / path.replace("data/original-client/", ""), encoding="utf8")) if False else None
        shutil.copyfile(Path(ROOT) / path, p)
    N = "data/original-client/npcs/612.json"
    mut("npc name", lambda d: d["npcs"][0].__setitem__("name", "X"), N)
    mut("npc position", lambda d: d["npcs"][0].__setitem__("position", [0, 0, 0]), N)
    mut("npc base id", lambda d: d["npcs"][0].__setitem__("enpcBaseId", 1), N)
    mut("npc layerSets", lambda d: d["npcs"][0].__setitem__("layerSets", [999999]), N)
    mut("gated without quests", lambda d: next(n for n in d["npcs"] if n["spawn"]["policy"] == "quest-gated")["spawn"].__setitem__("questIds", []), N)
    mut("count", lambda d: d["counts"].__setitem__("npcs", 1), N)
    Z = "data/original-client/travel/zone-lines-sb.json"
    mut("zone dest", lambda d: d["zoneLines"][0].__setitem__("destTerritory", 1), Z)
    mut("zone dest pos", lambda d: d["zoneLines"][0].__setitem__("destPosition", [1, 2, 3]), Z)
    mut("aetheryte territory", lambda d: d["aetherytes"][0].__setitem__("territory", 1), "data/original-client/travel/aetherytes-sb.json")
    mut("aetheryte in npc file", lambda d: d["aetherytes"][0].__setitem__("aetheryteId", 5), N)
    ok = all(x[1] for x in muts)
    print("selftest: clean tree 0 errors; planted mistakes caught:", muts)
    return ok

if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if selftest() else 1)
    sys.exit(1 if check(ROOT) else 0)
