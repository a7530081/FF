"""Offline checks of the raw records and of the default-off patch in a private directory."""
from collections import Counter,defaultdict
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from collect import HERE,build

TITLES=("新生","蒼天","紅蓮","漆黑","曉月","黃金")


def check(name,data):
    if not isinstance(data,str):data=json.dumps(data,separators=(",",":"),sort_keys=True,ensure_ascii=False)+"\n"
    path=HERE/name
    if sys.argv[1:]==["--generate"] and not path.exists():
        with path.open("xb") as f:f.write(data.encode())
    if path.read_bytes()!=data.encode():raise ValueError("Recheck "+name)


def replay(module,c):
    lookup=module.lookup
    statuses=Counter()
    linked=defaultdict(set)
    references=defaultdict(list)
    examples={}
    checks=0
    for key,(q,g,*extra) in c["sets"].items():
        if not q:continue
        row=int(key)
        group=c["groups"][str(g)]
        chapter=c["quests"][str(q)][0]
        linked[chapter].add(q)
        for source in sorted({x["source"] for x in group if x["target"]}):
            edge=next(x for x in group if x["source"]==source and x["target"])
            zone=edge["territory"]
            args=(q,row,source,zone)
            status,path=module.trace_group(group,source)
            statuses[status]+=1
            result=lookup(c,*args,enabled=True)
            assert lookup(c,*args) is None
            assert lookup(c,q+1,row,source,zone,enabled=True) is None
            assert lookup(c,q,row,source,zone+1,enabled=True) is None
            assert lookup(c,q,row,2**32,zone,enabled=True) is None
            checks+=4
            if status!="linked":
                assert result is None
                continue
            assert result["phase"]==result["teleport"]=="OPEN"
            assert result["sourceLevel"]==edge["value"] and result["sourceBase"]==edge["base"]
            assert len(set(result["maps"]))==len(result["maps"])
            assert result["maps"][0]==source and result["zones"][0]==zone
            assert all(a["target"]==b["source"] for a,b in zip(path,path[1:]))
            assert all(m["source"]==m["levelMap"] and m["type"] in (8,45) for m in path[:-1])
            assert path[-1]["target"]==0 and (path[-1]["mapMatches"] or path[-1]["territoryMatches"])
            assert result["otherZone"]==(zone!=path[-1]["value"])
            for warp in result["matchingWarpRows"]:
                assert c["warps"][str(warp)]["zone"]==path[-1]["value"] and len(path)==2
            if binding:=result["questBinding"]:
                assert binding["actor"] and binding["slots"] and binding["data"]
                for pop,ids in binding.get("coincident",{}).items():
                    assert int(pop) in binding["points"].values()
                    assert all(c["warps"][str(w)]["pop"]==int(pop) for w in ids)
            references[chapter].append(result)
            if result["otherZone"] and result["name"] and binding and binding.get("points"):
                examples.setdefault(chapter,(args,result))
    assert sum(map(len,linked.values()))==809
    assert set(examples)==set(range(6))
    assert lookup(c,66543,969,2,132,enabled=1) is None
    assert lookup(c,66543,969,2,True,enabled=True) is None
    assert lookup(c,66543,969,68,204,enabled=True) is None
    assert lookup(c,69428,969,2,132,enabled=True) is None
    assert lookup(c,66543,969,2,132,enabled=True)["matchingWarpRows"]==()
    assert lookup(c,66543,969,2,132,enabled=True)["questBinding"]["coincident"]=={"3884000":[131074]}
    assert lookup(c,66543,791,20,140,enabled=True)["terminalValue"]==212
    assert lookup(c,70058,876,24,147,enabled=True)["maps"]==(24,764,80)
    assert lookup(c,70058,876,764,1053,enabled=True)["sourceBase"]==1039201
    assert lookup(c,70058,876,764,1052,enabled=True) is None
    for actor in (1003061,1000423,1007478,1):
        assert module.guard_66543(66543,255,actor,enabled=True)==dict(
            accept=actor in (1003061,1000423),announce=actor==1003061)
        assert module.guard_66543(66543,255,actor) is None
        assert module.guard_66543(66543,0,actor,enabled=True) is None
        assert module.guard_66543(66543,255,True,enabled=True) is None
    return references,linked,examples,statuses,checks


def report(c,verified):
    refs,linked,examples,statuses,checks=verified
    out=["# 逐版查詢結果","","具名分母沿用六版全冊。Set 數按原生 QuestLinkMarkerSet 行計，查詢按不同的 Set 行與來源 Map 組合計。跨區表示起點區域和末列值不同。同一任務可重複命中，不可把查詢數當成任務數。","","|版本|具名|有 Set 的任務|Set|可查鏈|跨區鏈|跨區任務|任務來源吻合|另有目的區與點位|另有同址 Warp|事件資料直指 Warp|",
         "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    totals=[0]*10
    for i,title in enumerate(TITLES):
        rr=refs[i]
        cross=[r for r in rr if r["otherZone"]]
        binds=[r["questBinding"] for r in cross if r["questBinding"]]
        stats=[(1782,820,742,727,672,496)[i],len(linked[i]),
               sum(v[0] in linked[i] for v in c["sets"].values()),
               len(rr),len(cross),len({r["quest"] for r in cross}),len(binds),
               sum(bool(b.get("points")) for b in binds),sum(bool(b.get("coincident")) for b in binds),
               sum(bool(r["matchingWarpRows"]) for r in cross)]
        totals=[a+b for a,b in zip(totals,stats)]
        out.append("|"+title+"|"+"|".join(map(str,stats))+"|")
    out.append("|合計|"+"|".join(map(str,totals))+"|")
    out+=["","後四欄僅計跨區鏈的首個來源。任務來源吻合要求原生任務常數、監聽槽、ENpcBase 或 EObj.Data 三者同時對到。『同址』比對的是同一區域與同一 PopRange 編號。『直指』需入口物件或 NPC 的事件欄直接包含該 Warp 且目的區域相同。後兩欄可以重疊，不相加。","",
          f"獨立查詢 {sum(statuses.values())} 組。另驗關閉、錯誤任務、錯誤區域與錯誤地圖 {checks} 次。各結果如下。","","|結果|筆數|","|---|---:|"]
    out += [f"|{k}|{n}|" for k,n in sorted(statuses.items())]
    out+=["","## 每版一個有效的查詢","","欄位順序為 quest、set_row、source_map、territory。最後一欄是相同區域的任務點位候選，不能自動採用。","",
          "|版本|輸入|來源 Level 與名稱|地圖|末列值|任務點位|","|---|---|---|---|---:|---|"]
    for i,(args,r) in sorted(examples.items()):
        pops="、".join(map(str,r["questBinding"]["points"].values()))
        out.append(f"|{TITLES[i]}|{', '.join(map(str,args))}|{r['sourceLevel']} {r['name']}|{' → '.join(map(str,r['maps']))}|{r['terminalValue']}|{pops}|")
    out+=["","## 優先 13 筆","","接取與回報欄依序為區域、Map、Level、名稱。原生 NPC、ToDo 原值與 R10 進度來源行見 catalog.json 的 priority 欄。","",
          "|任務|接取|回報|ToDo 數量|Set|","|---|---|---|---:|---|"]
    def endpoint(a):
        return f"{a[3]} / {a[4]} / {a[0]} {a[2]}"
    for k,v in sorted(c["priority"].items()):
        out.append(f"|{k} {v['name']}|{endpoint(v['IssuerStart'])}|{endpoint(v['TargetEnd'])}|{v['qty']}|{'、'.join(map(str,v['sets'])) or '無'}|")
    out+=["","67286 的 ToDo 仍是 Type 51 範圍 5927114，表中回報欄使用該範圍內 Type 8 角色擺位 5787378。66543 接取方 Map 107 與地圖標記末列 Map 80 都位於 212，不能據此認定已直達接取角色。"]
    print(totals,dict(statuses),checks)
    return "\n".join(out)+"\n"


def main():
    if not __debug__:raise RuntimeError("Assertions are required")
    catalog=build()
    check("catalog.json",catalog)
    script=(HERE/"rule.py").read_text(encoding="utf8").splitlines()
    filename="tools/quest-link-observation/links.py"
    check("links.patch","\n".join([f"diff --git a/{filename} b/{filename}","new file mode 100644","--- /dev/null",
            "+++ b/"+filename,f"@@ -0,0 +1,{len(script)} @@",*["+"+s for s in script]])+"\n")
    with TemporaryDirectory(dir=HERE) as t:
        subprocess.run(["git","apply","--no-index",str(HERE/"links.patch")],cwd=t,
                      env=os.environ|{"GIT_CEILING_DIRECTORIES":str(HERE)},check=True)
        spec=importlib.util.spec_from_file_location("marker_query",Path(t)/filename)
        mod=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        c=json.loads((HERE/"catalog.json").read_bytes())
        check("review.md",report(c,replay(mod,c)))


if __name__=="__main__":main()
