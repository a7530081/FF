"""Static only. Never load the checker from the source patch."""
from pathlib import Path
import ast,hashlib,json,re,struct,subprocess,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
SOURCE=ROOT/"work/e27/lanes/gap-data-3/gap-data-3.patch"
BASE="data/original-client/quests/e27-gap-data-3/"
EXD=ROOT.parent/"FINAL FANTASY XIV TC/素材提取/named_tables/exd"
sha=lambda v:hashlib.sha256(v).hexdigest()
read=lambda p:json.loads(p.read_bytes())
dump=lambda obj:json.dumps(obj,ensure_ascii=False,indent=1)+"\n"

def labels(table):
    h=(EXD/(table+".exh")).read_bytes()
    assert h[:4]==b"EXHF" and struct.unpack_from(">HH",h,32)==(0,0)
    fixed,cols,pages=struct.unpack_from(">HHH",h,6)
    assert pages==1
    first=struct.unpack_from(">I",h,32+4*cols)[0]
    b=(EXD/f"{table}_{first}_tc.exd").read_bytes()
    assert b[:4]==b"EXDF"
    idx=dict(struct.iter_unpack(">II",b[32:32+struct.unpack_from(">I",b,8)[0]]))
    def name(key):
        base=idx[key]+6
        pos=base+fixed+struct.unpack_from(">I",b,base)[0]
        return b[pos:b.index(b"\0",pos)].decode("utf8") or None
    return name

def isolate(d,story):
    index=read(ROOT/"data/original-client/quest-battles/index.json")
    row,=[r for r in index["battles"] if r["questBattleId"]==42]
    assert row["questId"]==65888 and row["entry"]==dict(seq=4,actor="可可比格",scene=15,confidence="structure")
    battle,=[x for s in d["steps"] if s["seq"]==5 for x in s["interactions"] if x.get("startsQuestBattle")]
    assert (battle["headScene"],battle["actorId"],battle["startsQuestBattle"]["questBattleId"])==(15,1002310,42)
    assert story["defines"]["ACTOR5"]["value"]==1002310 and story["defines"]["QUESTBATTLE0"]["value"]==42
    scene,=[s for s in story["scenes"] if s["scene"]==15]
    assert scene["steps"][7]["method"]=="YesNoQuestBattle" and scene["steps"][7]["args"]==[dict(define="QUESTBATTLE0")]
    deny,allow=story["hooks"]["IsAcceptEvent"]["steps"][8:10]
    assert allow["condition"].endswith("== SEQ_5 and p3 == ACTOR5") and allow["args"]==[True]
    assert deny["condition"]==allow["condition"]+" and 1 <= p1:GetQuestUI8AL(p0:GetQuestId())" and deny["args"]==[False]
    return dict(questId=65888,questBattleId=42,status="OPEN",enabled=False,register=[],
                indexCandidate=row["entry"],laneCandidate=dict(seq=5,actor=battle["actorName"],scene=15,confidence="INFERRED"),
                reason="IsAcceptEvent allows ACTOR5 below AL 1 in seq 5 but does not select scene 15.",
                need="Record seq, target, AL and actual prompt at seq 4 hand-in and seq 5 contact.")

def collect():
    raw=SOURCE.read_bytes().replace(b"\r\n",b"\n")
    assert sha(raw)=="ad7600b9160c5b23105e1c0f49eb5677784043e4e4f239aee71c5148784796a3"
    files={}
    for block in raw.decode().split("diff --git ")[1:]:
        paths,mode,old,new,hunk,rows=block.split("\n",5)
        key=new.removeprefix("+++ b/"+BASE)
        path=BASE+key
        assert re.fullmatch(r"(?:\d{5}\.json|register\.json|check_gap_data_3\.py)",key) and key not in files
        assert paths==f"a/{path} b/{path}" and mode=="new file mode 100644" and old=="--- /dev/null"
        body=rows.splitlines(keepends=True)
        assert hunk==f"@@ -0,0 +1,{len(body)} @@" and all(s.startswith("+") for s in body)
        files[key]="".join(s[1:] for s in body)
    assert len(files)==10
    npc,obj,bnpc=map(labels,["ENpcResident","EObjName","BNpcName"])
    assert (bnpc(901),bnpc(3179))==("棱柱礦爬蟲","第六大隊魔導先鋒")
    fixed=[]; checks=empty=0
    for qid in [65589,65665,65748,65888,66039,66391,66894,70127]:
        key=f"{qid}.json"
        d=json.loads(files[key])
        assert d["questId"]==qid and d["e27"]["status"]=="closed" and d["e27"]["registrable"] is False
        story=read(ROOT/f"data/story/scenes/{key}")
        assert story["nativeId"]==d["nativeId"]
        scenes={s["scene"] for s in story["scenes"]}
        for st in d["steps"]:
            for a in st["targetEnpc"]:
                assert a["name"]==npc(a["enpcBaseId"])
                checks+=1
            for a in st["interactions"]:
                aid=a.get("actorId")
                if aid is not None:
                    value=(npc if aid<2000000 else obj)(aid)
                    assert a.get("actorName")==value,(qid,aid,value)
                    checks+=1
                    empty+=int(value is None)
                assert all(p["scene"] in scenes for p in a.get("playPlan") or [])
                assert all(i in scenes for chain in a.get("sceneCandidates") or [] for i in chain)
            for k in st["kills"]:
                nid=k["bnpcNameId"]
                value=bnpc(nid)
                if k["name"] is None:
                    assert value and k["bnpcName"]==value
                    fixed.append((qid,st["seq"],k["bnpcBaseId"],nid))
                    k["name"]=value
                assert k["name"]==value
                checks+=1
        if qid==65888:
            pending=isolate(d,story)
            del files[key]
        else:
            files[key]=dump(d)
    assert fixed==[(65589,4,3566,3179)]*3+[(66039,1,187,901)]*3 and checks==243 and empty==43
    reg=json.loads(files["register.json"])
    assert reg["enabled"] is False and reg["register"]==[]
    reg["blocked"]=[x for x in reg["blocked"] if x["questId"]!=65888]
    reg["quarantined"]=[dict(questId=65888,status="OPEN",reason="QB42 entry sequence 4 vs 5; definition omitted")]
    assert sorted(a["questId"] for a in reg["blocked"])==sorted(int(k[:5]) for k in files if k[0].isdigit())
    files["register.json"]=dump(reg)
    checker="check_gap_data_3.py"
    text,n=re.subn(r'add_argument\("--exd", default="[^"]+"\)','add_argument("--exd", required=True)',files[checker])
    assert n==1
    test='if nm(bname, k["bnpcNameId"]) != k.get("bnpcName"):'
    assert text.count(test)==1
    files[checker]=text.replace(test,'if not (nm(bname, k["bnpcNameId"]) == k.get("bnpcName") == k.get("name")):').replace('kill name %r != sheet %r','kill name or alias mismatch: %r vs sheet %r')
    ast.parse(files[checker])
    patch=""
    for key,body in files.items():
        path=BASE+key
        patch+=f"diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n@@ -0,0 +1,{len(body.splitlines())} @@\n"
        patch+="".join("+"+s for s in body.splitlines(keepends=True))
    assert not re.search(r"(?i)[a-z]:[\\/]",patch)
    return {"gap-data-3.patch":patch,"QB42-OPEN.json":dump(pending)}

if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    assert sys.argv[1:] in ([],["--emit"])
    files=collect()
    files["SHA256SUMS"]="".join(sha(s.encode())+"  "+k+"\n" for k,s in files.items())
    for key,text in files.items():
        path=HERE/key
        if sys.argv[1:]:path.write_text(text,encoding="utf8",newline="\n")
        assert path.read_text(encoding="utf8")==text
    subprocess.run(["git","apply","--check","--no-index","--whitespace=error-all",str(HERE/"gap-data-3.patch")],cwd=ROOT,check=True)
    print(files["SHA256SUMS"])
