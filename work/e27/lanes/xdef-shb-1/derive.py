"""Derive this lane's builder, checker and tests from the xdef-hw-1 templates (snapshot copy + exact substitutions, each asserted).
Usage: derive.py   (run from anywhere; writes build_xdef_shb_1.py, make_patch.py, src/check.py, src/test_check.py next to this file)."""
import re
from pathlib import Path
H = Path(__file__).resolve().parent
import os
S = Path(os.environ.get("XDEF_TEMPLATE") or (H.parent / "xdef-hw-1"))


def base(t):
    t = t.replace("xdef-hw-1", "xdef-shb-1").replace("xdef_hw_1", "xdef_shb_1").replace("blk-npcs-hw", "blk-npcs-shb")
    t = t.replace("x-hw-1", "x-shb-1").replace("蒼天伊修加爾德", "漆黑反叛者").replace("Heavensward", "Shadowbringers")
    return t.replace("[35, 35, 34, 34]", "[40, 39, 39, 39]").replace("== 138", "== 157").replace("35 definitions", "40 definitions")


def sub(t, old, new, cnt=1):
    assert t.count(old) >= 1, old[:70]
    return t.replace(old, new, cnt)


b = base((S / "build_xdef_hw_1.py").read_text(encoding="utf-8"))
b = sub(b, "assert SLICE_IDS[0] == 67116 and SLICE_IDS[-1] == 67150 and len(SLICE_IDS) == 35", "assert SLICE_IDS[0] == 68815 and SLICE_IDS[-1] == 68854 and len(SLICE_IDS) == 40")
b = sub(b, "chain positions 1-35, 67116 .. 67150", "chain positions 1-40, 68815 .. 68854")
a = b.index('joins={"67133"')
e = b.index("servedCapabilities=SERVED_CAPS", a)
b = b[:a] + '''joins={"68836": [68826, 68835], "68846": [68843, 68844, 68845]}, enteredFrom=68721,
               knownProblems=dict(
                   q67150="Heavensward quest, not in this expansion (xdef-hw lanes)",
                   q67181="Heavensward quest, not in this expansion (xdef-hw lanes)",
                   q68498="Stormblood quest, not in this expansion (xdef-sb lanes)")),
    ''' + b[e:]
i = b.index('"do NOT also merge work/e27/lanes/x-shb-1')
j = b.index('"])', i)
b = b[:i] + '"work/e27/lanes/x-shb-1 (inventory + 6 drafts in data/original-client/quests/e27-x-shb-1) is a different folder: its drafts 68817 68826 68828 68833 68835 68837 are superseded by <id>.json + scenes/<id>.json here' + b[j:]
i = b.index('supersedes="work/e27/lanes/x-shb-1 (67136')
j = b.index("else None", i) + 9
b = b[:i] + 'supersedes="work/e27/lanes/x-shb-1 draft %d.json" % qid if qid in (68817, 68826, 68828, 68833, 68835, 68837) else None' + b[j:]
# non-kill ToDos
b = sub(b, '''        elif k == "special" and a["id"] == 5000000:
            ks.add("kill")''', '''        elif k == "special" and a["id"] == 5000000:
            # enemy group / generic target: a kill only when the ToDo text says so, else a reach/search objective without a listener row
            ks.add("kill" if KILL_VERB.search(t["text"]) else "reach-target")''')
b = sub(b, '''    if "情感動作" in t["text"]:
        ks.add("emote")
    return ks''', '''    if "情感動作" in t["text"]:
        ks.add("emote")
    if "共鳴" in t["text"] and "kill" in ks and any(a["kind"] == "BNpcBase" for a in t["targets"]):
        # aetheryte attunement ToDo whose listener is a BNpcBase (x-shb-1 doubted it as a kill target; INFERRED from the text)
        ks.discard("kill")
        ks.add("attune")
    return ks''')
b = sub(b, "def kinds_of_todo(t):", 'KILL_VERB = re.compile(r"討伐|擊敗|打倒|消滅|擊退|驅逐|殲滅|削弱|捕獲|獵|擊倒|戰勝|對抗")\n\n\ndef kinds_of_todo(t):')
b = sub(b, '''        for base, rawrows in groups.items():
            rows = {}''', '''        attune_bases = {a["id"] for t in td if "attune" in t["kinds"] for a in t["targets"] if a["kind"] == "BNpcBase"}
        for base, rawrows in groups.items():
            if base in attune_bases:
                continue
            rows = {}''')
b = sub(b, '''        for t in td:
            if "kill" in t["kinds"] and not killrecs:
                OPEN("kill-target-open",''', '''        for t in td:
            if "reach-target" in t["kinds"] and "kill" not in t["kinds"] and not killrecs:
                OPEN("todo-trigger-open", f"seq {seq} todo {t['index']} {t['text']}: generic target 5000000 with no Level/BNpcBase listener row in the Quest sheet and no kill verb in the text; what completes it is only in the client script (INFERRED reach/search objective)", todoIndex=t["index"])
            if "kill" in t["kinds"] and not killrecs:
                OPEN("kill-target-open",''')
b = sub(b, '''                elif kd == "emote":
                    caps.add("emote")''', '''                elif kd == "emote":
                    caps.add("emote")
                elif kd == "attune":
                    caps.add("attune")''')
(H / "build_xdef_shb_1.py").write_text(b, encoding="utf-8", newline="\n")
(H / "make_patch.py").write_text(base((S / "make_patch.py").read_text(encoding="utf-8")), encoding="utf-8", newline="\n")

c = base((S / "src/check.py").read_text(encoding="utf-8"))
c = sub(c, '''    if 67150 not in want or want[-1] != 67150:
        P.append("67150 must be the last quest of slice 1")
    if 67181 in want:
        P.append("67181 must not be in slice 1")''', '''    if want[0] != 68815 or want[-1] != 68854 or len(want) != 40:
        P.append("slice 1 must be 68815 .. 68854 (40 quests)")
    if {67150, 67181, 68498} & set(want):
        P.append("67150/67181/68498 belong to other expansions")''')
c = sub(c, '''if row["Expansion"] != 1:
            P.append(f"{tag} Expansion {row['Expansion']} != 1")''', '''if row["Expansion"] != 3:
            P.append(f"{tag} Expansion {row['Expansion']} != 3")''')
c = sub(c, '"kill-target-open", ', '"kill-target-open", "todo-trigger-open", ')
c = sub(c, '''        if "kill" in kinds and "event-enemies" not in caps:''', '''        if "attune" in kinds and "attune" not in caps:
            P.append(f"{tag} attune step without attune capability")
        if "kill" in kinds and "event-enemies" not in caps:''')
(H / "src/check.py").write_text(c, encoding="utf-8", newline="\n")
t = base((S / "src/test_check.py").read_text(encoding="utf-8"))
(H / "src/test_check.py").write_text(t, encoding="utf-8", newline="\n")
print("derived; hw template mtime-sensitive: re-run after hw-1 settles")

# ---- second pass (lane additions on top of the substituted template)
b = (H / "build_xdef_shb_1.py").read_text(encoding="utf-8")
b = sub(b, "NAME_SHEETS = {", '''import sqlite3  # noqa: E402
EV = sqlite3.connect("file:" + (ROOT / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/world_evidence.sqlite").as_posix() + "?mode=ro", uri=True)


def reference_candidates(base):
    """BNpcName ids seen on this BNpcBase in community runtime observations (mappy / HP observations) of the world-evidence pack.
    Reference only, never proof of the TC runtime and never a binding; the name text is re-read from the installed TC BNpcName sheet."""
    out = {}
    for ds, nid, terr, n in EV.execute("select dataset, bnpc_name_id, territory_id, count(*) from records where bnpc_base_id=? and bnpc_name_id is not null group by 1,2,3", (base,)):
        e = out.setdefault(nid, dict(bnpcNameId=nid, name=sheet_name("BNpcName", nid), observations=[]))
        e["observations"].append(dict(dataset=ds, territoryId=terr, rows=n))
    return sorted(out.values(), key=lambda e: e["bnpcNameId"])


NAME_SHEETS = {''')
b = sub(b, "names=names, nameStatus=status, nameEvidence=nm_basis,", "names=names, nameStatus=status, nameEvidence=nm_basis, referenceCandidates=reference_candidates(base),")
(H / "build_xdef_shb_1.py").write_text(b, encoding="utf-8", newline="\n")

# tests: hw template header + this lane's own mutations (tests_tail.txt)
t = (H / "src/test_check.py").read_text(encoding="utf-8")
t = t[:t.index('run("real data passes"')] + (H / "tests_tail.txt").read_text(encoding="utf-8")
(H / "src/test_check.py").write_text(t, encoding="utf-8", newline="\n")

# ---- third pass: reach-target / attune handling, kill-name evidence text
b = (H / "build_xdef_shb_1.py").read_text(encoding="utf-8")
old = b[b.index('            if "reach-target" in t["kinds"] and "kill" not in t["kinds"] and not killrecs:'):b.index('            if "kill" in t["kinds"] and not killrecs:')]
new = '''            if "reach-target" in t["kinds"] and "kill" not in t["kinds"] and not killrecs and not any(a["todoIndex"] == t["index"] for a in areas):
                OPEN("todo-trigger-open", f"seq {seq} todo {t['index']} {t['text']}: generic target 5000000 with no Level/BNpcBase listener row and no area (type 51) Level row in the Quest sheet and no kill verb in the text; what completes it is only in the client script", todoIndex=t["index"])
'''
b = b.replace(old, new)
b = sub(b, '''        for t in td:
            if "reach-target" in t["kinds"]''', '''        attunes = []
        for kr in killrecs:
            if kr["bnpcBaseId"] in attune_bases and not any(a["bnpcBaseId"] == kr["bnpcBaseId"] for a in attunes):
                tdx = next(t["index"] for t in td if "attune" in t["kinds"])
                attunes.append(dict(bnpcBaseId=kr["bnpcBaseId"], todoIndex=tdx,
                                    listenerRows=[dict(index=rr["index"], conditionType=rr["conditionType"], conditionValue=rr["conditionValue"]) for k2 in killrecs if k2["bnpcBaseId"] == kr["bnpcBaseId"] for rr in k2.get("rawListenerRows", []) if rr["listener"] == kr["bnpcBaseId"]],
                                    areaLevelRows=[a["levelRow"] for a in areas if a["todoIndex"] == tdx],
                                    note="ToDo text says 共鳴 (aetheryte attunement); the Quest listener is BNpcBase %d, which is not a kill target (INFERRED)" % kr["bnpcBaseId"]))
                OPEN("attune-target-open", f"seq {seq} todo {tdx}: BNpcBase listener {kr['bnpcBaseId']} on an attunement ToDo; the aetheryte/EObj that is attuned is not named in the Quest sheet (area Level row(s) {[a['levelRow'] for a in areas if a['todoIndex'] == tdx]} give the place)", bnpcBaseId=kr["bnpcBaseId"], todoIndex=tdx)
        for t in td:
            if "reach-target" in t["kinds"]''')
b = sub(b, "targetEnpc=tnpc, targetEobj=teobj, kills=kills, areaRows=areas,", "targetEnpc=tnpc, targetEobj=teobj, kills=kills, attunes=attunes, areaRows=areas,")
b = sub(b, '''                elif kd == "attune":
                    caps.add("attune")''', '''                elif kd == "attune":
                    caps.add("attune")
                elif kd == "reach-target" and any(a["todoIndex"] == t["index"] for a in areas):
                    caps.add("eobj-interact")   # enter-area step: every enter-area step of definitions-e25d carries eobj-interact (x-shb-1 STATUS, MEASURED 10 steps); INFERRED''')
b = sub(b, "Quest listener ConditionValue, data/story/quests/enemy-bindings.json (unresolved, no spawn capture), QuestBattle none;", "Quest listener ConditionValue, data/story/quests/enemy-bindings.json (unresolved, no spawn capture), QuestBattle none, world-evidence tw_client_placement_references / tw_enemy_models (bnpc_name_id null, name_binding_status separate_identity_evidence_required);")
(H / "build_xdef_shb_1.py").write_text(b, encoding="utf-8", newline="\n")
c = (H / "src/check.py").read_text(encoding="utf-8")
c = sub(c, '"todo-trigger-open", ', '"todo-trigger-open", "attune-target-open", ')
c = sub(c, '''        if "attune" in kinds and "attune" not in caps:''', '''        for s_ in d["steps"]:
            if "attune" in s_["kinds"] and not (s_.get("attunes") and any(o["kind"] == "attune-target-open" for o in d["definition"]["open"])):
                P.append(f"{tag} seq {s_['seq']}: attune step without an attunes record and attune-target-open item")
            if "reach-target" in s_["kinds"] and "kill" not in s_["kinds"]:
                for t_ in s_["todos"]:
                    has_area = any(a["todoIndex"] == t_["index"] for a in s_["areaRows"])
                    if has_area and "eobj-interact" not in caps:
                        P.append(f"{tag} seq {s_['seq']}: reach-target with an area row but no eobj-interact capability")
                    if not has_area and not s_["kills"] and not any(o["kind"] == "todo-trigger-open" and o.get("todoIndex") == t_["index"] for o in d["definition"]["open"]):
                        P.append(f"{tag} seq {s_['seq']}: reach-target todo {t_['index']} without area row and without todo-trigger-open item")
        if "attune" in kinds and "attune" not in caps:''')
(H / "src/check.py").write_text(c, encoding="utf-8", newline="\n")

# ---- fourth pass: the writer tree is adding the switch-gated capability "quest-var-sync" (ClientQuests.cs only so far); it is not a served quest-step capability here
b = (H / "build_xdef_shb_1.py").read_text(encoding="utf-8")
b = sub(b, "assert front_caps == rules_caps", 'front_caps -= {"quest-var-sync"}   # switch-gated (OF_QUEST_VARS), added by the writer after the hw-1 template; no quest step of this lane uses it\nrules_caps -= {"quest-var-sync"}\nassert front_caps == rules_caps')
(H / "build_xdef_shb_1.py").write_text(b, encoding="utf-8", newline="\n")
c = (H / "src/check.py").read_text(encoding="utf-8")
c = sub(c, '    if ctx["frontCaps"] != ctx["rulesCaps"]:', '    if (ctx["frontCaps"] - {"quest-var-sync"}) != (ctx["rulesCaps"] - {"quest-var-sync"}):')
(H / "src/check.py").write_text(c, encoding="utf-8", newline="\n")
c = (H / "src/check.py").read_text(encoding="utf-8")
c = sub(c, 'if set(reg["servedCapabilities"]) != ctx["frontCaps"]:', 'if set(reg["servedCapabilities"]) != (ctx["frontCaps"] - {"quest-var-sync"}):')
(H / "src/check.py").write_text(c, encoding="utf-8", newline="\n")
