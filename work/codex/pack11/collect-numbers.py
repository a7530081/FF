from pathlib import Path
import json,sys
R=Path('.').resolve();O=R/'work/codex/pack11';sys.path.insert(0,str(R/'tools/job_audit'));from local_excel import read_sheet
s=read_sheet(Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd'),'Action',R/'tools/job_audit/schemas',row_ids={141,142,158,110,117})
keys=['Name','Cast100ms','Recast100ms','MaxCharges','ClassJobLevel'];d={'tier':'MEASURED-static','reader':'tools/job_audit/local_excel.py','source':s.sources,'rows':{str(k):{x:v for x,v in row.items() if x in keys} for k,row in s.rows.items()},'traits':{}}
for job in ['brd','blm']:
 data=json.loads((R/f'data/jobs/generated/{job}/traits.json').read_text(encoding='utf-8'));rows=data.get('traits',data.get('rows',[]));print(job,'keys',data.keys(),'sample',str(rows[:1])[:130])
 if isinstance(rows,list):
  for row in rows:
   if row.get('sheet',{}).get('level')==84:d['traits'].setdefault(job,[]).append(row)
(O/'native-numbers.json').write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8');print('action rows',len(s.rows),'trait matches',{k:len(v) for k,v in d['traits'].items()})
