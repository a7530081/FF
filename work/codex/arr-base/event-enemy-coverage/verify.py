"""Verify B5 native listener identities and retain ambiguous windows without enabling runtime spawning."""
from pathlib import Path
from collections import Counter
import json
import sys
import subprocess
from audit import inventory

here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve()
assert root.is_relative_to(here.parent) and (root/'.git').is_dir()
records=json.loads(Path(sys.argv[2]).read_bytes())
rows=inventory(root)
assert json.loads((here/'quests.json').read_bytes())==rows
out=[];stats=Counter()
for quest in rows:
    q=quest['id']; steps={s['seq']:s for s in records[str(q)]['steps']}
    found=[]
    for st in quest['steps']:
        seq=st['seq']; kills=steps[seq].get('kill',[])
        for m in st['members']:
            lvl=m['level'];base=m['base']
            native={r['index']:r for k in kills if k['bnpcBaseId']==base for r in k.get('rawListenerRows',[])
                    if r.get('conditionType')==3 and r.get('conditionValue')==lvl and r.get('listener')==base}
            hints=sorted({(r.get('actorSpawnSeq'),r.get('actorDespawnSeq')) for r in native.values()})
            ids=[r for r in m['groups'] if r['kind']=='event-enemy']
            projection=sorted({(r['name'],r['territory']) for r in ids},key=str)
            flags=[]
            if not native:flags.append('no-exact-native-listener')
            if len(hints)>1:flags.append('multiple-native-windows')
            if not ids:flags.append('no-named-event-group')
            if len(projection)>1:flags.append('conflicting-named-group')
            if m['unnamed']:flags.append('unnamed-placement')
            if st['talkTargets']:flags.append('talk-targets-on-same-step')
            if m['definitionRows']>1 or len(ids)>1:flags.append('repeated-definition-or-group')
            if m['catalogName'] not in (None,0) and ids and all(n!=m['catalogName'] for n,_ in projection):flags.append('name-conflict')
            row=dict(seq=seq,level=lvl,base=base,rawListenerIndices=sorted(native),rawWindows=hints,
                     namedGroups=projection,flags=flags,respawn=None)
            found.append(row);stats.update(flags);stats['uniqueQuestSeqBaseLevel']+=1
            if native:stats['withExactNativeListener']+=1
            if native and len(hints)==1 and len(projection)==1 and not m['unnamed']:stats['singleWindowAndNamedGroup']+=1
    out.append(dict(id=q,stations=quest['stations'],rows=found))
    stats['withSteps' if found else 'withoutSteps']+=1
result=dict(checkout=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD']).decode().strip(),quests=len(rows),counts=stats,rows=out)
(here/'verification.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8',newline='\n')
print(dict(stats))

