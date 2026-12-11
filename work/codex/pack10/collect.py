from pathlib import Path
import json,sys,collections
R=Path(__file__).resolve().parents[3];O=Path(__file__).resolve().parent;sys.path.insert(0,str(R/'tools/job_audit'))
from local_excel import read_sheet
G=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd');S=R/'tools/job_audit/schemas'
doc=json.loads((R/'data/original-client/monster-skills.json').read_text(encoding='utf-8'));ids={a['actionId'] for m in doc['mobs'].values() for a in m['actions']}|{7,351,556,722,834,870,9,1000}
a=read_sheet(G,'Action',S,row_ids=ids);names=read_sheet(G,'BNpcName',None,row_ids={int(k) for k in json.loads((R/'work/e24/mob-action-join.json').read_text(encoding='utf-8'))['mobs']}|{1204,1382,1206,1205})
keys=['Name','Cast100ms','Recast100ms','CastType','EffectRange','XAxisModifier','Range','Omen','OmenAlt','MaxCharges']
rows={str(i):{k:v for k,v in r.items() if k in keys} for i,r in a.rows.items()};(O/'native-actions.json').write_text(json.dumps({'tier':'MEASURED-static','reader':'tools/job_audit/local_excel.py','adaptation':a.adaptation,'sources':a.sources,'rows':rows},ensure_ascii=False,indent=2),encoding='utf-8')
n={str(i):r.get('Name',r.get('Column0','')) for i,r in names.rows.items()};(O/'native-names.json').write_text(json.dumps(n,ensure_ascii=False,indent=2),encoding='utf-8')
print('native actions',len(rows),'adaptation',a.adaptation);print('boss rows',json.dumps({i:rows[str(i)] for i in [351,556,722,834,1000]},ensure_ascii=True))
research=json.loads((R/'work/e25a/research/sastasha.json').read_text(encoding='utf-8'))
print('bossActions shape',type(research['bossActions']).__name__);print('bossActions',json.dumps(research['bossActions'],ensure_ascii=True)[:1600]);print('step0',json.dumps(research['steps'][:1],ensure_ascii=True));print('gimmicks0',json.dumps(next(iter(json.loads((R/'data/original-client/duties/eobj-gimmicks.json').read_text(encoding='utf-8'))['eobjs'].items())),ensure_ascii=True)[:600])
