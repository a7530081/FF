"""Check other explicitly exit-like TC object names and anonymous observations for named boss bases."""
from collections import Counter,defaultdict
import gzip
import json
import re
def extra(root,scan,areas,bosses):
    exit_like={k:name for k,(name,) in scan('EObjName',[0]) if name and any(word in name for word in ('出口','出入口','退出點','離開點','出場點','返回點','脫離點'))}
    level=defaultdict(list)
    for k,(z,t,obj,x,y,zc) in scan('Level',[9,5,6,0,1,2]):
        if z in areas and obj in exit_like:level[z].append(dict(row=k,type=t,object=obj,name=exit_like[obj],position=[x,y,zc]))
    obs=defaultdict(Counter);boss=defaultdict(Counter)
    src=root/'work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/all_game_object_observations.jsonl.gz'
    pattern=re.compile(rb'"zone_id"\s*:\s*(\d+)')
    with gzip.open(src,'rb') as stream:
        for line in stream:
            m=pattern.search(line)
            if not m or int(m[1]) not in areas:continue
            r=json.loads(line);z=int(m[1]);obj=int(r.get('base_id') or 0)
            if r['objecttype']=='EventObj' and obj in exit_like:obs[z][obj]+=1
            if r['objecttype']=='BattleNpc' and obj==bosses.get(z):boss[z][int(r.get('nid') or 0)]+=1
    return {z:dict(additionalNamedLevelRows=level[z],observedExitLikeLabels=[dict(object=k,name=exit_like[k],samples=v) for k,v in sorted(obs[z].items())],observedNativeBossIncludingAnonymous=dict(boss[z])) for z in areas}

def append(here,root,scan):
    p=here/'evidence.json'
    data=json.loads(p.read_bytes())
    instances=data['instances']
    zones={r['zone'] for r in instances}
    bosses={r['zone']:r['nativeBoss']['id'] for r in instances if r['nativeBoss']}
    checks=extra(root,scan,zones,bosses)
    for r in instances:r.update(checks[r['zone']])
    p.write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n',encoding='utf8')

if __name__=='__main__':
    from pathlib import Path
    import sys
    here=Path(__file__).resolve().parent
    codex=here.parents[1];root=codex.parents[1]
    sys.path.insert(0,str(codex/'sb-base/tools'))
    from routes import scan
    append(here,root,scan)