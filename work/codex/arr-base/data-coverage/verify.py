"""Match incomplete ToDos to native Level rows; report typed boundaries without choosing an unobserved transition."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
from audit import inventory, read

here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve();raw=Path(sys.argv[2])
assert root.is_relative_to(here.parent) and (root/'.git').is_dir()
rows=inventory(root,raw);assert rows==read(here/'quests.json')
descriptors=[];by_kind=Counter();existing={}
for r in rows:
    by_kind[r['category']]+=1
    existing[r['id']]={'priorReasons':r['historicalReasons'],'stillInGeneratedGates':[g for g in r['historicalReasons'] if g in r['currentGates']],
                       'otherGeneratedGates':[g for g in r['currentGates'] if g not in r['historicalReasons']],'installed':r['installed']}
    for s in r['unknownSteps']:
        q=r['id'];n=read(root/s['nativeObjectiveFile'])
        matches=[(i,t) for i,t in enumerate(n['objectives']['todos']) if t['completesSeq']==s['seq']]
        assert len(matches)==1
        i,t=matches[0];area,=s['area'];native,=t['levelDetails']
        assert all(native[k]==v for k,v in area.items()) and t['levels']==[area['levelId']]
        assert [t['text']]==s['text']
        listeners=[a for step in n['objectives']['sequences'] if step['seq']==s['seq'] for a in step['listeners']]
        descriptors.append(dict(quest=q,seq=s['seq'],todoIndex=t['index'],file=s['nativeObjectiveFile'],selector=f'/objectives/todos/{i}',
            territory=area['territoryId'],level=area['levelId'],levelType=area['levelType'],object=area['object'],position=area['position'],
            sheetRadius=area['radius'],emotes=s['emoteIds'] or [],text=t['text'],listeners=listeners,targets=t['targets'],
            admission=False,measuredTrigger=None))
assert {(r['quest'],r['seq'],r['territory'],r['level'],tuple(r['emotes'])) for r in descriptors}=={
    (66280,1,152,4323366,(22,)),(66282,2,212,10107837,()),(66053,2,212,10107832,())}
out=dict(checkout=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD']).decode().strip(),population=len(rows),
         categories=by_kind,generatedGateComparison=existing,unknownDescriptors=descriptors)
(here/'verification.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(len(rows),len(descriptors),dict(by_kind))

