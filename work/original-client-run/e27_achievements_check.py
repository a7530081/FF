"""Checker + offline replay for the c5-sys-achievements lane. Offline: reads achievements.json and (read-only) the TC sheets.
No server, no client, no packets (no packet doc describes an achievement packet). Run:
  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/original-client-run/e27_achievements_check.py
"""
import json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("REPO_ROOT") or HERE.parents[1])
sys.path.insert(0, str(HERE))
MAIN = Path(os.environ.get("MAIN_ROOT") or REPO)   # tools/ and data/story live in the main tree (== REPO once applied)
sys.path.insert(0, str(MAIN / "tools" / "job_audit"))
import e27_achievements_rules as R  # noqa: E402

fails = []
def check(name, cond, detail=""):
    if not cond:
        fails.append(name)
        print("FAIL", name, detail)

DATAJSON = REPO / "data/original-client/e27-sys-achievements/achievements.json"
doc = json.load(open(DATAJSON, encoding="utf8"))
T = R.load_table(DATAJSON)
check("rows", len(T) == 3824, len(T))
armed = {i: a for i, a in T.items() if a["rule"] and a["rule"]["armed"]}
by_rule = {}
for a in armed.values():
    by_rule[a["rule"]["rule"]] = by_rule.get(a["rule"]["rule"], 0) + 1
print("armed", len(armed), by_rule)
check("armed-rules", by_rule == {"counter": 8, "classjob-level": 262, "quest-complete": 361,
      "quest-any": 10, "all-achievements": 66, "duty-clear": 1}, by_rule)
reg = json.loads(DATAJSON.with_name("register.json").read_text("utf8"))
check("inert-register", reg.get("enabled") is False and reg.get("capabilities") == [] and reg.get("sharedListsTouched") == [])
check("no-shared-list-keys", set(doc["rules"]) == {"1", "2", "3", "6", "9", "14"})

# ---- independent sheet re-read (column map, titles, class names) ----
exd = Path(os.environ.get("EXD_ROOT") or os.environ.get("TC_EXD") or os.environ.get("E27_EXD") or
           Path(os.environ.get("E27_TC") or MAIN.resolve().parent / "FINAL FANTASY XIV TC") / "素材提取/named_tables/exd")
if exd.exists():
    from local_excel import read_sheet
    sa, st, sj = read_sheet(exd, "Achievement"), read_sheet(exd, "Title"), read_sheet(exd, "ClassJob")
    check("sheet-rows", len(sa.rows) - 1 == 3824)
    for i in (1, 129, 19, 313, 1132):
        r, a = sa.rows[i], T[i]
        check(f"name-{i}", r["Column0"] == a["name"] and r["Column18"] == a["points"] and r["Column23"] == a["type"])
    for a in T.values():
        if a["titleId"]:
            check(f"title-{a['id']}", a.get("title", {}).get("feminine") == st.rows[a["titleId"]]["Column1"])
    # every armed type-3 row names its ClassJob in the description (MEASURED consistency of Key=ClassJob)
    bad3 = [a["id"] for a in armed.values() if a["rule"]["rule"] == "classjob-level"
            and not (a["rule"]["classJobName"] and a["rule"]["classJobName"] in a["desc"])]
    print("type3 classjob-name not in description:", len(bad3), bad3[:10])
    check("type3-names", not bad3, bad3[:10])
    # quest rule rows: description quotes the quest's base name
    qdir = MAIN / "data/story/quests/quests"
    bad6 = []
    for a in armed.values():
        if a["rule"]["rule"] == "quest-complete":
            q = json.load(open(qdir / f"{a['rule']['quest']}.json", encoding="utf8"))["name"]
            if q.split("（")[0] not in a["desc"]:
                bad6.append((a["id"], q))
    print("type6 quest-name not in description:", len(bad6), bad6[:5])
    check("type6-names", len(bad6) <= 22, bad6[:5])  # 22 = glyph-prefixed names, wording variants, 獲得…魔笛 item-text rows (STATUS)
else:
    print("OPEN sheet re-read: exd not found")
if "--rebuild" in sys.argv:
    if not exd.is_dir():
        raise SystemExit("OPEN: --rebuild requires TC_EXD or EXD_ROOT")
    sys.path.insert(0, str(MAIN / "data/original-client/e27-sys-achievements"))
    import build_achievements as builder
    builder.REPO, builder.EXD = MAIN, exd
    check("full TC rebuild", json.loads(json.dumps(builder.build())) == doc)

# ---- replay ----
def book(enabled=True):
    return R.AchievementBook(T, enabled)

# switch off = no-op
for flag in ("0", "true", 1, None):
    check("strict-switch-" + str(flag), not R.AchievementBook(T, flag).enabled)
b = R.AchievementBook(T)
b.pending_items[1] = 99
check("off-delivery", b.mark_item_delivered(1) is None and b.pending_items == {1: 99})
check("off-noop", b.apply({"eventId": "k1", "kind": "quest-complete", "quest": 66656}) == [] and not b.done and not b.points)

# quest 66656 -> achievement 129 (+ title 2), once
b = book()
got = b.apply({"eventId": "q1", "kind": "quest-complete", "quest": 66656})
check("q-129", [a["id"] for a in got] == [129] and b.points == T[129]["points"] and 2 in b.titles, got)
check("q-replay", b.apply({"eventId": "q1", "kind": "quest-complete", "quest": 66656}) == [] and b.points == T[129]["points"])
check("q-again-new-event", b.apply({"eventId": "q2", "kind": "quest-complete", "quest": 66656}) == [])
# unknown event kind and missing id are ignored
check("bad-events", b.apply({"kind": "kill"}) == [] and b.apply({"eventId": "z", "kind": "weird"}) == [])

# kills: counter 11 -> rows with threshold 100/500/1000... complete exactly at the threshold
b = book()
ks = sorted((a["rule"]["threshold"], a["id"]) for a in armed.values() if a["rule"]["rule"] == "counter")
check("kill-rows", len(ks) == 8 and ks[0] == (100, 1), ks)
first = None
for n in range(1, 101):
    out = b.apply({"eventId": f"kill-{n}", "kind": "kill"})
    if n < 100:
        check(f"kill-early-{n}", out == [])
    else:
        first = out
check("kill-100", [a["id"] for a in first] == [1] and b.counters[11] == 100, first)
check("kill-replay", b.apply({"eventId": "kill-100", "kind": "kill"}) == [] and b.counters[11] == 100)

# class level: first armed type-3 row, below threshold nothing, at/above completes
a3 = next(a for a in armed.values() if a["rule"]["rule"] == "classjob-level")
b = book()
check("lv-below", b.apply({"eventId": "l1", "kind": "classjob-level", "classJob": a3["rule"]["classJob"], "level": a3["rule"]["level"] - 1}) == [])
out = b.apply({"eventId": "l2", "kind": "classjob-level", "classJob": a3["rule"]["classJob"], "level": a3["rule"]["level"]})
check("lv-at", a3["id"] in [x["id"] for x in out], out)
check("lv-other-job", book().apply({"eventId": "l3", "kind": "classjob-level", "classJob": a3["rule"]["classJob"] + 1000, "level": 90}) == [])

# quest-any (row 313): any one of the listed quests completes it
a9 = armed.get(313)
if a9:
    b = book()
    out = b.apply({"eventId": "a1", "kind": "quest-any-probe" if False else "quest-complete", "quest": a9["rule"]["quests"][1]})
    check("any-313", 313 in [x["id"] for x in out], out)

# type 2 cascade: a type-2 row whose prerequisites are all armed
a2 = [a for a in armed.values() if a["rule"]["rule"] == "all-achievements" and all(p in armed for p in a["rule"]["achievements"])]
print("type-2 rows with all prerequisites armed:", len(a2))
closed2 = [a for a in armed.values() if a["rule"]["rule"] == "all-achievements" and not all(p in armed for p in a["rule"]["achievements"])]
print("type-2 rows armed but with an unarmed prerequisite (stay unreachable):", len(closed2))
if a2:
    t = a2[0]
    b = book()
    done = []
    for n, p in enumerate(t["rule"]["achievements"]):
        pa = armed[p]
        r = pa["rule"]
        if r["rule"] == "quest-complete":
            ev = {"kind": "quest-complete", "quest": r["quest"]}
        elif r["rule"] == "quest-any":
            ev = {"kind": "quest-complete", "quest": r["quests"][0]}
        elif r["rule"] == "classjob-level":
            ev = {"kind": "classjob-level", "classJob": r["classJob"], "level": r["level"]}
        else:
            ev = None
        if ev is None:
            done = None
            break
        done += [x["id"] for x in b.apply({"eventId": f"c{n}", **ev})]
    if done is not None:
        check("cascade", t["id"] in done and done[-1] == t["id"], (t["id"], done))
    else:
        print("cascade probe skipped: prerequisite uses a counter/duty rule")
# type-2 rows with an unarmed prerequisite never complete
if closed2:
    t = closed2[0]
    b = book()
    for n, p in enumerate(t["rule"]["achievements"]):
        if p in armed and armed[p]["rule"]["rule"] == "quest-complete":
            b.apply({"eventId": f"u{n}", "kind": "quest-complete", "quest": armed[p]["rule"]["quest"]})
    check("closed-stays-closed", t["id"] not in b.done)

# titles: equip only earned; unequip allowed; persistence round-trip
b = book()
b.apply({"eventId": "q1", "kind": "quest-complete", "quest": 66656})
try:
    b.equip_title(3)
    check("equip-unearned", False)
except ValueError:
    pass
b.equip_title(2)
check("equip-ok", b.equipped == 2)
b2 = R.AchievementBook.from_json(T, json.loads(json.dumps(b.to_json())), enabled=True)
check("roundtrip", b2.to_json() == b.to_json())
check("roundtrip-dedup", b2.apply({"eventId": "q1", "kind": "quest-complete", "quest": 66656}) == [])
# items: pending only, delivered explicitly
b = book()
ia = next((a for a in armed.values() if a["item"] and a["rule"]["rule"] in ("quest-complete", "quest-any")), None)
if ia:
    q = ia["rule"]["quest"] if ia["rule"]["rule"] == "quest-complete" else ia["rule"]["quests"][0]
    b.apply({"eventId": "i1", "kind": "quest-complete", "quest": q})
    check("item-pending", b.pending_items.get(ia["id"]) == ia["item"])
    check("item-deliver", b.mark_item_delivered(ia["id"]) == ia["item"] and ia["id"] not in b.pending_items)

print("FAILS:", fails if fails else "none")
sys.exit(1 if fails else 0)
