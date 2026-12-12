"""Checker of lane blk-npcs-ew.  Re-derives every placement from the completed nj4h96 index (assets.sqlite `scenes` -> scenes/lgb JSON) and the TC sheets;
nothing is read from the lane's scratch work dir.
Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/e27/lanes/blk-npcs-ew/check_blk_npcs_ew.py [--root DIR] [--selftest]
 --root DIR  tree that holds data/original-client/npcs/<T>.json and data/original-client/travel/{zone-lines-ew,aetherytes-ew}.json
             (default: <lane>/stage, the tree of the patch)
 --selftest  plants 14 mistakes into in-memory copies and requires every one to be reported
"""
import sys, json, copy, math, sqlite3, tempfile, collections
from pathlib import Path

ROOT = Path("D:/Download/remake")
LANE = Path(__file__).resolve().parent
args = sys.argv[1:]
STAGE = Path(args[args.index("--root") + 1]) if "--root" in args else LANE / "stage"
SQL = "file:D:/Download/nj4h96/index/assets.sqlite?mode=ro"
NJ = Path("D:/Download/nj4h96")
sys.path.insert(0, str(ROOT / "tools/job_audit"))
import local_excel as LE  # noqa: E402
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
TMP = Path(tempfile.mkdtemp(prefix="blkchk_"))
sys.path.insert(0, str(ROOT / "tools/territory/transport"))
import _sheets as S  # noqa: E402
S.SRC = ROOT / "tools/territory/npcs/schemas_src"
S.EXPANDED = TMP / "exp"

# the territories the x-ew-1..4 lanes list as having no NPC data (union, 65 ids; see STATUS.md section 1)
WANTED = [621, 635, 737, 813, 815, 817, 819, 820, 844, 952, 956, 957, 958, 959, 960, 961, 962, 963, 969, 970, 973, 974, 978, 987, 992, 995,
          997, 1010, 1011, 1012, 1013, 1014, 1024, 1026, 1027, 1028, 1029, 1030, 1031, 1050, 1056, 1057, 1070, 1071, 1077, 1078, 1089,
          1091, 1092, 1095, 1097, 1119, 1120, 1125, 1126, 1140, 1159, 1160, 1161, 1162, 1164, 1168, 1177, 1181, 1184]

_db = sqlite3.connect(SQL, uri=True)
_scene_cache = {}
_tt = LE.read_sheet(EXD, "TerritoryType", None).rows


def layout(folder):
    """id -> list of (type, baseId, pos, layerName, lgbFile, rot) over every scenes row directly under <folder>/ (bg, planevent, planmap, planlive, ...)."""
    if folder not in _scene_cache:
        out = collections.defaultdict(list)
        for gp, js in _db.execute("select game_path,json from scenes where game_path like ? and game_path not like ?", (folder + "%", folder + "%/%")):
            d = json.load(open(NJ / js, encoding="utf8"))
            for g in d["groups"]:
                for l in g["layers"]:
                    for i in l["instances"]:
                        out[i["id"]].append((i["type"], i.get("baseId"), i["pos"], l["name"], gp.rsplit("/", 1)[1], i.get("rot")))
        _scene_cache[folder] = out
    return _scene_cache[folder]


def folder_of(T):
    return "bg/" + _tt[T]["Column1"].rsplit("/level/", 1)[0] + "/level/"


_sheet = {}


def sheet(name, ids=None):
    key = (name, None if ids is None else tuple(sorted(ids)))
    if key not in _sheet:
        _sheet[key] = S.read(name, set(ids) if ids is not None else None).rows
    return _sheet[key]


def near(a, b, tol=1e-3):
    return len(a) == len(b) and all(abs(x - y) <= tol for x, y in zip(a, b))


def check_npc_file(T, doc, errs):
    e = lambda m: errs.append("%d: %s" % (T, m))
    for k in ("schema", "territory", "bg", "territoryTypes", "counts", "npcs", "aetherytes", "eobjs", "spawnPolicies"):
        if k not in doc:
            e("missing key " + k)
            return
    if doc["schema"] != "original-client-npcs/1":
        e("schema")
    if doc["territory"] != T:
        e("territory field %r != file id" % doc["territory"])
    if T not in doc["territoryTypes"]:
        e("territory not in territoryTypes")
    bg = _tt[T]["Column1"].rsplit("/level/", 1)[0].rsplit("/", 1)[1]
    if doc["bg"] != bg:
        e("bg %r != TerritoryType bg folder %r" % (doc["bg"], bg))
    lay = layout(folder_of(T))
    lvl = S.read("Level").rows if "Level" not in _sheet else _sheet["Level"]
    _sheet["Level"] = lvl
    ids = {n["enpcBaseId"] for n in doc["npcs"]}
    names = {k: v["Singular"] for k, v in sheet("ENpcResident", ids).items()} if ids else {}
    seen = set()
    for n in doc["npcs"]:
        iid, b = n["instanceId"], n["enpcBaseId"]
        if iid in seen:
            e("duplicate instanceId %d" % iid)
        seen.add(iid)
        if not n.get("name") or names.get(b) != n["name"]:
            e("npc %d name %r != ENpcResident %r" % (iid, n.get("name"), names.get(b)))
        pol = n["spawn"]["policy"]
        if pol not in ("standing", "decor", "quest-gated"):
            e("npc %d policy %r must not be written" % (iid, pol))
        if (pol == "quest-gated") != bool(n["spawn"]["questIds"]):
            e("npc %d policy %s with questIds %s" % (iid, pol, n["spawn"]["questIds"]))
        if doc["mode"] == "level" and not (n.get("levelRow") and n["levelRow"].get("territory") == T):
            e("npc %d in a level-mode file without Level row Territory == %d" % (iid, T))
        if n["layerClass"] == "level-only":
            lr = lvl.get(iid)
            if not lr or lr["Type"] != 8 or lr["Object"] != b or lr["Territory"] != T or not near([lr["X"], lr["Y"], lr["Z"]], n["position"], 1e-3):
                e("level-only npc %d does not match Level sheet row (Type 8, Object, Territory, XYZ)" % iid)
            continue
        hit = [x for x in lay.get(iid, []) if x[0] == "EventNPC"]
        if not hit:
            e("npc instance %d not an EventNPC of the layout %s" % (iid, folder_of(T)))
            continue
        if hit[0][1] != b:
            e("npc %d baseId %d != layout %s" % (iid, b, hit[0][1]))
        if not near(hit[0][2], n["position"]):
            e("npc %d position %s != layout %s" % (iid, n["position"], hit[0][2]))
        if hit[0][3] != n["layer"]:
            e("npc %d layer %r != layout %r" % (iid, n["layer"], hit[0][3]))
    for a in doc["aetherytes"]:
        hit = [x for x in lay.get(a["instanceId"], []) if x[0] == "Aetheryte"]
        if not hit or hit[0][1] != a["aetheryteId"] or not near(hit[0][2], a["position"]):
            e("aetheryte instance %s not matching the layout (Aetheryte, baseId, pos)" % a["instanceId"])
    en = {k: v for k, v in sheet("EObjName", {o["eobjBaseId"] for o in doc["eobjs"]}).items()} if doc["eobjs"] else {}
    for o in doc["eobjs"]:
        hit = [x for x in lay.get(o["instanceId"], []) if x[0] == "EventObject"]
        if not hit or hit[0][1] != o["eobjBaseId"] or not near(hit[0][2], o["position"]):
            e("eobj instance %s not matching the layout (EventObject, baseId, pos)" % o["instanceId"])
        nm = en.get(o["eobjBaseId"], {})
        want = (nm.get("Singular") if "Singular" in nm else nm.get("Column0")) or None
        if o["name"] != want:
            e("eobj %s name %r != EObjName %r" % (o["instanceId"], o["name"], want))
    c = doc["counts"]
    if c["npcs"] != len(doc["npcs"]) or c["aetherytes"] != len(doc["aetherytes"]) or c["eobjs"] != len(doc["eobjs"]):
        e("counts do not match the lists")
    if doc["mode"] in ("single", "canonical") and c["sourceMarkers"] != sum(1 for v in lay.values() for x in v if x[0] == "EventNPC"):
        e("sourceMarkers %s != EventNPC instances of the layout" % c["sourceMarkers"])


def check_travel(zl, ae, errs):
    e = errs.append
    for z in zl["zoneLines"]:
        lay = layout(folder_of(z["territory"]))
        hit = [x for x in lay.get(z["exitInstanceId"], []) if x[0] == "ExitRange"]
        if not hit or not near(hit[0][2], z["position"]):
            e("zone line %s is not an ExitRange of the layout of %d" % (z["exitInstanceId"], z["territory"]))
        if z["destPosition"] is None:
            e("zone line %s has no destination position" % z["exitInstanceId"])
            continue
        dl = layout(folder_of(z["destTerritory"]))
        hp = [x for x in dl.get(z["destInstanceId"], []) if x[0] == "PopRange"]
        if not hp or not near(hp[0][2], z["destPosition"]):
            e("zone line %s destination PopRange %s not matching the layout of %d" % (z["exitInstanceId"], z["destInstanceId"], z["destTerritory"]))
    rows = S.read("Aetheryte").rows
    want = {k for k, r in rows.items() if r["Territory"] in WANTED}
    got = {a["aetheryteId"] for a in ae["aetherytes"]}
    if want != got:
        e("aetheryte supplement rows differ from the Aetheryte sheet: missing %s extra %s" % (sorted(want - got), sorted(got - want)))
    for a in ae["aetherytes"]:
        r = rows.get(a["aetheryteId"])
        if r and (a["territory"] != r["Territory"] or a["aethernetGroup"] != r["AethernetGroup"] or a["order"] != r["Order"]):
            e("aetheryte %d fields differ from the sheet" % a["aetheryteId"])
        if not a["arrival"]:
            e("aetheryte %d has no arrival" % a["aetheryteId"])


def load_all():
    npcs = {T: json.load(open(STAGE / ("data/original-client/npcs/%d.json" % T), encoding="utf8")) for T in WANTED}
    zl = json.load(open(STAGE / "data/original-client/travel/zone-lines-ew.json", encoding="utf8"))
    ae = json.load(open(STAGE / "data/original-client/travel/aetherytes-ew.json", encoding="utf8"))
    return npcs, zl, ae


def run(npcs, zl, ae, only=None):
    errs = []
    for T, d in npcs.items():
        if only is None or T in only:
            check_npc_file(T, d, errs)
    if only is None:
        check_travel(zl, ae, errs)
        for T in WANTED:
            if T not in npcs:
                errs.append("%d: no file" % T)
    return errs


def selftest(npcs, zl, ae):
    def plant(name, fn, only):
        n2, z2, a2 = copy.deepcopy(npcs), copy.deepcopy(zl), copy.deepcopy(ae)
        fn(n2, z2, a2)
        errs = run(n2, z2, a2, only)
        print(("caught " if errs else "MISSED ") + name, "(%d)" % len(errs))
        return bool(errs)
    P = lambda T: (lambda n, z, a: n[T]["npcs"])
    ok = [
        plant("wrong name", lambda n, z, a: n[962]["npcs"][0].__setitem__("name", "ZZZ"), {962}),
        plant("shifted position", lambda n, z, a: n[962]["npcs"][1]["position"].__setitem__(0, n[962]["npcs"][1]["position"][0] + 5), {962}),
        plant("wrong baseId", lambda n, z, a: n[963]["npcs"][2].__setitem__("enpcBaseId", 1000001), {963}),
        plant("instance not in layout", lambda n, z, a: n[957]["npcs"][3].__setitem__("instanceId", 1), {957}),
        plant("territory field", lambda n, z, a: n[958].__setitem__("territory", 959), {958}),
        plant("quest-gated without quest ids", lambda n, z, a: next(x for x in n[962]["npcs"] if x["spawn"]["policy"] == "quest-gated")["spawn"].__setitem__("questIds", []), {962}),
        plant("level-mode npc of another territory", lambda n, z, a: n[1089]["npcs"][0]["levelRow"].__setitem__("territory", 962), {1089}),
        plant("skip policy written", lambda n, z, a: n[962]["npcs"][0]["spawn"].__setitem__("policy", "skip"), {962}),
        plant("aetheryte moved", lambda n, z, a: n[962]["aetherytes"][0]["position"].__setitem__(1, 99.0), {962}),
        plant("eobj base changed", lambda n, z, a: n[962]["eobjs"][0].__setitem__("eobjBaseId", 2000001), {962}),
        plant("zone line destination moved", lambda n, z, a: z["zoneLines"][0]["destPosition"].__setitem__(0, z["zoneLines"][0]["destPosition"][0] + 3), None),
        plant("aetheryte supplement row dropped", lambda n, z, a: a["aetherytes"].pop(), None),
        plant("territory file missing", lambda n, z, a: n.pop(1184), None),
        plant("counts wrong", lambda n, z, a: n[962]["counts"].__setitem__("npcs", 1), {962}),
    ]
    print("selftest:", sum(ok), "of", len(ok), "planted mistakes caught")
    return all(ok)


if __name__ == "__main__":
    npcs, zl, ae = load_all()
    errs = run(npcs, zl, ae)
    n_npc = sum(len(d["npcs"]) for d in npcs.values())
    print("files", len(npcs), "npcs", n_npc, "aetherytes", len(ae["aetherytes"]), "zoneLines", len(zl["zoneLines"]), "errors", len(errs))
    for m in errs[:40]:
        print("  ", m)
    ok = not errs
    if "--selftest" in args:
        ok = selftest(npcs, zl, ae) and ok
    sys.exit(0 if ok else 1)
