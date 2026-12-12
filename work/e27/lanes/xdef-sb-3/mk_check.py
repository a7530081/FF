"""Derive src/check.py (xdef-sb-3) from the xdef-hw-1 checker: constants and slice rules replaced, bound-by-reference kill statuses and duty kinds added."""
import re, sys
src = open(sys.argv[1], encoding='utf8').read()
s = src
def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:70], s.count(a))
    s = s.replace(a, b)
s = s.replace('e28-xdef-hw-1', 'e28-xdef-sb-3').replace('blk-npcs-hw', 'blk-npcs-sb').replace('xdef-hw-1', 'xdef-sb-3')
s = s.replace('Heavensward main story slice 1 of 4, 35 definitions', 'Stormblood main story slice 3 of 4, 41 definitions')
rep('EXPANSION = "蒼天伊修加爾德"', 'EXPANSION = "紅蓮解放者"')
s = re.sub(r'OPEN_KINDS = \{[^}]*\}', lambda m: m.group(0)[:-1] + ', "duty-data", "duty-boss-open"}' if '"duty-data"' not in m.group(0) else m.group(0), s)
s = re.sub(r'NAME_STATUS = \{[^}]*\}', 'NAME_STATUS = {"bound-text-macro", "bound-reference-binding", "bound-reference-observation", "todo-name-only", "candidate-unique-text-name", "ambiguous", "unresolved"}\nBOUND = {"bound-text-macro", "bound-reference-binding", "bound-reference-observation"}', s)
rep('sz != [35, 35, 34, 34]', 'sz != [41, 41, 41, 39]')
rep('want = ids[:sz[0]]', 'want = ids[sz[0] + sz[1]:sz[0] + sz[1] + sz[2]]')
rep('ids[sz[0]]:', 'ids[sz[0] + sz[1] + sz[2]]:')
rep('''    if 67150 not in want or want[-1] != 67150:
        P.append("67150 must be the last quest of slice 1")
    if 67181 in want:
        P.append("67181 must not be in slice 1")''', '''    if want[0] != 68052 or want[-1] != 68498 or len(want) != 41:
        P.append("slice 3 must run 68052 .. 68498 (41 quests, 68498 last)")
    if 67150 in ids or 67181 in ids:
        P.append("67150 / 67181 are Heavensward quests and must not be in the Stormblood chain")
    if len(set(want)) != len(want):
        P.append("duplicate id in the slice (68498 must appear once)")''')
rep('''if row["Expansion"] != 1:
            P.append(f"{tag} Expansion {row['Expansion']} != 1")''', '''if row["Expansion"] != 2:
            P.append(f"{tag} Expansion {row['Expansion']} != 2")''')
rep('''                if k["nameStatus"] == "bound-text-macro":
                    if len(k["names"]) != 1:''', '''                if k["nameStatus"] in ("bound-reference-binding", "bound-reference-observation") and (len(k["names"]) != 1 or not k.get("nameEvidence")):
                    P.append(f"{tag} kill base {k['bnpcBaseId']}: reference binding without exactly one name or evidence text")
                if k["nameStatus"] == "bound-text-macro":
                    if len(k["names"]) != 1:''')
rep('''                else:
                    if not any(o["kind"] == "kill-name-open"''', '''                elif k["nameStatus"] not in BOUND:
                    if not any(o["kind"] == "kill-name-open"''')
open(sys.argv[2], 'w', encoding='utf8', newline='\n').write(s)

# ---- second stage: EObj placement re-derivation (instance id, area containment, type-45 proximity) and QuestBattle without sheet row
s = open(sys.argv[2], encoding='utf8').read()
def rep2(a, b):
    global s
    assert s.count(a) == 1, (a[:70], s.count(a))
    s = s.replace(a, b)
rep2('''                for lr in k["placement"]["levelRows"]:
                    levels.add(lr["levelRow"])
    ctx["enpc"]''', '''                for lr in k["placement"]["levelRows"]:
                    levels.add(lr["levelRow"])
            for e in s["targetEobj"]:
                for lr in e["levelRows"]:
                    levels.add(lr["levelRow"])
    ctx["enpc"]''')
rep2('''                real_ok = bool(e["levelRows"]) and e["levelRows"][0]["levelRow"] in inst''', '''                real_ok = bool(e["levelRows"]) and e["levelRows"][0]["levelRow"] in inst
                if not real_ok and e["levelRows"]:
                    # area (circle in XZ) containing the table EObj, or a type-45 Level row within 3 m; the Level sheet row is re-read, not the definition's copy
                    for lr in e["levelRows"]:
                        L = ctx["level"].get(lr["levelRow"])
                        if L is None:
                            continue
                        for r_ in (npc_table(ctx, lr["territoryId"]) or {}).get("eobjs", []):
                            if r_.get("eobjBaseId") != e["eobjId"]:
                                continue
                            p_ = r_["position"]
                            if L["Type"] in (51, 3, 11, 40, 8) and L["Object"] == 0 and L["Radius"] and ((p_[0] - L["X"]) ** 2 + (p_[2] - L["Z"]) ** 2) ** 0.5 <= L["Radius"]:
                                real_ok = True
                            if L["Type"] == 45 and L["Object"] == e["eobjId"] and ((p_[0] - L["X"]) ** 2 + (p_[1] - L["Y"]) ** 2 + (p_[2] - L["Z"]) ** 2) ** 0.5 <= 3.0:
                                real_ok = True''')
rep2('''            if not b["territoryIds"] or not isinstance(b["questBattleId"], int):''', '''            if not b["territoryIds"] or not isinstance(b["questBattleId"], int):''')
open(sys.argv[2], 'w', encoding='utf8', newline='\n').write(s)

s = open(sys.argv[2], encoding='utf8').read()
a = '    ctx["rulesCaps"] = set(re.findall('
assert s.count(a) == 1
i = s.index(a); j = s.index("\n", i)
s = s[:j + 1] + '    ctx["frontCaps"].discard("quest-var-sync")   # switch-gated variable sync (OF_QUEST_VARS), not a quest-content capability\n    ctx["rulesCaps"].discard("quest-var-sync")\n' + s[j + 1:]
open(sys.argv[2], 'w', encoding='utf8', newline='\n').write(s)

# ---- third stage: duty references (c5-sb-duties) must agree with the open items
s = open(sys.argv[2], encoding='utf8').read()
a = '        # --- territories / gates\n'
assert s.count(a) == 1
s = s.replace(a, '''        # --- duties referenced by id (c5-sb-duties register); a held/open duty needs duty-boss-open, an unknown one duty-data
        c5p = ctx["root"] / "work/e27/lanes/c5-sb-duties/FINAL/register.json"
        c5 = {}
        if c5p.exists():
            c5r = jl(c5p)
            c5 = {x["cfc"]: x["state"] for x in c5r["duties"] + c5r["heldOrOpen"]}
        okinds = {(o["kind"], o.get("cfcId")) for o in d["definition"]["open"]}
        for ic in d["instances"]["instanceContent"]:
            ref = ic.get("dutyRef")
            cfc = ic["cfcId"]
            if c5 and (ref["state"] if ref else None) != c5.get(cfc):
                P.append(f"{tag} duty CFC {cfc}: dutyRef state {ref and ref['state']} != c5-sb-duties register {c5.get(cfc)}")
            if ref is None and ("duty-data", cfc) not in okinds:
                P.append(f"{tag} duty CFC {cfc} unknown to c5-sb-duties without a duty-data open item")
            elif ref is not None and ref["state"] != "registered-inert" and ("duty-boss-open", cfc) not in okinds:
                P.append(f"{tag} duty CFC {cfc} state {ref['state']} without a duty-boss-open item")
            elif ref is not None and ref["state"] == "registered-inert" and ("duty-boss-open", cfc) in okinds:
                P.append(f"{tag} duty CFC {cfc} is registered-inert but carries a duty-boss-open item")
''' + a)
open(sys.argv[2], 'w', encoding='utf8', newline='\n').write(s)

# ---- fourth stage: bound-reference-observation kills re-derived from the AkuTrack catalogue and the Level sheet
s = open(sys.argv[2], encoding='utf8').read()
def rep4(a, b):
    global s
    assert s.count(a) == 1, (a[:70], s.count(a))
    s = s.replace(a, b)
rep4('''def load(root, lane=HERE, npcs=None, exd=None):''', '''AKU_REL = "work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz"
AKU_POS_M = 5.0


def aku_load(root, bases):
    """AkuTrack BattleNpc observations of the given BNpcBase ids: {base: [(zone, nameId, x, z)]} (international-client reference data, not TW 7.3 verified)."""
    import gzip
    pat = re.compile(r'"zone_id":(\\d+).*?"base_id":"(\\d+)".*?"nid":(\\d+).*?"x":(-?[\\d.eE+-]+),"y":(-?[\\d.eE+-]+),"z":(-?[\\d.eE+-]+)')
    out = {}
    if not bases:
        return out
    with gzip.open(Path(root) / AKU_REL, "rt", encoding="utf-8") as f:
        for ln in f:
            if '"objecttype":"BattleNpc"' not in ln:
                continue
            m = pat.search(ln)
            if m and int(m.group(2)) in bases:
                out.setdefault(int(m.group(2)), []).append((int(m.group(1)), int(m.group(3)), float(m.group(4)), float(m.group(6))))
    return out


def load(root, lane=HERE, npcs=None, exd=None):''')
rep4('''    ctx["enpc"] = S.read(exd, "ENpcResident"''', '''    ctx["aku"] = aku_load(root, {k["bnpcBaseId"] for d in ctx["defs"].values() for s in d["steps"] for k in s["kills"] if k["nameStatus"] == "bound-reference-observation"})
    ctx["enpc"] = S.read(exd, "ENpcResident"''')
rep4('''                if k["nameStatus"] == "bound-text-macro":
                    if len(k["names"]) != 1:''', '''                if k["nameStatus"] == "bound-reference-observation" and len(k["names"]) == 1:
                    near = set()
                    for lr in k["placement"]["levelRows"]:
                        L = ctx["level"].get(lr["levelRow"])
                        for z, nid, x, zz in ctx["aku"].get(k["bnpcBaseId"], []):
                            if L is not None and z == L["Territory"] and ((x - L["X"]) ** 2 + (zz - L["Z"]) ** 2) ** 0.5 <= AKU_POS_M:
                                near.add(nid)
                    if near != {k["names"][0]["bnpcNameId"]}:
                        P.append(f"{tag} kill base {k['bnpcBaseId']}: AkuTrack observations within {AKU_POS_M:.0f} m of the Level row give NameIds {sorted(near)}, not {k['names'][0]['bnpcNameId']}")
                if k["nameStatus"] == "bound-text-macro":
                    if len(k["names"]) != 1:''')
open(sys.argv[2], 'w', encoding='utf8', newline='\n').write(s)
