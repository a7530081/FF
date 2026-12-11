from pathlib import Path
import json,re
O=Path(__file__).resolve().parent
j=json.loads((O/'scan-findings.json').read_text(encoding='utf-8'));manifest=json.loads((O/'manifest.local.json').read_text(encoding='utf-8'))
by={x['path']:x for x in j['findings']}
for f in manifest:
 p=f['path'];name=Path(p).name.lower()
 if Path(p).suffix.lower() in {'.pem','.key','.pfx','.p12'} or name in {'.env','id_rsa','id_ed25519'} or re.search(r'(?:session|credential|password|secret|token)[_-].*\.(?:json|txt|env|config)$',name):
  if p not in by:by[p]={'path':p,'types':[],'bytes':f['bytes'],'complete':False}
  if 'sensitive-filename' not in by[p]['types']:by[p]['types'].append('sensitive-filename')
j['findings']=sorted(by.values(),key=lambda x:x['path'])
j['filename_review']='Filename-only candidates added; no contents opened for these additional hits.'
(O/'scan-findings.json').write_text(json.dumps(j,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'scan_findings_files':len(j['findings']),'filename_candidates':sum('sensitive-filename' in x['types'] for x in j['findings'])}))

large=[{'path':f['path'],'bytes':f['bytes'],'over_100MB':f['bytes']>100_000_000} for f in manifest if f['bytes']>50_000_000]
(O/'large-files.json').write_text(json.dumps(large,ensure_ascii=False,indent=2),encoding='utf-8')
