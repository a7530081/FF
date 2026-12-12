"""Catalog native director-result predicates without running Lua or modifying project data."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
WORK = ROOT / "work/codex"
sys.path[:0] = [str(WORK / "sb-base/tools"), str(ROOT / "tools/story")]
from routes import scan
from luab_decode import decode_ins, iter_protos, parse

IC = "DIRECTOR_RESULT_ID_INSTANCE_CONTENT"
QB = "DIRECTOR_RESULT_ID_QUEST_BATTLE_1"


def read(path):
    return json.loads(path.read_bytes())


def write(name, data):
    (HERE / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def inspect_hook(raw, symbol):
    matches = []
    for parent in iter_protos(parse(raw)):
        for pc, word in enumerate(parent.code):
            op, table, key, reg = decode_ins(word)
            if op != "SETTABLE" or key < 256 or parent.consts[key-256] != "IsAcceptDirectorResult":
                continue
            previous = decode_ins(parent.code[pc-1])
            assert previous[0] == "CLOSURE" and previous[1] == reg
            matches.append(parent.protos[previous[2]])
    if not matches:
        return None, []
    assert len(matches) == 1
    fn = matches[0]
    code = [decode_ins(x) for x in fn.code]
    assert code[0][:3] == ("SELF", 5, 0) and fn.consts[code[0][3]-256] == "GetQuestId"
    assert code[1] == ("CALL", 5, 2, 2)
    assert code[2][:3] == ("SELF", 6, 1) and fn.consts[code[2][3]-256] == "GetQuestSequence"
    assert code[3:5] == [("MOVE", 8, 5, 0), ("CALL", 6, 3, 2)]
    checked = []
    def target(pc):
        assert code[pc][0] == "JMP"
        return pc + 1 + code[pc][2]
    def false_exit(pc):
        i = target(pc)
        return code[i][:3] == ("LOADBOOL", code[i][1], 0) and code[i+1] == ("RETURN", code[i][1], 2, 0)
    for i, (op, reg, table, key) in enumerate(code):
        if op != "GETTABLE" or table != 0 or key < 256 or fn.consts[key-256] not in (symbol, QB):
            continue
        is_ic = fn.consts[key-256] == symbol
        start = i - (8 if is_ic else 4)
        seq_op = code[start]
        assert seq_op[:3] == ("GETTABLE", 8, 0)
        seq = re.fullmatch(r"SEQ_(\d+)", fn.consts[seq_op[3]-256])
        assert seq and code[start+1] == ("EQ", 0, 6, 8) and target(start+2) > i+3
        if is_ic:
            assert code[start+3] == ("VARARG", 8, 2, 0)
            assert code[start+5][:3] == ("GETTABLE", 10, 0) and fn.consts[code[start+5][3]-256] == IC
            assert code[start+6] == ("EQ", 0, 3, 10) and false_exit(start+7)
        load = code[start+(4 if is_ic else 3)]
        assert load[:2] == ("LOADK", 9 if is_ic else 8) and fn.consts[load[2]] == 1
        assert reg == (10 if is_ic else 9)
        assert code[i+1] == ("EQ", 0, 8 if is_ic else 3, reg) and false_exit(i+2)
        assert code[i+3:i+5] == [("LOADBOOL", reg, 1, 0), ("RETURN", reg, 2, 0)]
        checked.append(dict(sequence=int(seq[1]), director=IC if is_ic else QB,
                            sequencePC=start, familyPC=start+5 if is_ic else i,
                            contentPC=i if is_ic else None, truePC=i+4))
    return fn.path, checked


def addition(name, lines):
    return (f"diff --git a/{name} b/{name}\nnew file mode 100644\n--- /dev/null\n+++ b/{name}\n"
            f"@@ -0,0 +1,{len(lines)} @@\n" + "".join("+" + line + "\n" for line in lines))


def main():
    names = ("arr", "hw", "sb", "shb", "ew", "dt")
    sets = {d:{r["id"] for r in read(WORK / (d+"-base") / ("quest-status.json" if d=="arr" else "routes/main.json"))} for d in names}
    assert list(map(len, sets.values())) == [521,138,162,157,155,125]
    by_quest = {q:d for d,s in sets.items() for q in s}
    assert len(by_quest) == 1258
    stages = {name:value for _, (name,value) in scan("QuestSystemDefine", [0,1])}
    instances = dict(scan("InstanceContent", [8]))
    battles = dict(scan("QuestBattle", [0]))
    cfc = dict(scan("ContentFinderCondition", [1,2,3,43]))
    rows, accepted, seen = [], [], set()
    for q, values in scan("Quest", [1] + list(range(50,150))):
        if q not in by_quest:
            continue
        seen.add(q)
        for pair, (key, content) in enumerate(zip(values[1:51], values[51:])):
            if not re.fullmatch(r"QUESTBATTLE\d+", key):
                continue
            scene = read(ROOT / f"data/story/scenes/{q}.json")
            assert scene["nativeId"] == values[0] and scene["defines"][key]["value"] == content
            src = scene["source"]
            assert src["gamePath"].endswith("/" + values[0].lower() + ".luab")
            raw = (ROOT.parent / "nj4h96" / src["raw"]).read_bytes()
            assert len(raw) == src["bytes"]
            proto, hooks = inspect_hook(raw, key)
            assert all(stages["SEQ_"+str(h["sequence"])] == h["sequence"] for h in hooks)
            link = instances.get(content)
            back = battles.get(content)
            candidates = []
            if link:
                reverse = [cid for cid, c in cfc.items() if c[1:3] == [1,content]]
                cid = link[0]
                candidates.append(dict(family="InstanceContent", cfc=cid,
                                       reverseMatches=reverse, exact=reverse==[cid],
                                       territory=cfc.get(cid,[None])[0]))
            if back:
                candidates.append(dict(family="QuestBattle", owner=back[0], matchesQuest=back==[q]))
            ic_hooks = [r for r in hooks if r["director"] == IC]
            qb_hooks = [r for r in hooks if r["director"] == QB]
            if ic_hooks:
                assert len(ic_hooks)==1 and link and candidates[0]["exact"] and not back
                disposition = "InstanceContent-exact"
                accepted.append(dict(quest=q, sequence=ic_hooks[0]["sequence"], content=content, cfc=link[0]))
            elif back and back == [q]:
                disposition = "QuestBattle-quest-backlink"
            elif qb_hooks:
                disposition = "QuestBattle-family-only"
            else:
                disposition = "OPEN-overlapping-rows"
            rows.append(dict(version=by_quest[q], quest=q, symbol=key, content=content, pair=pair,
                             nativeScript=src["gamePath"], sha256=hashlib.sha256(raw).hexdigest(),
                             hook=proto, guards=hooks, sheetCandidates=candidates, disposition=disposition))
    assert seen == set(by_quest)
    assert len(accepted)==len({(r["quest"], r["sequence"], r["content"]) for r in accepted})
    assert {"quest":70058,"sequence":6,"content":5061,"cfc":867} in accepted
    write("evidence.json", rows)
    write("bindings.json", accepted)
    patch = HERE / "director-families.patch"
    patch.write_text(addition("director_families.py",(HERE/"rule.py").read_text("utf-8-sig").splitlines()) +
                     addition("director_families.json",(HERE/"bindings.json").read_text("utf8").splitlines()), encoding="utf8", newline="\n")
    base = subprocess.check_output(["git","-C",ROOT,"rev-parse","origin/main"]).decode().strip()
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        tree = Path(td)/"copy"
        subprocess.run(["git","clone","--local","--shared","--quiet","--no-checkout",ROOT,tree],check=True)
        subprocess.run(["git","read-tree",base],cwd=tree,check=True)
        for args in [["--cached","--check"],["--cached"]]:
            subprocess.run(["git","apply",*args,patch],cwd=tree,check=True)
        for name in ["director_families.py","director_families.json"]:
            (tree/name).write_bytes(subprocess.check_output(["git","show",":"+name],cwd=tree))
        sys.path.insert(0,str(tree))
        from director_families import accepts_instance
        catalog=read(tree/"director_families.json")
        for r in catalog:
            q,s,c = r["quest"],r["sequence"],r["content"]
            assert accepts_instance(catalog,q,s,IC,c,enabled=True)
            for args in [(q,s,IC,c+100000),(q,s,QB,c),(-q,s,IC,c),(q,s+255,IC,c)]:
                assert not accepts_instance(catalog,*args,enabled=True)
            assert not accepts_instance(catalog,q,s,IC,c)
        for r in rows:
            if r["disposition"]!="InstanceContent-exact":
                assert not any(x["quest"]==r["quest"] and x["content"]==r["content"] for x in catalog)
    report = dict(base=base, scopes={d:len(s) for d,s in sets.items()}, constants=len(rows),
                  quests=len({r["quest"] for r in rows}), dispositions=Counter(r["disposition"] for r in rows),
                  tableOverlap=sum(len(r["sheetCandidates"])==2 for r in rows),
                  perVersion={d:dict(Counter(r["disposition"] for r in rows if r["version"]==d)) for d in names},
                  guards=sum(bool(r["guards"]) for r in rows), positives=len(accepted), negativeChecks=5*len(accepted))
    write("verified.json", report)
    print(report)


if __name__ == "__main__":
    main()
