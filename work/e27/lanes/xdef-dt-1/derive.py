"""Derive this lane's builder, checker, tests and make_patch from the xdef-shb-1 files (snapshot copy + exact substitutions, each asserted).
Usage: derive.py   (writes build_xdef_dt_1.py, make_patch.py, src/check.py, src/test_check.py next to this file)."""
import os
from pathlib import Path
H = Path(__file__).resolve().parent
S = Path(os.environ.get("XDEF_TEMPLATE") or (H.parent / "xdef-shb-1"))


def base(t):
    t = t.replace("xdef-shb-1", "xdef-dt-1").replace("xdef_shb_1", "xdef_dt_1").replace("blk-npcs-shb", "blk-npcs-dt")
    t = t.replace("x-shb-1", "x-dt-1").replace("漆黑反叛者", "黃金遺產").replace("Shadowbringers", "Dawntrail").replace("msq:heavensward", "msq:dawntrail")
    t = t.replace("[40, 39, 39, 39]", "[42, 42, 41]").replace("== 157", "== 125").replace("40 definitions", "42 definitions")
    return t


def sub(t, old, new, cnt=1):
    assert t.count(old) >= 1, old[:80]
    return t.replace(old, new, cnt)


b = base((S / "build_xdef_shb_1.py").read_text(encoding="utf-8"))
b = sub(b, "slice 1 of 4 (chain positions 1-40, 68815 .. 68854)", "slice 1 of 3 (chain positions 1-42, 70396 .. 70437)")
b = sub(b, "assert SLICE_IDS[0] == 68815 and SLICE_IDS[-1] == 68854 and len(SLICE_IDS) == 40", "assert SLICE_IDS[0] == 70396 and SLICE_IDS[-1] == 70437 and len(SLICE_IDS) == 42")
b = sub(b, "of=4,", "of=3,")
a = b.index('joins={"68836"')
e = b.index("servedCapabilities=SERVED_CAPS", a)
b = b[:a] + '''joins={"70414": [70406, 70413]}, enteredFrom=70289, branches={"70407": "follows 70400 (not 70406)"},
               knownProblems=dict(
                   q67150="Heavensward quest, not in this expansion (xdef-hw lanes)",
                   q67181="Heavensward quest, not in this expansion (xdef-hw lanes)",
                   q68498="Stormblood quest, not in this expansion (xdef-sb lanes)")),
    ''' + b[e:]
i = b.index('"work/e27/lanes/x-dt-1 (inventory + 6 drafts')
j = b.index('"])', i)
b = b[:i] + '"work/e27/lanes/x-dt-1 (inventory + 10 drafts in data/original-client/quests/e27-x-dt-1) is a different folder: its drafts 70406 70409 70413 70416 70418 70424 70425 70431 70432 70435 are superseded by <id>.json + scenes/<id>.json here' + b[j:]
i = b.index('supersedes="work/e27/lanes/x-dt-1 draft')
j = b.index("else None", i) + 9
b = b[:i] + 'supersedes="work/e27/lanes/x-dt-1 draft %d.json" % qid if qid in (70406, 70409, 70413, 70416, 70418, 70424, 70425, 70431, 70432, 70435) else None' + b[j:]
b = sub(b, "(NPC tables for 397 401 419 433 and others)", "(NPC tables for 36 Dawntrail territories)")
(H / "build_xdef_dt_1.py").write_text(b, encoding="utf-8", newline="\n")
(H / "make_patch.py").write_text(base((S / "make_patch.py").read_text(encoding="utf-8")), encoding="utf-8", newline="\n")

c = base((S / "src/check.py").read_text(encoding="utf-8"))
c = sub(c, "slice 1 of 4", "slice 1 of 3")
c = sub(c, "want[0] != 68815 or want[-1] != 68854 or len(want) != 40", "want[0] != 70396 or want[-1] != 70437 or len(want) != 42")
c = sub(c, "slice 1 must be 68815 .. 68854 (40 quests)", "slice 1 must be 70396 .. 70437 (42 quests)")
(H / "src/check.py").write_text(c, encoding="utf-8", newline="\n")
t = base((S / "src/test_check.py").read_text(encoding="utf-8"))
(H / "src/test_check.py").write_text(t, encoding="utf-8", newline="\n")
print("derived")

# ---- dt-1 additions (second pass over the derived files)
b = (H / "build_xdef_dt_1.py").read_text(encoding="utf-8")
b = sub(b, '''        if b["questBattleId"] not in qb_files:
            OPEN("quest-battle-data",''', '''        if not b["territoryIds"]:
            OPEN("quest-battle-row-missing", f"QuestBattle {b['questBattleId']}: the id is named by the quest script but the installed QuestBattle sheet has no such row (rows 1-200 only), so territory, layout and enemy rows are unknown",
                 questBattleId=b["questBattleId"])
        if b["questBattleId"] not in qb_files:
            OPEN("quest-battle-data",''')
(H / "build_xdef_dt_1.py").write_text(b, encoding="utf-8", newline="\n")
c = (H / "src/check.py").read_text(encoding="utf-8")
c = sub(c, 'if row["Expansion"] != 3:', 'if row["Expansion"] != 5:')
c = sub(c, 'P.append(f"{tag} Expansion {row[\'Expansion\']} != 3")', 'P.append(f"{tag} Expansion {row[\'Expansion\']} != 5")')
c = sub(c, '''            if not b["territoryIds"] or not isinstance(b["questBattleId"], int):''', '''            if not isinstance(b["questBattleId"], int) or (not b["territoryIds"] and not any(o["kind"] == "quest-battle-row-missing" for o in d["definition"]["open"])):''')
(H / "src/check.py").write_text(c, encoding="utf-8", newline="\n")
print("second pass")

# ---- dt-1 test mutations: rewrite every case for Dawntrail ids
t = (H / "src/test_check.py").read_text(encoding="utf-8")
head = t[:t.index('run("real data passes"')]
cases = r'''run("real data passes", None, None)
run("wrong quest name", lambda c: D(c, 70396).__setitem__("name", "前往未知的冒險X"), "name")
run("wrong level", lambda c: D(c, 70437).__setitem__("level", 50), "level")
run("wrong previous", lambda c: D(c, 70414)["requirements"].__setitem__("previous", [70406]), "previous")
run("wrong issuer name", lambda c: D(c, 70401)["issuer"].__setitem__("name", "阿莉塞"), "name")
run("wrong target name", lambda c: step(c, 70401, 1)["targetEnpc"][0].__setitem__("name", "阿爾菲諾"), "ENpcResident")
run("level row moved", lambda c: D(c, 70401)["issuer"].__setitem__("levelRow", 7789184), "Level row")
run("npc table claim flipped", lambda c: D(c, 70401)["issuer"]["npcTable"].__setitem__("status", "not-in-table"), "npcTable status")
run("definition dropped", lambda c: c["defs"].pop(70420), "missing")
run("scene map dropped", lambda c: c["maps"].pop(70420), "scene maps missing")
run("another expansion swapped into the slice", lambda c: c["register"]["slice"]["ids"].__setitem__(0, 67181), "slice ids")
run("scene not in script", lambda c: step(c, 70401, 1)["interactions"][0]["scenes"].append(99), "not in the decoded script")
run("scene pinned twice", lambda c: step(c, 70401, 255)["interactions"][0]["scenes"].append(step(c, 70401, 0)["interactions"][0]["scenes"][0]), "pinned twice")
run("order-dp marked pinned", lambda c: [i.__setitem__("pinned", True) for s in D(c, 70414)["steps"] for i in s["interactions"] if i["confidence"] == "order-dp"], "pinned flag")
run("kill group name invented", lambda c: step(c, 70405, 2)["kills"][0].__setitem__("names", [dict(name="小海牛", bnpcNameId=13304)]), "kill")
run("closed capability hidden", lambda c: D(c, 70404).__setitem__("closedCapabilities", []), "closedCapabilities")
run("unknown capability token", lambda c: D(c, 70396)["capabilities"].append("flying"), "unknown capability")
run("notServed list wrong", lambda c: D(c, 70401)["territories"]["notServed"].clear(), "notServed")
run("open item without datum", lambda c: D(c, 70396)["definition"]["open"][0].__setitem__("datum", "x"), "open item")
run("complete flag inconsistent", lambda c: D(c, 70437)["definition"].__setitem__("complete", False), "complete/openCount")
run("step sequence dropped", lambda c: D(c, 70401)["steps"].pop(1), "step sequences")
run("scene map differs from definition", lambda c: c["maps"][70401]["interactions"].pop(), "differ")
run("pinned flag without pin", lambda c: [i.update(pinned=True) for s in D(c, 70414)["steps"] for i in s["interactions"] if i["confidence"] == "order-dp"], "pinned flag")
run("emote row wrong", lambda c: step(c, 70412, 4)["emotes"][0].__setitem__("emoteRows", [31]), "emote")
run("pin dropped from a step", lambda c: [i.update(pinned=False, confidence="order-dp") for i in step(c, 70401, 1)["interactions"]], "no pinned interaction")
run("area-target NPC moved", lambda c: step(c, 70414, 3)["targetEnpc"][0].__setitem__("levelRow", 7928416), "Level row")
run("area-target table claim flipped", lambda c: step(c, 70414, 3)["targetEnpc"][0]["npcTable"].__setitem__("status", "not-in-table"), "npcTable status")
run("kill listener row of another step", lambda c: step(c, 70405, 3)["kills"][0]["listenerRows"].append(1), "not of this base/step")
run("eobj name wrong", lambda c: step(c, 70402, 1)["targetEobj"][0].__setitem__("name", "寶箱"), "EObj")
run("eobj claim flipped", lambda c: step(c, 70402, 1)["targetEobj"][0]["npcTable"][0].__setitem__("status", "ok"), "table claim")
run("todo-trigger item dropped", lambda c: D(c, 70421)["definition"]["open"].clear(), "open")
run("quest battle row-missing item dropped", lambda c: D(c, 70419)["definition"]["open"].clear(), "quest battle")
run("join recorded wrong", lambda c: c["register"]["slice"]["joins"].__setitem__("70414", [70406]), "join")
print("test_check: %d failures" % len(fails))
sys.exit(1 if fails else 0)
'''
(H / "src/test_check.py").write_text(head + cases, encoding="utf-8", newline="\n")
print("tests rewritten")

# ---- dt-1 checker additions (third pass)
c = (H / "src/check.py").read_text(encoding="utf-8")
c = sub(c, '"emote-binding-open"}', '"emote-binding-open", "quest-battle-row-missing"}')
c = sub(c, "    pos = {i: n for n, i in enumerate(ids)}\n", '''    pos = {i: n for n, i in enumerate(ids)}
    want_joins = {str(q["id"]): list(q["prev"]) for q in hw if q["id"] in set(want) and len(q["prev"]) > 1}
    if reg["slice"].get("joins") != want_joins:
        P.append(f"register joins {reg['slice'].get('joins')} != chain.json joins {want_joins}")
''')
(H / "src/check.py").write_text(c, encoding="utf-8", newline="\n")
print("third pass")

# ---- dt-1 fix (fourth pass): an EObj is placed at the Level row whose Object == the EObj base (Type 45), not at the first ToDo Level row (often the NPC row)
b = (H / "build_xdef_dt_1.py").read_text(encoding="utf-8")
b = sub(b, "npcTable=[eobj_presence(a[\"id\"], x[\"territoryId\"], x[\"levelId\"]) for x in rows[:1]] if rows else []",
        "npcTable=[eobj_presence(a[\"id\"], x[\"territoryId\"], x[\"levelId\"]) for x in ([r_ for r_ in rows if r_[\"object\"] == a[\"id\"]] or rows[:1])] if rows else []")
(H / "build_xdef_dt_1.py").write_text(b, encoding="utf-8", newline="\n")
c = (H / "src/check.py").read_text(encoding="utf-8")
c = sub(c, '''                real_ok = bool(e["levelRows"]) and e["levelRows"][0]["levelRow"] in inst''', '''                cand = [r for r in e["levelRows"] if r["eobjObject"] == e["eobjId"]] or e["levelRows"][:1]
                real_ok = bool(cand) and all(r["levelRow"] in inst for r in cand)''')
c = sub(c, "claimed_ok = all(pr[\"status\"] == \"ok\" for pr in e[\"npcTable\"])", "claimed_ok = bool(e[\"npcTable\"]) and all(pr[\"status\"] == \"ok\" for pr in e[\"npcTable\"])")
(H / "src/check.py").write_text(c, encoding="utf-8", newline="\n")
print("fourth pass")
c = (H / "src/check.py").read_text(encoding="utf-8")
c = sub(c, '''                inst = {(r.get("instanceId")) for r in (npc_table(ctx, e["levelRows"][0]["territoryId"]) or {}).get("eobjs", []) if r.get("eobjBaseId") == e["eobjId"]} if e["levelRows"] else set()
                cand = [r for r in e["levelRows"] if r["eobjObject"] == e["eobjId"]] or e["levelRows"][:1]
                real_ok = bool(cand) and all(r["levelRow"] in inst for r in cand)''', '''                cand = [r for r in e["levelRows"] if r["eobjObject"] == e["eobjId"]] or e["levelRows"][:1]
                inst = {(r.get("territoryId"), r.get("instanceId")) for t_ in {r["territoryId"] for r in cand} for r in
                        [dict(x, territoryId=t_) for x in (npc_table(ctx, t_) or {}).get("eobjs", []) if x.get("eobjBaseId") == e["eobjId"]]}
                real_ok = bool(cand) and all((r["territoryId"], r["levelRow"]) in inst for r in cand)''')
(H / "src/check.py").write_text(c, encoding="utf-8", newline="\n")
t = (H / "src/test_check.py").read_text(encoding="utf-8")
t = sub(t, '["npcTable"][0].__setitem__("status", "ok"), "table claim")', '["npcTable"][0].__setitem__("status", "not-in-table"), "table claim")')
(H / "src/test_check.py").write_text(t, encoding="utf-8", newline="\n")
