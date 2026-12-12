from pathlib import Path
import sys,json
WORK=Path(__file__).resolve().parents[2]
if not __debug__:raise RuntimeError("assertions required")
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
short=b.module(HAND/"short-main")
sys.path.insert(0,str(WORK/'systems/solo-round2'))
import native
lv=native.rows('Level',['Object','Territory','Type'])
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([69981]):

    todo=ops['GetTodoArgs']
    assert todo[27]==('EQ',0,2,2) and todo[29][3]=='GetQuestUI8AL'
    assert todo[32:34]==[('LOADK',6,8,0),('RETURN',5,3,0)]
    def flags(name):
        r=ops[name]
        rows=[]
        for i,x in enumerate(r):
            if x[3]!='GetQuestBitFlag16':continue
            assert r[i-8][0]=='LOADK' and r[i-8][2]==8 and r[i-7][3]=='GetQuestUI8AL'
            assert r[i-4][0]=='LE' and r[i+2][0]=='LOADK'
            rows.append((r[i-11][3],r[i+2][2]))
        return rows
    pairs=[(f'ACTOR{j+11}',j)for j in range(1,16)]
    assert flags('IsAnnounce')==pairs and flags('IsAcceptEvent')==pairs[:8]
    accept=ops['IsAcceptEvent']
    start,stop,end=[i for i,x in enumerate(accept)if x[3] in ('SEQ_3','SEQ_4','SEQ_5')]
    for key,j in pairs:
        actor=tab[key]
        assert actor==1040415+j and actor==t[f'QuestListenerParams[{10+j}].Listener']
        assert t[f'QuestListenerParams[{10+j}].ActorSpawnSeq']==3
        level,=[i for i,v in lv.items()if v==dict(Type=8,Territory=956,Object=actor)]
        if j>8:
            pc,again=[i for i,x in enumerate(accept)if x[3]==key]
            assert start<pc<stop<again<end
            assert accept[pc+1][0]=='EQ' and accept[pc+3:pc+5]==[('LOADBOOL',7,1,0),('RETURN',7,2,0)]
        print(key,actor,level,j,'guard' if j<=8 else 'accept-only')
    print('69981',digest,'goal=8 announce=15 guarded=8 direct=7 credit=OPEN')
if not globals().get('n')==69981:raise ValueError('missing source')
