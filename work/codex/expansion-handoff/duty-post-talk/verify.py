"""Rebuild evidence, check patch in an isolated directory and replay synthetic inputs."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import json
import os
import subprocess
import tempfile
import runpy
from collections import Counter
from collect_post import facts, HERE


def write(name,text):
    (HERE/name).write_bytes(text.encode("utf8"))


def make_patch(rows):
    targets={str(x["quest"]):[x["stage"],x["npc"],x["level"],x["zone"],x["listener"]["slot"],
                              x["needsSeqZero"]] for x in rows if x["accept"]["pc"] is not None}
    assert len(targets)==11 and sum(x[-1] for x in targets.values())==9
    text=""
    for filename,content in [("post_talk.py",(HERE/"post_talk.py").read_text(encoding="utf8")),
                             ("targets.json",json.dumps(targets,indent=2))]:
        path="tools/quest_post_talk/"+filename
        lines=content.splitlines()
        text+=f"diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n"
        text+=f"@@ -0,0 +1,{len(lines)} @@\n"+"".join("+"+s+"\n" for s in lines)
    write("post-talk.patch",text)


def replay(rows,accepts):
    checks=Counter()
    for r in rows:
        q=r['quest']
        args=[q,r['stage'],r['npc'],r['level'],r['zone'],r['listener']['slot'],0,False]
        kw=dict(enabled=True,seq_zero=0)
        assert accepts(*args) is None and accepts(*args,enabled=1) is None
        checks['off']+=2
        if q in (67176,70415):
            assert accepts(*args,**kw) is None
            checks['missing']+=1
            continue
        for x in range(256):
            for bit in (True,False):
                assert accepts(*args[:6],x,bit,**kw) is (x==0 and not bit)
                checks['predicate']+=1
        for i,v in enumerate([0,255,r["finish"]["target"]["Object"],0,0,-1,256,0]):
            for bad in (v,None,True if i!=7 else 1):
                copy=args[:]
                copy[i]=bad
                assert accepts(*copy,**kw) is None
                checks['identityOrType']+=1
        if r["needsSeqZero"]:
            for bad in (None,False,256,-1,args[1]):
                assert accepts(*args,enabled=True,seq_zero=bad) is None
                checks['seqZero']+=1
        else:
            assert accepts(*args,enabled=True) is True
            checks['noSeqZero']+=1
        for index,val in [(1,args[1]-1),(1,r['nextStage'])]:
            bad=args[:]
            bad[index]=val
            assert accepts(*bad,**kw) is None
            checks['boundary']+=1
        if q in (70907,70481):
            assert accepts(q,args[1],r['extra']['reentry'],*args[3:],**kw) is None
            checks["reentry"]+=1
        if q==70907:
            assert accepts(*args[:4],r['previousArea'],*args[5:],**kw) is None
            checks['wrongZone']+=1
            for _,level,actor,slot in r['extra']['bindings']:
                assert accepts(q,6,actor,level,1192,slot,0,False,**kw) is None
                checks['bystander']+=1
        if q==68089:
            assert accepts(q,7,*args[2:],**kw) is None
            checks['reusedActor']+=1
    return checks


def main():
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    rows=facts()
    kinds=Counter(r["nextKind"] for r in rows)
    assert kinds==dict(finish=6,four=1,talk=4,area=2)
    make_patch(rows)
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        env={k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
        env['GIT_CEILING_DIRECTORIES']=str(HERE)
        for option in (['--check'],[]):
            subprocess.run(["git","apply","--no-index",*option,str(HERE/"post-talk.patch")],
                           cwd=tmp,env=env,check=True)
        checks=replay(rows,runpy.run_path(str(Path(tmp)/'tools/quest_post_talk/post_talk.py'))['accepts'])
    write("verified.json",json.dumps(dict(rows=rows,kinds=kinds,checks=checks),indent=2,ensure_ascii=False)+"\n")
    report=["# 副本後交談核對", "", "PC 從 0 起算。場景均為候選，最後一欄列獨立交件 NPC、其 IsAcceptEvent PC 及含 QuestReward 的場景。缺分支保留 OPEN。", "",
            "|任務/CFC|返區→交談區|階段/監聽槽|NPC/Level|接受/提示 PC|場景|下一段及目標|交件 NPC/PC/場景|",
            "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        end=r['finish']
        loc="、".join(str(t['Object']) if t['Object'] else '區域'+str(t['Territory']) for t in r['nextPositions'])
        report.append(f"|{r['quest']}/{r['cfc']}|{r['previousArea']}→{r['zone']}|{r['stage']}/{r['listener']['slot']}|"
                      f"{r['npcName']} {r['npc']}/{r['level']}|{r['accept']['pc'] or 'OPEN'}/{r['announce']['pc'] or 'OPEN'}|"
                      f"{r['scene']['number']}|{r['nextStage']} {loc}|{end['target']['Object']}/{end['pc'] or 'OPEN'}/{end['rewardScene']}|")
    write("matrix.md",'\n'.join(report)+'\n')
    print(len(rows),dict(kinds),sum(checks.values()),dict(checks))


if __name__=="__main__":
    main()
