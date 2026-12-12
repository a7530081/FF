"""Build additive trial patch proposals and replay the added modules on an isolated Git index."""
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import runpy
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ARR=HERE.parent
ROOT=ARR.parents[2]
G=['git','-c','safe.directory='+ROOT.as_posix()]
TARGET='tools/quest-trials'
LAYERS={'k2':'12-kill-k2','emote':'13-emote','event_npc':'14-event-npc'}


def rules(key):
    source=json.loads((ARR/LAYERS[key]/'audit.json').read_bytes())
    if key=='k2':
        groups=defaultdict(list)
        for row in source['rows']:
            b=row.get('nativeBranch')
            if b:
                groups[b['quest'],b['seq']].append({k:b[k] for k in ('actor','counter','minimum','atOrAboveReturns','belowRequiresBitFalse','belowBitTrueReturns','belowBitFalseReturns')})
        return [dict(enabled=False,quest=q,seq=s,targets=t) for (q,s),t in groups.items()]
    if key=='emote':
        return [dict(enabled=False,quest=r['quest'],seq=r['seq'],emotes=r['emotes'],targets=r['targets']) for r in source if r['targets']]
    return [dict(enabled=False,quest=r['questId'],seq=r['seq'],territory=r['territory'],actor=r['npc'],level=r['catalogLevel']) for r in source]


def addition(name, contents):
    lines=contents.splitlines()
    return (f'diff --git a/{name} b/{name}\nnew file mode 100644\n--- /dev/null\n+++ b/{name}\n@@ -0,0 +1,{len(lines)} @@\n'
            + ''.join('+'+s+'\n' for s in lines))


def cases(key, r, f):
    event={'quest':r['quest'],'seq':r['seq']}
    if key=='k2':
        for t in r['targets']:
            event.update(actor=t['actor'],bits={},variables={})
            assert f(r,event) is None
            event['variables'][t['counter']]=t['minimum']
            assert f(r,event) is None
            r['enabled']=True
            assert f(r,event) is False
            event['variables'][t['counter']]-=1
            assert f(r,event) is None
            for bit in (False,True):
                event['bits'][str(t['belowRequiresBitFalse'])]=bit
                assert f(r,event) is (not bit)
            assert f(r,dict(event,seq=-2)) is None
            r['enabled']=False
        return
    a = r['actor'] if key=='event_npc' else r['targets'][0]
    t = r.get('territory',140)
    entity=dict(base=a,instance=141,kind='ENpc',territory=t,level=r.get('level',0))
    event.update(territory=t,targetInstance=141,visibleInstances=[entity])
    if key=='emote':
        event['emote']=r['emotes'][0]
    def invoke(e):
        return f(r,e,set()) if key=='emote' else f(r,e)
    assert invoke(event) is None
    r['enabled']=True
    assert invoke(event)==a
    for changed in (dict(seq=-1),dict(quest=0),dict(territory=t+1),dict(targetInstance=142),
                    dict(visibleInstances=[]),dict(visibleInstances=[entity,entity]),dict(visibleInstances=[dict(entity,kind='BNpc')])):
        assert invoke(dict(event,**changed)) is None
    if key=='emote':
        assert invoke(dict(event,emote=0)) is None and f(r,event,{a}) is None
    else:
        assert invoke(dict(event,visibleInstances=[dict(entity,level=0)])) is None
    r['enabled']=False


def test(key, base):
    rows=rules(key)
    prefix=TARGET+'/'+key
    code=(HERE/'source'/f'{key}.py').read_text(encoding='utf-8-sig')
    files={prefix+'.py':code,prefix+'.json':json.dumps(rows,ensure_ascii=False,indent=2)}
    patch=HERE/f'{key}.patch'
    patch.write_text(''.join(addition(n,c) for n,c in files.items()),encoding='utf-8',newline='\n')
    with TemporaryDirectory(dir=HERE) as td:
        repo=Path(td)/'isolated'
        subprocess.run(G+['clone','--quiet','--shared','--no-checkout',str(ROOT),str(repo)],check=True)
        git=G+['-C',str(repo)]
        subprocess.run(git+['read-tree',base],check=True)
        subprocess.run(git+['apply','--cached','--check',str(patch)],check=True)
        subprocess.run(git+['apply','--cached',str(patch)],check=True)
        for name in files:
            contents=subprocess.check_output(git+['show',':'+name])
            local=repo/name
            local.parent.mkdir(parents=True,exist_ok=True)
            local.write_bytes(contents)
        evaluate=runpy.run_path(str(repo/(prefix+'.py')))['evaluate']
        actual=json.loads((repo/(prefix+'.json')).read_bytes())
        assert actual==rows and all(r['enabled'] is False for r in actual)
        for row in actual:
            cases(key,row,evaluate)
        assert all(r['enabled'] is False for r in actual)
        result=dict(base=subprocess.check_output(git+['rev-parse',base]).decode().strip(),layer=key,records=len(actual),
                    proposedTargets=list(files),appliedInIsolatedIndex=True,closedByDefault=True,
                    verified='逐列檢查預設關閉、選定列開啟、錯誤輸入拒絕與原生資料邊界；未做原版前端接線及實機。')
        (HERE/f'{key}-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(key,len(actual),result['base'])


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--base',required=True)
    parser.add_argument('layers',nargs='+',choices=list(LAYERS))
    args=parser.parse_args()
    for name in args.layers:
        test(name,args.base)
