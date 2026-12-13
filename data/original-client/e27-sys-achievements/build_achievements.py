"""E27 c5-sys-achievements: build achievements.json from the installed TC sheets (read-only) and local repo data.

Inert data builder: nothing in src/ or the front reads the output until the integrator registers it.
Env: REPO_ROOT (default: three levels above this file), EXD_ROOT (default: installed TC named_tables/exd).
Python: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 build_achievements.py

Column mapping: tools/job_audit/local_excel.read_sheet without a schema names columns Column0.. in physical
offset order. The R10 catalog Achievement.json (original_offset) gives the field order
Name,Description,Item,Key,Data[0..7],Title,Icon,Order,AchievementCategory,AchievementTarget,Unknown0,Points,
Unknown1-4,Type,Unknown5,AchievementHideCondition = Column0..Column25 (checked by e27_achievements_check.py).
"""
import json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("REPO_ROOT") or HERE.parents[2])
EXD = Path(os.environ.get("EXD_ROOT") or os.environ.get("TC_EXD") or os.environ.get("E27_EXD") or
           Path(os.environ.get("E27_TC") or REPO.resolve().parent / "FINAL FANTASY XIV TC") / "素材提取/named_tables/exd")
sys.path.insert(0, str(REPO / "tools" / "job_audit"))
from local_excel import read_sheet  # noqa: E402

COL = {"Name": 0, "Description": 1, "Item": 2, "Key": 3, "Data0": 4, "Title": 12, "Icon": 13, "Order": 14, "Category": 15,
       "Target": 16, "Points": 18, "Type": 23, "Hide": 25}

# Type -> (rule kind, evidence). Only types whose threshold AND event link resolve from local data are armed.
#  MEASURED = description text of every row of the type read and consistent; the Type number itself is not named
#  in any local sheet, so the number->meaning link is INFERRED from the descriptions (and community EXDSchema Key links).
RULES = {
    2: ("all-achievements", "Key+Data[0..7] nonzero are Achievement ids; description 達成「…」「…」N個成就 (rows 56,136,142 read)"),
    3: ("classjob-level", "Key = ClassJob row, Data[0] = level; description 將<ClassJob name>升到N級 (every row name-checked)"),
    6: ("quest-complete", "Key = Quest row (361/361 exist in data/story/quests); description 完成任務「…」"),
    9: ("quest-any", "Key+Data[0..7] nonzero are Quest rows, any one completes (row 313 描述 任何一個職業)"),
    1: ("counter", "Key = counter id, Data[0] = threshold; only counter 11 (討伐N個敵人, 8 rows) has a local event source"),
    14: ("duty-clear", "Key = InstanceContent row; description 在<duty>中戰勝…"),
}
COUNTER_EVENT = {11: "kill"}   # counter id -> event kind (INFERRED from the 8 descriptions 討伐100個敵人...)


def build():
    a = read_sheet(EXD, "Achievement")
    cat = read_sheet(EXD, "AchievementCategory")
    kind = read_sheet(EXD, "AchievementKind")
    title = read_sheet(EXD, "Title")
    cj = read_sheet(EXD, "ClassJob")
    quests = {int(f[:-5]) for f in os.listdir(REPO / "data/story/quests/quests") if f[:-5].isdigit()}
    duties = {}
    for f in sorted(os.listdir(REPO / "data/original-client/duties")):
        if f.startswith("cfc-"):
            d = json.load(open(REPO / "data/original-client/duties" / f, encoding="utf8"))["duty"]
            duties.setdefault(d["instanceContentRow"], []).append(d["cfc"])

    rows = []
    for aid, r in sorted(a.rows.items()):
        if not aid:
            continue
        g = lambda n: r[f"Column{COL[n]}"]
        typ = g("Type")
        key = g("Key")
        data = [r[f"Column{COL['Data0'] + i}"] for i in range(8)]
        t = g("Title")
        c = cat.rows.get(g("Category"), {})
        row = {"id": aid, "name": r["Column0"], "desc": r["Column1"], "type": typ, "key": key, "data": data,
               "item": g("Item"), "points": g("Points"), "icon": g("Icon"), "order": g("Order"),
               "categoryId": g("Category"), "category": c.get("Column0", ""),
               "kind": kind.rows.get(c.get("Column1", 0), {}).get("Column0", ""), "target": g("Target"), "hide": g("Hide"),
               "titleId": t}
        if t:
            tr = title.rows[t]
            row["title"] = {"masculine": tr["Column0"], "feminine": tr["Column1"], "isPrefix": tr["Column2"]}
        rule = None
        if typ in RULES:
            rk, ev = RULES[typ]
            if rk == "all-achievements":
                ids = [x for x in [key] + data if x]
                rule = {"rule": rk, "achievements": ids}
            elif rk == "classjob-level":
                rule = {"rule": rk, "classJob": key, "classJobName": cj.rows.get(key, {}).get("Column0", ""), "level": data[0]}
            elif rk == "quest-complete":
                rule = {"rule": rk, "quest": key, "questKnownLocally": key in quests}
            elif rk == "quest-any":
                ids = [x for x in [key] + data if x]
                rule = {"rule": rk, "quests": ids, "questsKnownLocally": [q in quests for q in ids]}
            elif rk == "counter":
                if key in COUNTER_EVENT:
                    rule = {"rule": rk, "counter": key, "event": COUNTER_EVENT[key], "threshold": data[0]}
            elif rk == "duty-clear":
                rule = {"rule": rk, "instanceContent": key, "cfc": duties.get(key, [])}
            if rule is not None:
                rule["evidence"] = ev
                # armed = every referenced thing is resolvable locally and a host event exists
                if rk == "quest-complete":
                    rule["armed"] = rule["questKnownLocally"]
                elif rk == "quest-any":
                    rule["armed"] = all(rule["questsKnownLocally"])
                elif rk == "duty-clear":
                    rule["armed"] = bool(rule["cfc"])
                else:
                    rule["armed"] = True
        row["rule"] = rule
        rows.append(row)

    out = {
        "schemaVersion": 1,
        "tool": "c5-sys-achievements/build_achievements.py",
        "status": "DATA ONLY; inert until registered. Type->meaning is INFERRED from descriptions; no client behaviour claimed.",
        "source": {"sheets": ["Achievement", "AchievementCategory", "AchievementKind", "Title", "ClassJob"],
                   "columnMap": COL, "rowCount": len(rows)},
        "rules": {str(k): {"rule": v[0], "evidence": v[1]} for k, v in RULES.items()},
        "counterEvents": {str(k): v for k, v in COUNTER_EVENT.items()},
        "achievements": rows,
    }
    return out


def main():
    out = build()
    rows = out["achievements"]
    path = HERE / "achievements.json"
    path.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    armed = sum(1 for r in rows if r["rule"] and r["rule"]["armed"])
    print(f"wrote {path} rows={len(rows)} armed={armed}")


if __name__ == "__main__":
    main()
