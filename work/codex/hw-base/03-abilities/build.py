"""Produce ten disabled HW rule proposals, validating every quest against the local native projection."""
from pathlib import Path
from collections import Counter
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
HERE=Path(__file__).resolve().parent
HW=HERE.parent
ROOT=HW.parents[2]
LAYERS=['scene-order','eobj','event-enemy','quest-battle','instance-duty','data','kill-binding','kill-k2','emote','event-npc']
def read(p):return json.loads(p.read_bytes())
def add(path,text):
    ls=text.splitlines()
    return f'diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n@@ -0,0 +1,{len(ls)} @@\n'+''.join('+'+l+'\n' for l in ls)
def rules(q):
    n=q['id'];raw=read(ROOT/f'data/story/quests/quests/{n}.json')
    out={k:[] for k in LAYERS}
    assert q['previous']==[p['id'] for p in raw['requirements']['previousQuests']]
    out['data']=[dict(previous=q['previous'],join=q['join'])]
    for role,scenes in q['sceneAnchors'].items():
        if scenes:out['scene-order'].append(dict(role=role,candidates=scenes))
    for b in q['questBattles']:out['quest-battle'].append(dict(content=b['id'],territories=b['territories']))
    for d in q['duties']:out['instance-duty'].append(dict(content=d['cfc'],territories=[d['territory']]))
    for t in q['todos']:
        s=t['seq']; ps=t['placements']
        rt=next(r for r in raw['objectives']['todos'] if r['index']==t['index'])
        assert rt['completesSeq']==s and set(rt['levels'])==set(t['levels'])
        kinds={}
        for a in t['target']:kinds.setdefault(a['kind'],set()).add(a['id'])
        for key,kind in [('eobj','EObj'),('event-npc','ENpcResident')]:
            ids=kinds.get(kind,set())
            if key=='event-npc':
                ids={v for v in ids if any(r['Listener']==v and (r['ActorSpawnSeq'] or r['ActorDespawnSeq']) for r in q['listeners'])}
            if ids:out[key].append(dict(seq=s,targetBases=sorted(ids),placements=[p for p in ps if p['base'] in ids and p['type']==(45 if kind=='EObj' else 8)],todo=t['index']))
        enemy=kinds.get('BNpcBase',set())
        if enemy:
            item=dict(seq=s,todo=t['index'],bases=sorted(enemy),territories=sorted({p['territory'] for p in ps}),
                      enemyPlacements=[p['level'] for p in ps if p['type']==9 and p['base'] in enemy])
            out['event-enemy'].append(item);out['kill-binding'].append(dict(item,required=t['qty']))
            if kinds.get('ENpcResident'):out['kill-k2'].append(dict(seq=s,todo=t['index'],enemy=sorted(enemy),talk=sorted(kinds['ENpcResident'])))
    for entry in out['instance-duty']:
        entry['sequences']=[t['seq'] for t in q['todos'] if t['seq'] is not None and any(a['id']==5010000 for a in t['target']) and {p['territory'] for p in t['placements']}==set(entry['territories'])]
    # Audit player-emote declarations independently. Animation names alone cannot certify user input.
    for p in q['params']:
        if 'EMOTE' in p['instruction']:out['emote'].append(dict(symbol=p['instruction'],value=p['value'],playerAction=None))
    return out
def main():
    qs=read(HW/'abilities/quests.json')
    allrows={q['id']:rules(q) for q in qs}
    assert len(qs)==len(allrows)==138
    summary={}
    patchfiles=[]
    for i,l in enumerate(LAYERS,1):
        rows=[dict(quest=n,ability=l,enabled=False,records=v[l]) for n,v in allrows.items()]
        jsontext=json.dumps(rows,ensure_ascii=False,separators=(',',':'))+'\n'
        p=HERE/f'{i:02}-{l}.patch'; target='tools/hw-quest-observations/'
        content=add(target+l+'.json',jsontext)
        if i==1:content=add(target+'observation.py',(HERE/'observation.py').read_text('utf-8-sig'))+content
        p.write_text(content,encoding='utf8',newline='\n');patchfiles.append(p)
        summary[l]=dict(surveyed=138,candidateQuests=sum(bool(r['records']) for r in rows),records=sum(len(r['records']) for r in rows),patch=p.name)
    # Apply the complete proposal chain to a clean independent index at the requested latest baseline.
    g=['git','-c','safe.directory='+ROOT.as_posix()]
    with TemporaryDirectory(dir=HERE) as tmp:
        repo=Path(tmp)/'private'
        def call(args,cwd):return subprocess.check_output(g+args,cwd=cwd)
        call(['clone','--quiet','--shared','--no-checkout',str(ROOT),str(repo)],HERE)
        base=call(['rev-parse',sys.argv[1]+'^{commit}'],repo).decode().strip()
        call(['read-tree',base],repo)
        for p in patchfiles:
            call(['apply','--cached','--check',p],repo)
            call(['apply','--cached',p],repo)
        mod={}
        exec(compile(call(['show',':tools/hw-quest-observations/observation.py'],repo),'<isolated proposal>','exec'),mod)
        observe=mod['observe']
        for l in LAYERS:
            rows=json.loads(call(['show',':tools/hw-quest-observations/'+l+'.json'],repo)); assert len(rows)==138
            matched=0
            for r in rows:
                e=dict(quest=r['quest'],session='fixture')
                assert observe(r,e) is None
                r['enabled']=True
                for rec in r['records']:
                    if l=='data': e['completed']=rec['previous']
                    elif l=='scene-order':e.update(natural=True,role=rec['role'],scene=rec['candidates'][0])
                    elif l in ('quest-battle','instance-duty') and rec['territories'] and (l=='quest-battle' or rec['sequences']):e.update(outcome='victory',content=rec['content'],territory=rec['territories'][0],seq=rec.get('sequences',[None])[0])
                    elif l in ('eobj','event-npc') and rec['placements']:
                        a=rec['placements'][0];e.update(seq=rec['seq'],base=a['base'],placement=a['level'],territory=a['territory'])
                    elif l=='kill-k2':e.update(seq=rec['seq'],actor=rec['talk'][0],base=rec['enemy'][0],deathTrace='d',talkTrace='t')
                    elif l in ('kill-binding','event-enemy') and rec['enemyPlacements']:e.update(seq=rec['seq'],base=rec['bases'][0],territory=rec['territories'][0],placement=rec['enemyPlacements'][0],deathTrace='d')
                    else:continue
                    assert observe(r,e)=='consistent-observation' and observe(r,dict(e,quest=0)) is None
                    matched+=1
            summary[l]['positiveReplays']=matched
        print(base,summary)
    (HERE/'verification.json').write_text(json.dumps(dict(base=base,layers=summary),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
