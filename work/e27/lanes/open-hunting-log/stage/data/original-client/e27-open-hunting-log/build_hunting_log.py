"""E27 open-hunting-log: build hunting-log.json from the installed TC sheets (read-only) and local repo data.

Inert data builder: nothing in src/ or the front reads its output until the integrator registers it.
Env: REPO_ROOT (default: three levels above this file), EXD_ROOT (default: the installed TC named_tables/exd).
Python: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 build_hunting_log.py
"""
import glob, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("REPO_ROOT") or HERE.parents[2])
EXD = Path(os.environ.get("EXD_ROOT") or "D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
sys.path.insert(0, str(REPO / "tools" / "job_audit"))
from local_excel import read_sheet  # noqa: E402

# ClassJob row id -> abbreviation for the nine battle classes that own a hunting log (ClassJob sheet Column1).
CLASSES = {1: "GLA", 2: "PGL", 3: "MRD", 4: "LNC", 5: "ARC", 6: "CNJ", 7: "THM", 26: "ACN", 29: "ROG"}
GC = {100: "GC-1", 200: "GC-2", 300: "GC-3"}   # MonsterNote id = n*10000+page for classes, n*10000 with n=100/200/300 -> 1000001.. etc.


def main():
    mn = read_sheet(EXD, "MonsterNote")
    mt = read_sheet(EXD, "MonsterNoteTarget")
    bn = read_sheet(EXD, "BNpcName")
    pn = read_sheet(EXD, "PlaceName")
    cj = read_sheet(EXD, "ClassJob")
    pg = read_sheet(EXD, "ParamGrow")
    name = lambda sheet, i: sheet.rows[i]["Column0"] if i in sheet.rows else ""

    # spawn coverage: which of our 17 spawn territories carry an ambient group with this BNpcName id
    cover = {}
    for f in sorted(glob.glob(str(REPO / "data/original-client/spawns/[0-9]*.json"))):
        d = json.load(open(f, encoding="utf8"))
        terr = d["territory"]["territoryType"]
        for g in d.get("ambient", []):
            nid = g.get("bnpcName", {}).get("id", {}).get("value")
            if nid:
                cover.setdefault(nid, {})[terr] = {"count": g.get("count"), "levelRange": g.get("levelRange", {}).get("value"),
                                                   "tier": g.get("bnpcBase", {}).get("tier")}

    targets = {}
    for tid, r in sorted(mt.rows.items()):
        if tid == 0:
            continue
        targets[tid] = {
            "monsterNoteTargetId": tid,
            "icon": r["Column0"],
            "bnpcNameId": r["Column1"],
            "bnpcNameTc": name(bn, r["Column1"]),
            "placeNames": [{"col": c, "id": r[f"Column{c}"], "tc": name(pn, r[f"Column{c}"])} for c in range(2, 8) if r[f"Column{c}"]],
            "column8": r["Column8"],
            "spawnTerritories": {str(k): v for k, v in sorted(cover.get(r["Column1"], {}).items())},
        }

    groups = {}
    for rid, r in sorted(mn.rows.items()):
        m = re.match(r"^(.*?)(\d+)$", r["Column0"])
        grp, page = m.group(1), int(m.group(2))
        owner = rid // 10000 if rid < 1000000 else rid // 1000000 * 100
        base = rid - page
        entry = {"rowId": rid, "name": r["Column0"], "page": page, "expInferred": r["Column1"],
                 "targets": [{"monsterNoteTargetId": r[f"Column{c}"], "kills": r[f"Column{c + 4}"],
                              "bnpcNameId": targets[r[f"Column{c}"]]["bnpcNameId"],
                              "bnpcNameTc": targets[r[f"Column{c}"]]["bnpcNameTc"]}
                             for c in range(2, 6) if r[f"Column{c}"]]}
        g = groups.setdefault(base, {"rowBase": base, "groupName": grp, "pages": []})
        g["pages"].append(entry)
        if base // 10000 in CLASSES:
            g["classJobId"], g["abbr"] = base // 10000, CLASSES[base // 10000]
            g["classJobNameTc"] = cj.rows[g["classJobId"]]["Column0"]
            g["classJobAbbrSheet"] = cj.rows[g["classJobId"]]["Column1"]
        else:
            g["grandCompanyIdInferred"] = base // 1000000

    # coverage per group
    for g in groups.values():
        ids = {t["bnpcNameId"] for p in g["pages"] for t in p["targets"]}
        g["distinctBnpcNames"] = len(ids)
        g["bnpcNamesWithSpawn"] = sum(1 for i in ids if i in cover)
        g["pagesFullySpawnable"] = sum(1 for p in g["pages"] if all(t["bnpcNameId"] in cover for t in p["targets"]))

    playable = {q["questId"] for q in json.load(open(REPO / "data/original-client/quests/playable.json", encoding="utf8")).get("quests", [])
                if isinstance(q, dict) and "questId" in q}
    prefix = {"Gla": "GLA", "Pgl": "PGL", "Exc": "MRD", "Lnc": "LNC", "Arc": "ARC", "Cnj": "CNJ", "Thm": "THM", "Acn": "ACN", "Rog": "ROG"}
    unlocks = []
    for f in sorted(glob.glob(str(REPO / "data/story/quests/quests/*.json"))):
        t = open(f, encoding="utf8").read()
        if "MONSTER_NOTE" not in t:
            continue
        q = json.loads(t)
        up = {u["instruction"]: u["value"] for u in q.get("unlockParams", [])}
        lua = re.search(r'"LOGMESSAGE_MONSTER_NOTE_PAGE_UNLOCK","value":(\d+)', t)
        unlocks.append({"questId": q["id"], "nativeId": q.get("nativeId"), "nameTc": q.get("name"),
                        "issuerTc": (q.get("issuer") or {}).get("name"),
                        "unlockImageMonsterNote": up.get("UNLOCK_IMAGE_MONSTER_NOTE"),
                        "howToMonsterNote": up.get("HOW_TO_MONSTER_NOTE"),
                        "luaLogMessageMonsterNotePageUnlock": int(lua.group(1)) if lua else None,
                        "hasUnlockParams": "UNLOCK_IMAGE_MONSTER_NOTE" in up,
                        "classAbbrFromNativeId": prefix.get((q.get("nativeId") or "")[3:6]),
                        "inPlayableJson": q["id"] in playable})

    rank = {l: {"huntingLogExpReward": pg.rows[l]["Column4"], "monsterNoteSeals": pg.rows[l]["Column5"]}
            for l in range(1, 61) if l in pg.rows and (pg.rows[l]["Column4"] or pg.rows[l]["Column5"])}

    out = {"schemaVersion": 1, "tool": "e27-open-hunting-log/build_hunting_log.py", "status": "DATA ONLY; nothing run in the client or served",
           "labels": {"MEASURED": "TC sheet cell / repo file", "INFERRED": "column meaning from value patterns", "OPEN": "no evidence"},
           "sheets": {"MonsterNote": "rows=%d" % len(mn.rows), "MonsterNoteTarget": "rows=%d" % len(mt.rows)},
           "columnMeaning": {"MonsterNote.Column0": "MEASURED page name, e.g. 劍術士01",
                             "MonsterNote.Column1": "INFERRED page reward EXP (monotonic 75..21500 over pages 1-50)",
                             "MonsterNote.Column2-5": "INFERRED MonsterNoteTarget row ids (up to 4 per page)",
                             "MonsterNote.Column6-9": "INFERRED kills required per target",
                             "MonsterNoteTarget.Column0": "INFERRED Icon id (63xxx)", "MonsterNoteTarget.Column1": "MEASURED BNpcName row (resolves to the target name)",
                             "MonsterNoteTarget.Column2-4": "INFERRED PlaceName per Limsa/Gridania/Ul'dah region", "MonsterNoteTarget.Column5-7": "INFERRED sub-area PlaceName per city",
                             "MonsterNoteTarget.Column8": "OPEN (values 1/2)",
                             "MonsterNote row id": "MEASURED pattern: ClassJob id*10000+page for 9 classes; 1000001/2000001/3000001 = 黑渦團/雙蛇黨/不滅隊 (Grand Company logs)"},
           "paramGrowRankRows": {"INFERRED": "ParamGrow HuntingLogExpReward / MonsterNoteSeals non-zero only at these levels (column names from thm-progression.json); meaning (rank-completion reward?) not proven", "rows": rank},
           "unlockQuests": unlocks, "targets": [targets[k] for k in sorted(targets)], "groups": [groups[k] for k in sorted(groups)]}
    p = HERE / "hunting-log.json"
    p.write_text(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=False) + "\n", encoding="utf8")
    print("wrote", p, "groups", len(groups), "targets", len(targets), "unlocks", len(unlocks))


if __name__ == "__main__":
    main()
