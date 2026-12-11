from pathlib import Path
import json,re,ast
R=Path('D:/Download/remake');O=R/'work/codex/data-inventory'
p=O/'source-audit.py';s=p.read_text(encoding='utf-8-sig');needle="source={}; refs=[]";s=s.replace(needle,"paths += [str(p.relative_to(R)).replace('\\\\','/') for p in (R/'work/original-client-run').glob('*.py')]\npaths = list(dict.fromkeys(paths))\nsource={}; refs=[]");p.write_text(s,encoding='utf-8')
# Inspect only selected config/data headers; preserve keys and recognized provenance paths, no text values.
files=list((R/'config').rglob('*.json'))
for folder in ['data/jobs/curated','data/jobs/spec-rotations','data/original-client','data/original-client/store','data/original-client/mounts','data/original-client/weather','data/original-client/opening','data/territories','data/story','data/reference','data/ui']:
 files+=list((R/folder).glob('*.json'))[:8]
rows=[]
for p in files:
 raw=p.open('rb').read(12000).decode('utf-8-sig',errors='replace')
 keys=list(dict.fromkeys(re.findall(r'"([^"\r\n]{1,60})"\s*:',raw)))[:18]
 sources=list(dict.fromkeys(re.findall(r'(?:tools|work)/[A-Za-z0-9_./-]+\.(?:py|ps1|sh)',raw)))
 rows.append({'file':p.relative_to(R).as_posix(),'source_tool_mentions':sources,'manual_rule_marker':bool(re.search(r'curated|manual|hand.written|手寫|人工|規約|手工',raw,re.I)),'generated_marker':bool(re.search(r'generated|generator|產生|生成',raw,re.I))})
(O/'header-evidence.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
# AST call names only around the suspicious token lines: no literals printed.
store=[]
for filename in ['test_store_host.py','test_store_overlay.py','store_web.py']:
 p=R/'work/original-client-run'/filename;tree=ast.parse(p.read_text(encoding='utf-8-sig'))
 for n in ast.walk(tree):
  if isinstance(n,ast.Call):
   def call_name(func):
    if isinstance(func,ast.Name):return func.id
    if isinstance(func,ast.Attribute):return call_name(func.value)+'.'+func.attr
    if isinstance(func,ast.Call):return call_name(func.func)
    return '<expression>'
   call=call_name(n.func)
   if any(k in call.lower() for k in ['token','secret','session','arg','server','http']):
    store.append({'file':'work/original-client-run/'+filename,'line':n.lineno,'call_kind':call})
(O/'store-call-kinds.json').write_text(json.dumps(store,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'headers':len(rows),'store_call_kinds':len(store)}))
