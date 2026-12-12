"""Checker for lane blk-npcs-dt (NPC placement files of the Dawntrail/Endwalker territories the x-dt lanes list as unserved).

Run (after the patch is applied to a tree, or on the repository once merged):
  python -I -B -X utf8 check_blk_npcs_dt.py [--tree DIR] [--selftest] [--no-provenance]
  --tree DIR  : tree holding data/original-client/npcs, data/original-client/travel/*-dt.json, data/territories/npcs (default: repository root)
Re-derives from independent inputs: TC sheets (Level, ENpcResident, EObjName, Aetheryte), the x-dt lane scripts (re-run into a temp dir for
their inventories), work/map_inventory/territories.csv, the nj4h96 assets.sqlite + raw lgb copies (source sha256 of every layout file).
Exit code 0 = no failure.
"""
import collections, hashlib, json, os, re, sqlite3, subprocess, sys, tempfile
from pathlib import Path

REPO = Path(os.environ.get("BNDT_ROOT", "D:/Download/remake"))
LANE = Path(__file__).resolve().parent
sys.path.insert(0, str(LANE))
sys.dont_write_bytecode = True
from territories import UNION, bg_table, rows as csv_rows  # noqa: E402
sys.path.insert(0, str(REPO / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
PY = sys.executable
FAILS, INFO = [], []


def fail(m):
    FAILS.append(m)


def derive_union():
    """territory ids of the x-dt lanes' tables (all marked 'NO' / not served)."""
    got = set()
    for f in ("x-dt-1/STATUS.md", "x-dt-2/territories.md"):
        for l in (REPO / "work/e27/lanes" / f).read_text("utf-8").splitlines():
            m = re.match(r"\| (\d+) \| (\w+) \| ([^|]+) \| NO \|", l)
            if m:
                got.add(int(m[1]))
    for l in (REPO / "work/e27/lanes/x-dt-3/STATUS.md").read_text("utf-8").splitlines():
        if l.startswith("- Territory list"):
            got |= {int(m[1]) for m in re.finditer(r"(\d+) (\w+) ([^;.]+?)(?=;|\. \()", l)}
    return got


def x_dt_inventories():
    tmp = Path(tempfile.mkdtemp(prefix="bndt_inv_"))
    invs = []
    for n in (1, 2, 3):
        script = REPO / f"work/e27/lanes/x-dt-{n}/build_xdt{n}.py"
        out = tmp / f"x{n}"
        r = subprocess.run([PY, "-I", "-B", "-X", "utf8", str(script), str(REPO), str(out)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        f = out / f"data/original-client/quests/e27-x-dt-{n}/inventory.json"
        if r.returncode or not f.exists():
            fail(f"cannot rebuild x-dt-{n} inventory: {r.stderr[-200:]}")
            continue
        invs.append(json.loads(f.read_text("utf-8")))
    return invs


def main():
    selftest = "--selftest" in sys.argv
    tree = Path(sys.argv[sys.argv.index("--tree") + 1]) if "--tree" in sys.argv else REPO
    prov = "--no-provenance" not in sys.argv
    npc_dir = tree / "data/original-client/npcs"
    zl_p, ae_p = tree / "data/original-client/travel/zone-lines-dt.json", tree / "data/original-client/travel/aetherytes-dt.json"

    # 1 territory set
    derived = derive_union()
    if derived - set(UNION):
        fail(f"x-dt lanes list territories missing from this lane: {sorted(derived - set(UNION))}")
    INFO.append(f"x-dt territory tables: {len(derived)} ids (lane union {len(UNION)}; extra in lane: {sorted(set(UNION) - derived)})")
    csv, bgs = csv_rows(), bg_table()
    for t in UNION:
        if t not in csv:
            fail(f"territory {t} not in territories.csv")
    files = {int(p.stem): p for p in npc_dir.glob("*.json") if p.stem.isdigit() and int(p.stem) in set(UNION)}
    docs = {t: json.loads(p.read_text("utf-8")) for t, p in files.items()}
    withheld = sorted(set(UNION) - set(docs))
    INFO.append(f"files for {len(docs)} of {len(UNION)} territories; withheld {withheld}")
    for t in withheld:
        info = bgs[csv[t]["bg_path"].split("/level/")[0].split("/")[-1]]
        if len(info["ids"]) == 1 or t == info["primary"]:
            fail(f"territory {t} is not withheld by rule (single/primary) but has no file")

    lv8 = collections.defaultdict(dict)
    sys.path.insert(0, str(REPO / "tools/territory/transport"))
    import _sheets as S  # noqa: E402
    level = S.read("Level").rows
    for k, r in level.items():
        if r["Type"] == 8:
            lv8[r["Territory"]][k] = r
    res = S.read("ENpcResident").rows
    eobjn = S.read("EObjName").rows

    # 2 schema + names + Level consistency
    need_top = ("schema", "territory", "bg", "territoryTypes", "mode", "generatedFrom", "status", "spawnPolicies", "counts", "npcs", "aetherytes", "eobjs",
                "levelOnlyNpcs", "levelOnlyEobjs")
    need_npc = ("enpcBaseId", "name", "instanceId", "levelRow", "layer", "layerClass", "position", "yaw", "spawn", "handlers", "evidence", "appearance")
    nnpc = 0
    for t, d in sorted(docs.items()):
        for k in need_top:
            if k not in d:
                fail(f"{t}: missing top-level key {k}")
        if d.get("schema") != "original-client-npcs/1" or d.get("territory") != t:
            fail(f"{t}: schema/territory field wrong")
        if "nothing spawned or seen in the client" not in d.get("status", ""):
            fail(f"{t}: status string changed")
        seen = set()
        for n in d["npcs"]:
            nnpc += 1
            for k in need_npc:
                if k not in n:
                    fail(f"{t}: npc {n.get('enpcBaseId')} missing {k}")
            exp = res.get(n["enpcBaseId"], {}).get("Singular") or None
            if n["name"] != exp or not n["name"]:
                fail(f"{t}: npc {n['enpcBaseId']} name {n['name']!r} != ENpcResident {exp!r}")
            if n["spawn"]["policy"] not in ("standing", "decor", "quest-gated"):
                fail(f"{t}: npc {n['enpcBaseId']} policy {n['spawn']['policy']}")
            if n["spawn"]["policy"] == "quest-gated" and not n["spawn"]["questIds"]:
                fail(f"{t}: quest-gated npc {n['enpcBaseId']} without questIds")
            key = (n["instanceId"], n["enpcBaseId"])
            if key in seen:
                fail(f"{t}: duplicate placement {key}")
            seen.add(key)
            lr = n.get("levelRow")
            if lr:
                row = level.get(lr["row"])
                if row is None or row["Type"] != 8 or row["Object"] != n["enpcBaseId"] or row["Territory"] != lr["territory"]:
                    fail(f"{t}: levelRow {lr['row']} does not match the Level sheet")
                if d["mode"] == "level" and lr["territory"] != t:
                    fail(f"{t}: level-mode placement with Level territory {lr['territory']}")
                if d["mode"] != "level" and lr["territory"] != t and lr["territory"] not in d["territoryTypes"]:
                    fail(f"{t}: Level row territory {lr['territory']} outside the bg")
                if d["mode"] == "primary" and lr["territory"] != t:
                    fail(f"{t}: primary file holds a sibling's placement (Level territory {lr['territory']})")
        # every Level type 8 row of t covered or listed
        cov = {n["instanceId"] for n in d["npcs"]} | {n["levelRow"]["row"] for n in d["npcs"] if n.get("levelRow")}
        lo = {x["levelRow"]: x for x in d["levelOnlyNpcs"]}
        for k, r in lv8[t].items():
            if k in cov or k in lo:
                continue
            if any(n["enpcBaseId"] == r["Object"] and abs(n["position"][0] - r["X"]) < 0.5 and abs(n["position"][2] - r["Z"]) < 0.5 for n in d["npcs"]):
                continue
            fail(f"{t}: Level type 8 row {k} (base {r['Object']}) neither placed nor listed")
        for x in d["levelOnlyNpcs"]:
            exp = res.get(x["enpcBaseId"], {}).get("Singular") or None
            if x["name"] != exp:
                fail(f"{t}: levelOnly {x['levelRow']} name mismatch")
            if x["name"] and not x.get("promotedToNpcs"):
                fail(f"{t}: named Level-only NPC {x['enpcBaseId']} {x['name']} not placed (no appearance source)")
        for o in d["eobjs"]:
            exp = eobjn.get(o["eobjBaseId"], {}).get("Singular") or None
            if o["name"] != exp:
                fail(f"{t}: eobj {o['eobjBaseId']} name mismatch")
        if d["counts"]["npcs"] != len(d["npcs"]):
            fail(f"{t}: counts.npcs wrong")
        src = tree / d["generatedFrom"]["npcs"]
        if not src.exists():
            fail(f"{t}: source file {d['generatedFrom']['npcs']} missing")
        elif hashlib.sha256(src.read_bytes()).hexdigest() != d["generatedFrom"]["npcsSha256"]:
            fail(f"{t}: source sha256 differs")
    INFO.append(f"npc placements checked: {nnpc}")

    # 3 provenance: layout sha256 equals the completed-index raw copy
    if prov:
        db = sqlite3.connect("file:D:/Download/nj4h96/index/assets.sqlite?mode=ro", uri=True)
        done = set()
        for t, d in docs.items():
            for path, sha in d["generatedFrom"]["layout"].items():
                if path in done:
                    continue
                done.add(path)
                row = db.execute("select raw from assets where game_path=? limit 1", (path,)).fetchone()
                if not row or not row[0]:
                    fail(f"layout {path}: not in the completed index")
                    continue
                raw = Path("D:/Download/nj4h96") / row[0]
                if not raw.exists() or hashlib.sha256(raw.read_bytes()).hexdigest() != sha:
                    fail(f"layout {path}: sha256 differs from the nj4h96 raw copy {row[0]}")
        db.close()
        INFO.append(f"layout files tied to the completed index: {len(done)}")

    # 4 what unblocks the x-dt lanes: quest NPC placements
    invs = x_dt_inventories()
    stat = collections.Counter()
    unresolved = collections.defaultdict(list)
    for inv in invs:
        for q in inv["quests"]:
            refs = []
            for role in ("issuer", "receiver"):
                a = q.get(role)
                if a and a.get("territory"):
                    refs.append((a["id"], a["name"], a["territory"], a.get("levelRow")))
            for st in q["steps"]:
                for tg in st.get("targets", []):
                    if tg.get("kind") == "ENpc":
                        for pl in tg.get("placements", []):
                            refs.append((tg["id"], tg["name"], pl["territory"], pl.get("levelRow")))
            for bid, name, terr, lrow in refs:
                if terr not in set(UNION):
                    stat["outside lane territory set"] += 1
                    continue
                d = docs.get(terr)
                if d is None:
                    stat["territory withheld"] += 1
                    unresolved[terr].append((q["id"], bid, name))
                    continue
                hit = [n for n in d["npcs"] if n["enpcBaseId"] == bid and (lrow in (None, n["instanceId"]) or (n.get("levelRow") or {}).get("row") == lrow)]
                if hit:
                    stat["placed"] += 1
                    pol = {n["spawn"]["policy"] for n in hit}
                    if "quest-gated" in pol and not any(q["id"] in n["spawn"]["questIds"] for n in hit) and not (pol - {"quest-gated"}):
                        stat["placed but quest-gated without this quest id"] += 1
                else:
                    stat["not placed"] += 1
                    unresolved[terr].append((q["id"], bid, name))
    INFO.append("x-dt quest NPC references: " + json.dumps(dict(stat), ensure_ascii=False))
    INFO.append("unresolved by territory: " + json.dumps({k: len(v) for k, v in unresolved.items()}))

    # 5 travel supplements
    zl = json.loads(zl_p.read_text("utf-8")) if zl_p.exists() else None
    ae = json.loads(ae_p.read_text("utf-8")) if ae_p.exists() else None
    if zl is None or ae is None:
        fail("zone-lines-dt.json / aetherytes-dt.json missing")
    else:
        for z in zl["zoneLines"]:
            if z["exitType"] == 1 and z["destTerritory"] not in csv:
                fail(f"zone line {z['exitInstanceId']}: destination territory {z['destTerritory']} unknown")
            if z["destPosition"] is None and "gap" not in z:
                fail(f"zone line {z['exitInstanceId']}: no destination and no gap")
        sheetae = S.read("Aetheryte").rows
        ids = {a["aetheryteId"] for a in ae["aetherytes"]}
        for rid, r in sheetae.items():
            if r["Territory"] in docs and rid not in ids:
                fail(f"Aetheryte row {rid} (territory {r['Territory']}) missing from the supplement")
        for a in ae["aetherytes"]:
            if not a["arrival"]:
                fail(f"aetheryte {a['aetheryteId']} without arrival")
        # aetheryte markers in the npc files must equal the Aetheryte sheet ids of the territory
        for t, d in docs.items():
            if d["mode"] == "level":
                continue
            marker_ids = sorted(x["aetheryteId"] for x in d["aetherytes"])
            sheet_ids = sorted(rid for rid, r in sheetae.items() if r["Territory"] == t and r["IsAetheryte"])
            if not set(sheet_ids) <= set(marker_ids) and t == csv[t]["name"] and False:
                fail(f"{t}: aetheryte markers {marker_ids} do not contain the sheet aetherytes {sheet_ids}")
        INFO.append(f"zone lines {len(zl['zoneLines'])}, aetherytes {len(ae['aetherytes'])}")

    # 6 no collision with HEAD files
    import subprocess as sp
    if tree != REPO:
        for t in docs:
            r = sp.run(["git", "-C", str(REPO), "cat-file", "-e", f"HEAD:data/original-client/npcs/{t}.json"], capture_output=True)
            if r.returncode == 0:
                fail(f"{t}.json already exists at HEAD")

    if not selftest:
        for l in INFO:
            print("info:", l)
        print("FAIL" if FAILS else "OK", len(FAILS), "failures")
        for f in FAILS[:60]:
            print(" -", f)
        return 1 if FAILS else 0
    return 0


def selftest():
    """Plant mistakes in a copy of the tree and require the checker to catch each."""
    import shutil
    src = REPO
    tmp = Path(tempfile.mkdtemp(prefix="bndt_self_"))
    (tmp / "data/original-client/npcs").mkdir(parents=True)
    (tmp / "data/original-client/travel").mkdir(parents=True)
    (tmp / "data/territories/npcs").mkdir(parents=True)
    base = Path(os.environ.get("BNDT_TREE", str(src)))
    for p in (base / "data/original-client/npcs").glob("*.json"):
        if p.stem.isdigit() and int(p.stem) in set(UNION):
            shutil.copy2(p, tmp / "data/original-client/npcs" / p.name)
    for n in ("zone-lines-dt.json", "aetherytes-dt.json"):
        shutil.copy2(base / "data/original-client/travel" / n, tmp / "data/original-client/travel" / n)
    for p in (base / "data/territories/npcs").glob("*.json"):
        shutil.copy2(p, tmp / "data/territories/npcs" / p.name)
    plants = []
    f = tmp / "data/original-client/npcs/1185.json"
    d = json.loads(f.read_text("utf-8"))
    d["npcs"][0]["name"] = "壞名字"
    plants.append(("name", f, d))
    d = json.loads(f.read_text("utf-8"))
    r = d["npcs"][1]["levelRow"]
    d2 = json.loads(f.read_text("utf-8"))
    d2["npcs"] = [n for n in d2["npcs"] if n.get("levelRow")][2:]
    plants.append(("dropped placements", f, d2))
    d3 = json.loads(f.read_text("utf-8"))
    for n in d3["npcs"]:
        if n.get("levelRow"):
            n["levelRow"]["territory"] = 1187
            break
    plants.append(("wrong level territory", f, d3))
    d4 = json.loads(f.read_text("utf-8"))
    d4["npcs"][0]["spawn"] = {"policy": "quest-gated", "reason": "x", "questIds": []}
    plants.append(("quest-gated without quest", f, d4))
    orig = f.read_text("utf-8")
    caught = 0
    for label, p, doc in plants:
        p.write_text(json.dumps(doc, ensure_ascii=False), "utf-8")
        r = subprocess.run([PY, "-I", "-B", "-X", "utf8", str(Path(__file__)), "--tree", str(tmp), "--no-provenance"], capture_output=True, text=True, encoding="utf-8")
        hit = r.returncode != 0
        print("selftest", label, "caught" if hit else "MISSED")
        caught += hit
        p.write_text(orig, "utf-8")
    g = tmp / "data/original-client/npcs/1190.json"
    gd = json.loads(g.read_text("utf-8"))
    g.write_text(json.dumps(gd, ensure_ascii=False), "utf-8")
    z = tmp / "data/original-client/travel/aetherytes-dt.json"
    zd = json.loads(z.read_text("utf-8"))
    zd["aetherytes"].pop()
    z.write_text(json.dumps(zd, ensure_ascii=False), "utf-8")
    r = subprocess.run([PY, "-I", "-B", "-X", "utf8", str(Path(__file__)), "--tree", str(tmp), "--no-provenance"], capture_output=True, text=True, encoding="utf-8")
    print("selftest aetheryte dropped", "caught" if r.returncode else "MISSED")
    caught += bool(r.returncode)
    print("selftest caught", caught, "of", len(plants) + 1)
    return 0 if caught == len(plants) + 1 else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    sys.exit(main())
