"""Build and replay the unregistered objective evidence checker in isolation."""
from dataclasses import replace
from collections import Counter
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from collect_roles import HERE,collect,decode


def export(rows):
    out=[]
    compact=[]
    for r in rows:
        if not r["candidate"]:continue
        compact.append(dict(cfc=r["cfc"],binding=r["binding"],todo=r["todo"],
                            texts=[v["text"] for v in r["objectives"]],candidate=r["candidate"]))
    for name,src in (("guard.py",(HERE/"guard.py").read_text(encoding="utf8")),
                     ("objectives.json",json.dumps(compact,separators=(",",":")))):
        path="tools/duty-objective-roles/"+name
        lines=src.rstrip().splitlines()
        out.extend([f"diff --git a/{path} b/{path}","new file mode 100644","--- /dev/null","+++ b/"+path,
                    f"@@ -0,0 +1,{len(lines)} @@",*["+"+line for line in lines]])
    target=HERE/"roles.patch"
    target.write_text("\n".join(out)+"\n",encoding="utf8",newline="\n")
    return target


def checks(rows,g):
    counts=Counter()
    def test(group,s,m,d,w,expected=False,enabled=True):
        result=g.agrees(s,m,d,w,enabled=enabled)
        assert result is expected,(s.cfc,group,result)
        counts[group]+=1
    for r in rows:
        q,stage,content,zone=r["binding"]
        s=g.Session(1,19,103,q,stage,r["cfc"],content,zone)
        m=[g.Mark(s,r["todo"],x["sub"],x["text"],True) for x in r["objectives"]]
        d=g.Death(s,*(r["candidate"] or [1,1]),True)
        w=g.Clear(s,True)
        test("disabled",s,m,d,w,None,False)
        if not r["candidate"]:
            test("unsupported",s,m,d,w,None)
            continue
        test("consistent",s,m,d,w,True)
        test("noWin",s,m,d,None,None)
        test("noDeath",s,m,None,w,None)
        test("noObjective",s,None,d,w,None)
        for kw in ({"name":d.name+1},{"base":d.base+1},{"defeated":False},{"defeated":1}):
            test("badDeath",s,m,replace(d,**kw),w)
        for flag in (False,None,1):
            test("badWin",s,m,d,replace(w,won=flag))
        for k,val in vars(s).items():
            other=replace(s,**{k:val+1})
            test("mixedDeath",s,m,replace(d,session=other),w)
            test("mixedWin",s,m,d,replace(w,session=other))
            test("mixedMark",s,m[:-1]+[replace(m[-1],session=other)],d,w)
        for change in (m[:-1],m+[m[-1]],m[::-1],m[:-1]+[m[0]]):
            test("badOrder",s,change,d,w)
        for i,v in enumerate(m):
            for kw in ({"text":v.text+1},{"sub":v.sub+1},{"todo":v.todo+1},{"completed":False},{"completed":1}):
                test("badMark",s,m[:i]+[replace(v,**kw)]+m[i+1:],d,w)
        for obj in r["objectives"][:-1]:
            for name,base in obj["pairs"]:
                test("intermediateDeath",s,m,g.Death(s,name,base,True),w)
        for line in r["dialogue"]:
            test("dialogueInstead",s,m[:-1]+[replace(m[-1],text=line["text"])],d,w)
        if r["mode"]=="lookup":
            payload=bytes.fromhex(r["objectives"][-1]["payload"])
            for wrong in (payload[:-1],payload+b"X",payload.replace(b"BNpcName",b"BNpcBase")):
                assert decode(wrong)[0]=="unknown"
                counts["badLookup"]+=1
    return counts


def main():
    data=collect()
    patch=export(data["rows"])
    with TemporaryDirectory(dir=HERE) as tmp:
        for flag in (["--check"],[]):
            subprocess.run(["git","apply","--no-index",*flag,str(patch)],check=True,cwd=tmp,
                           env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(HERE)))
        spec=importlib.util.spec_from_file_location("role_guard",Path(tmp)/"tools/duty-objective-roles/guard.py")
        module=importlib.util.module_from_spec(spec)
        sys.modules[spec.name]=module
        spec.loader.exec_module(module)
        data["checks"]=checks(data["rows"],module)
    lines=["# 五版副本目標的最後一列","",
           "以同一場次的 ContentTodo 子列為單位。未出現列表或無唯一配對的場次不提供查詢。","",
           "|CFC|InstanceContent|目標表列|子列數|末列文字編號|依據|候選 BNpcName／BNpcBase|原欄 13|戰鬥對話子列數|",
           "|---:|---:|---:|---:|---:|---|---|---:|---:|"]
    names={"lookup":"直接查表","literal":"精確文字","noTodo":"無表列","unresolved":"OPEN"}
    for r in data["rows"]:
        tail=r["objectives"][-1]["text"] if r["objectives"] else "—"
        pair="／".join(map(str,r["candidate"])) if r["candidate"] else "—"
        lines.append(f'|{r["cfc"]}|{r["ic"]}|{r["todo"]}|{len(r["objectives"])}|{tail}|{names[r["mode"]]}|{pair}|{r["field13"]}|{len(r["dialogue"])}|')
    (HERE/"matrix.md").write_text("\n".join(lines)+"\n",encoding="utf8",newline="\n")
    (HERE/"verified.json").write_text(json.dumps(data,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(data["counts"],sum(data["checks"].values()),data["checks"])


if __name__=="__main__":
    main()
