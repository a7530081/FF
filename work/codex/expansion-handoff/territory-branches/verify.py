"""Regenerate the player observation addendum and check both versions in isolation."""
import importlib.util
import json
import os
import subprocess
import tempfile
from collections import Counter
from pathlib import Path
from collect_branches import collect, HERE, PREV


def create_patch(rows):
    catalog = [[r["quest"],r["stage"],r["slots"][0],r.get("territory"),r.get("bit")]
               for r in rows if r["category"]=="conditional"]
    files = {"query.py":(HERE/"query.py").read_text(encoding="utf8"),
             "branches.json":json.dumps(catalog,separators=(",",":"))}
    parts = []
    for name, content in files.items():
        path = "tools/quest-territory-observation/"+name
        lines = content.rstrip().splitlines()
        parts.extend([f"diff --git a/{path} b/{path}","new file mode 100644","--- /dev/null","+++ b/"+path,
                      f"@@ -0,0 +1,{len(lines)} @@", *["+"+line for line in lines]])
    patch = HERE/"branches.patch"
    patch.write_text("\n".join(parts)+"\n",encoding="utf8",newline="\n")
    return patch


def load_module(root,name):
    spec = importlib.util.spec_from_file_location(name,root/(name+".py"))
    rule = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rule)
    return rule


def main():
    existing, data = collect()
    patch = create_patch(data["rows"])
    calls = Counter()
    def check(group, rule, expected, args, options):
        value = rule.player_accept(*args,**options)
        assert value is expected, (group,args,options,expected,value)
        calls[group] += 1

    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        for p in [PREV/"territories.patch",patch]:
            for option in (["--check"],[]):
                subprocess.run(["git","apply","--no-index",*option,str(p)],cwd=tmp,check=True,
                               env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(HERE)))
        base = Path(tmp)/"tools/quest-territory-observation"
        original = load_module(base,"rule")
        extended = load_module(base,"query")
        assert len(original.rules()) == 78 and len(extended.catalog()) == 154
        assert not original.rules().keys() & extended.catalog().keys()
        for r in existing+data["rows"]:
            q,seq,area,bit = r["quest"],r["stage"],r.get("territory",200),r.get("bit",1)
            good = (q,seq,5020000,1,area,{bit:False})
            group = r.get("category","original")
            slot = r["listenerSlot"] if group=="original" else r["slots"][0]
            options = dict(enabled=True,listener=slot,seq_zero=0)
            check("firstPass",original,True if group=="original" else None,good,{"enabled":True})
            if group != "conditional":
                for s in r.get("slots",[slot]):
                    check("excluded",extended,None,good,dict(options,listener=s))
                continue
            check("disabled",extended,None,good,{})
            for key, values in {"enabled":[1,False],"listener":[None,True,slot+1,slot-1],
                                "seq_zero":[None,False,0.0,-1,256,seq]}.items():
                for val in values:
                    check("unknown",extended,None,good,{**options,key:val})
            for i,value in [(0,0),(1,-1),(1,True),(2,5010000),(3,True),(3,2)]:
                check("wrongIdentity",extended,None,good[:i]+(value,)+good[i+1:],options)
            check("otherNonCollision",extended,True,good,dict(options,seq_zero=254))
            for zone in [area,None,False,0,area+1]:
                for flags, accepted in [({bit:False},True),({bit:True},False),({True:False},None),
                                         (None,None),({},None),({bit:0},None),({9:False},None)]:
                    if r["predicate"]=="always":
                        expected=True
                    elif type(zone) is not int or zone<=0:
                        expected=None
                    elif zone!=area:
                        expected=False
                    else:
                        expected=accepted
                    check("predicate",extended,expected,good[:4]+(zone,flags),options)
        assert [(r["stage"],r["basePc"],r["slots"],r["territory"],r["bit"]) for r in data["rows"]
                if r["quest"]==68089] == [(2,95,[10],727,1),(4,149,[14],621,1)]
    data.update(checks=calls,totalChecks=sum(calls.values()),
                conditionalWithCondition=sum(r["conditionBool"][0] for r in data["rows"] if r["category"]=="conditional"))
    (HERE/"verified.json").write_text(json.dumps(data,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print({k:v for k,v in data.items() if k!="rows"})


if __name__=="__main__":
    main()
