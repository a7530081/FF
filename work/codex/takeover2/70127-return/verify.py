"""Static verification only. Never execute lane code or write to the main tree."""
import ast,difflib,hashlib,json,re,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent
R=H.parents[3]
N=H.name
L=R/"work/e27/lanes"/N
def git(*args,stdin=None):
    return subprocess.run(["git",*args],cwd=R,input=stdin,stdout=subprocess.PIPE,check=True).stdout.decode("utf8").replace("\r\n","\n")
def sha(b):return hashlib.sha256(b).hexdigest()
def show(path):return git("show","6b6b0b52:"+path)
def diff(path,before,after):
    a="a/"+path
    b="b/"+path
    header="diff --git "+a+" "+b+"\n"
    if not before:
        a="/dev/null"
        header+="new file mode 100644\n"
    return header+"".join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),a,b,n=2)).replace("\n \n","\n\n")
def verify(src,payload,extra):
    assert __debug__
    assert not re.search(r'(?im)^\+.*[a-z]:[\\/]',payload)
    targets=re.findall(r"(?m)^\+\+\+ b/(\S+)$",payload)
    assert len(targets)==len(set(targets)) and targets
    assert all(not p.startswith("/") and ".." not in p.split("/") and "\\" not in p for p in targets)
    raw=payload.encode()
    git("apply","--check","--whitespace=error","-",stdin=raw)
    out=dict(lane=N,live=False,integrated=False,base="c8be4ac6",sourceSha256LF=sha(src.encode()),patchSha256LF=sha(raw),targets=targets,checks=extra)
    for f,b in [("proposal.patch",raw),("verified.json",(json.dumps(out,indent=2)+"\n").encode())]:
        if sys.argv[1:]==["--emit"]:(H/f).write_bytes(b)
        else:assert (H/f).read_bytes().replace(b"\r\n",b"\n")==b
    print(N,len(targets),sha(raw))
h=R/Path("work/codex/expansion-handoff")
w=h.parent
sys.path.insert(0,str(h/'duty-batch'))
import verify as b
read=b.read
a=b.module(h/'quest-reward-quality-audit')
q={k:v[1] for k,v in a.proposals().items()}
import gzip
m=b.module(w/'sb-base/68005-intro')
u=m.u

n=70127
z=read(R/Path("data/story/scenes/70127.json"))
assert z["source"]["raw"]=="raw/luac/ffxiv/0b0000/d851d7a7_0_0000017c8180.luac"
raw=(m.ARCH/z["source"]["raw"]).read_bytes()
ops={k:u.instructions(f) for k,f in m.registered(raw).items()}
t=u.native('Quest',{n})[n]
tab=u.params(t,"QuestParams",50,"ScriptArg")

a=ops["IsAcceptEvent"]
d=ops["IsAcceptDirectorResult"]
s=ops["OnScene00002"]
assert [s[i][3]for i in (29,30)]==["YesNoQuestBattle","QUESTBATTLE0"] and s[31:34]==[("LOADBOOL",8,1,0),("CALL",5,4,2),("EQ",0,5,False)]
assert [d[i][3] for i in (6,11,14)]==["SEQ_1","DIRECTOR_RESULT_ID_INSTANCE_CONTENT","QUESTBATTLE0"]
assert [d[i] for i in (7,12,15)]==[("EQ",0,6,8),("EQ",0,3,10),("EQ",0,8,10)]
assert all(d[i]==("JMP",0,19,0) for i in (8,13,16)) and d[17:20]==[("LOADBOOL",10,1,0),("RETURN",10,2,0),("LOADBOOL",8,0,0)]
assert [a[i][3] for i in (59,62,65,68,70,73)]==["SEQ_2","BASE_ID_TERRITORY_TYPE","OBJ_KIND_PC","GetCurrentTerritoryType","TERRITORYTYPE1","GetQuestBitFlag8"]
assert [a[i] for i in (60,63,66,71)]==[("EQ",0,6,7),("EQ",0,3,7),("EQ",0,2,7),("EQ",0,7,8)]
assert [a[i][2] for i in (61,64,67,72)]==[86,238,83,238]
assert a[75:82]==[("LOADK",11,1,0),("CALL",8,4,2),("EQ",1,8,False),("JMP",0,80,0),("LOADBOOL",8,0,1),("LOADBOOL",8,1,0),("RETURN",8,2,0)]
assert a[83:85]==[("LOADBOOL",7,1,0),("RETURN",7,2,0)] and a[238]==("LOADBOOL",7,0,0)
assert t["QuestListenerParams[6].Listener"]==5020000 and t["QuestListenerParams[6].ActorSpawnSeq"]==2
assert [tab[k] for k in ("QUESTBATTLE0","TERRITORYTYPE0","TERRITORYTYPE1")]==[5063,1068,155]
assert u.native("InstanceContent",{5063})[5063]["Column8"]==885
cf=u.native("ContentFinderCondition",{885})[885]
assert [cf["Column"+str(i)] for i in (1,2,3)]==[1068,1,5063]
doc=dict(quest=n,enabled=False,register=[],rawSha256=sha(raw),sourceScene=2,promptPc=29,
    result=dict(stage=1,family=d[11][3],content=5063,cfc=885,area=1068,pc=[6,11,14]),
    returnEvent=dict(stage=2,listener=5020000,slot=6,player=dict(area=155,bitIndex=1,bitExpected=False),
        nonPlayer="native callback true at PC83; no credit from this alone",pc=[59,62,65,68,70,73,75,77,83]))
payload=diff("data/original-client/quests/proposals/70127-return.json","",json.dumps(doc,indent=2)+"\n")
verify(show("data/story/scenes/70127.json"),payload,doc)
