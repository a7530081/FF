"""Static branch tracing for native quest predicates. Does not invoke client Lua, host calls or a game process."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import re
import sqlite3
import subprocess
import sys

HERE=Path(__file__).resolve().parent
CODEX=HERE.parents[1];ROOT=CODEX.parents[1]
sys.path[:0]=[str(CODEX/'sb-base/tools'),str(ROOT/'tools/story')]
from routes import scan
from luab_decode import parse,decode_ins,iter_protos

def read(path):return json.loads(path.read_bytes())
def sha(raw):return hashlib.sha256(raw).hexdigest()
def methods(top):
    result={}
    for fn in iter_protos(top):
        for pc,w in enumerate(fn.code):
            op,a,b,c=decode_ins(w)
            if op!='SETTABLE' or b<256 or not pc:continue
            prev=decode_ins(fn.code[pc-1])
            if prev[0]=='CLOSURE' and prev[1]==c:
                name=fn.consts[b-256]
                assert name not in result
                result[name]=fn.protos[prev[2]]
    return result

def trace(fn, binding, seq, family, args, unused):
    # Trace only the branch reachable for the target sequence. Reject an unfamiliar
    # opcode or accessor, and keep the PC of every comparison, vararg read, and return.
    values={0:'self',1:'actor',2:unused,3:family}
    defines={'DIRECTOR_RESULT_ID_INSTANCE_CONTENT':'native-instance-family','QUESTBATTLE0':binding['content']}
    def rk(x):return fn.consts[x-256] if x>=256 else values[x]
    pc=0;proof=[]
    for _ in range(len(fn.code)+1):
        op,a,b,c=decode_ins(fn.code[pc])
        hop=pc+1
        if op=='SELF':
            getter=rk(c);assert getter in ('GetQuestId','GetQuestSequence')
            values[a]=getter;values[a+1]=values[b]
        elif op=='CALL':
            getter=values[a]
            assert c==2 and ((getter=='GetQuestId' and b==2 and values[a+1]=='self') or
                 (getter=='GetQuestSequence' and b==3 and values[a+1]=='actor' and values[a+2]==binding['quest']))
            values[a]=binding['quest'] if getter=='GetQuestId' else seq
        elif op=='MOVE':values[a]=values[b]
        elif op=='LOADK':values[a]=fn.consts[b]
        elif op=='GETTABLE':
            key=rk(c)
            assert values[b]=='self'
            values[a]=int(key[4:]) if re.fullmatch(r'SEQ_\d+',key) else defines[key]
        elif op=='EQ':
            proof.append([pc,'comparison'])
            if (rk(b)==rk(c))!=bool(a):hop+=1
        elif op=='JMP':hop+=b
        elif op=='VARARG':
            assert b==2
            values[a]=args[0] if args else None
            proof.append([pc,'only-first-vararg'])
        elif op=='LOADBOOL':
            values[a]=bool(b)
            if c:hop+=1
        elif op=='RETURN':
            assert b==2 and type(values[a]) is bool
            return values[a],proof+[[pc,'predicate-return']]
        else:raise AssertionError((pc,op))
        pc=hop
    raise AssertionError('loop or unsupported predicate')

def main():
    bindings=read(HERE.parent/'director-families/bindings.json')
    older={(r['quest'],r['content']):r for r in read(HERE.parent/'director-families/evidence.json')}
    assert len(bindings)==33
    root=ROOT.parent/'nj4h96'
    results=[];shapes=Counter();nchecks=0
    for b in bindings:
        q=b['quest'];scene=read(ROOT/f'data/story/scenes/{q}.json')
        src=scene['source'];raw=(root/src['raw']).read_bytes()
        assert sha(raw)==older[q,b['content']]['sha256'] and len(raw)==src['bytes']
        attached=methods(parse(raw));fn=attached['IsAcceptDirectorResult'];assert fn.nparams==4 and fn.is_vararg==3
        extra=sorted(k for k in attached if re.search('win|lose|retry|return|fail|cancel|clear|success|restart|director|terminate|abandon',k,re.I))
        assert extra==['IsAcceptDirectorResult']
        constset={c for c in fn.consts if isinstance(c,str)}
        shape='also-tests-other-dungeon-stages' if 'GetQuestBitFlag8' in constset else 'single-stage'
        shapes[shape]+=1
        cfc=b['cfc'];stage=b['sequence'];content=b['content'];d='native-instance-family'
        first,baseTrace=trace(fn,b,stage,d,[content],'unused')
        assert first
        for condition in ('won','lost','cancelled','returned','retry',None):
            match,detail=trace(fn,b,stage,d,[content,condition],condition)
            assert match and detail==baseTrace
            nchecks+=1
        for seq,family,args in [(stage,'other',[content]),(stage,d,[content+100000]),(stage,d,[]),(253,d,[content])]:
            assert trace(fn,b,seq,family,args,None)[0] is False
            nchecks+=1
        cancel=[dict(method=k,path=f.path,pc=pc) for k,f in attached.items() for pc,word in enumerate(f.code)
                if (u:=decode_ins(word))[0]=='SELF' and u[3]>=256 and f.consts[u[3]-256]=='CancelEventScene']
        results.append(dict(**b,script=src['gamePath'],sha256=sha(raw),proto=fn.path,paramCount=fn.nparams,
                shape=shape,opcodeCount=len(fn.code),selectedBranch=baseTrace,relatedAttachedMethods=extra,
                sceneCancellationCalls=cancel,otherDungeonBitCheckOutsideTarget='GetQuestBitFlag8' in constset))
    phase={int(v):k for n,(k,v) in scan('DirectorSystemDefine',[0,1]) if k}
    assert phase=={0:'SEQ_INITIALIZE',254:'SEQ_GAME_RESULT',255:'SEQ_TERMINATE'}
    db=sqlite3.connect((root/'index/assets.sqlite').as_uri()+'?mode=ro',uri=True)
    gp='game_script/system/director.luab'
    (rawPath,)=db.execute('select raw from assets where kind=? and game_path=?',('luac',gp)).fetchone()
    indexed=db.execute("select count(*) from assets where kind='luac' and game_path is not null and (game_path like 'game_script/content/%' or game_path like 'game_script/system/%')").fetchone()[0]
    related=[]
    for path,rel in db.execute("select game_path,raw from assets where kind='luac' and (game_path like 'game_script/content/%' or game_path like 'game_script/system/%') order by game_path"):
        rawGame=(root/rel).read_bytes();script=parse(rawGame)
        itsMethods=methods(script)
        names=sorted(n for n in itsMethods if re.search(r'director|result|success|fail|retry|restart|victory|retire|abandon|OnSequence|OnSynchronize',n,re.I))
        related.append(dict(gamePath=path,sha256=sha(rawGame),relatedCallbacks=names))
    db.close()
    raw=(root/rawPath).read_bytes()
    system=methods(parse(raw));assert set(system)=={'OnSynchronize','OnSequence'}
    for f in system.values():assert [decode_ins(i) for i in f.code]==[('RETURN',0,1,0)]
    controls={i:t for i,(t,) in scan('Addon',[0]) if i in (5662,5663,5664,5665,5666,5667,5668)}
    assert controls[5663]=='重新挑戰' and controls[5664]=='從中途繼續挑戰'
    target='solo_director_phase.py';source=(HERE/'phase.py').read_text(encoding='utf8').splitlines()
    patch=['diff --git a/'+target+' b/'+target,'new file mode 100644','--- /dev/null','+++ b/'+target,f'@@ -0,0 +1,{len(source)} @@',*['+'+s for s in source]]
    p=HERE/'phase.patch';p.write_bytes(('\n'.join(patch)+'\n').encode())
    with TemporaryDirectory(dir=HERE) as temp:
        subprocess.run(['git','init','-q'],cwd=temp,check=True)
        for flag in (['--check'],[]):subprocess.run(['git','apply',*flag,str(p)],cwd=temp,check=True)
        sys.path.insert(0,temp)
        from solo_director_phase import describe_phase
        supported={b['cfc'] for b in bindings}
        phaseChecks=0
        for cfc in supported:
            for val,label in phase.items():
                assert describe_phase(cfc,val,supported,namespace="DirectorSystemDefine") is None
                assert describe_phase(cfc,val,supported,namespace="DirectorSystemDefine",enabled=True).native_label==label
                phaseChecks+=2
            for bad in (1,-1,256,True,'254'):
                assert describe_phase(cfc,bad,supported,namespace="DirectorSystemDefine",enabled=True) is None
                phaseChecks+=1
            assert describe_phase(cfc,255,supported,namespace='QuestSystemDefine',enabled=True) is None
            phaseChecks+=1
        assert describe_phase(-1,254,supported,namespace="DirectorSystemDefine",enabled=True) is None
    data=dict(instances=results,predicateTraces=nchecks,phaseChecks=phaseChecks+1,shapes=dict(shapes),
              directorSystemDefine=phase,commonDirector=dict(gamePath=gp,sha256=sha(raw),functions={name:dict(proto=f.path,bytecode=['RETURN 0 1 0']) for name,f in system.items()}),
              addonRows=controls,indexedNamedContentAndSystemScripts=indexed,namedScope=related,questSceneCancelCalls=sum(len(r['sceneCancellationCalls']) for r in results))
    (HERE/'verified.json').write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
    print(nchecks,phaseChecks+1,shapes,data['questSceneCancelCalls'])
if __name__=='__main__':main()
