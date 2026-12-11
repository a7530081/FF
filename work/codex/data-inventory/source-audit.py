import json,re,ast,collections,os
from pathlib import Path
R=Path(__file__).resolve().parents[3];O=Path(__file__).resolve().parent
paths=(O/'source-files.local.txt').read_text(encoding='utf-8-sig').splitlines()
paths += [str(p.relative_to(R)).replace('\\','/') for p in (R/'work/original-client-run').glob('*.py')]
paths = list(dict.fromkeys(paths))
paths += [str(p.relative_to(R)).replace('\\','/') for p in (R/'work/original-client-run').glob('*.py')]
paths = list(dict.fromkeys(paths))
paths += [str(p.relative_to(R)).replace('\\','/') for p in (R/'work/original-client-run').glob('*.py')]
paths = list(dict.fromkeys(paths))
source={}; refs=[]
pat=re.compile(r'''["']([^"'\r\n]{1,240})["']''')
for p in paths:
 if Path(p).suffix.lower() not in {'.py','.cs','.ps1','.sh','.cmd','.csproj'}:continue
 try:s=(R/p).read_text(encoding='utf-8-sig')
 except (OSError,UnicodeError):continue
 source[p]=s
 lines=s.splitlines()
 for i,line in enumerate(lines):
  literals=pat.findall(line); norm=line.replace('\\\\','/').replace('\\','/')
  targets=set()
  for lit in literals:
   v=lit.replace('\\\\','/').replace('\\','/')
   m=re.search(r'(?:^|/)((?:data|config|state)(?:/[A-Za-z0-9_./{}%-]+)?)',v)
   if m:targets.add(m.group(1).rstrip('/'))
  # Literal path composition; no runtime execution. Keep only plausible path fragments.
  for j,lit in enumerate(literals):
   if lit in {'data','config','state'}:
    parts=[lit]
    for v in literals[j+1:]:
     if re.fullmatch(r'[A-Za-z0-9_./{}%-]+',v) and v not in {'r','w','a','utf-8','utf8'}:parts.append(v)
     else:break
    if len(parts)>1:targets.add('/'.join(parts))
  if not targets:continue
  context='\n'.join(lines[max(0,i-4):min(len(lines),i+5)])
  write=bool(re.search(r'write_text|write_bytes|WriteAll|json.dump|\.dump\(|["\']w[b]?["\']|OUT\s*=|OUTPUT\s*=|DEST\s*=',context,re.I))
  refs.append({'source':p,'line':i+1,'paths':sorted(targets),'kind':'producer-candidate' if write else 'path-reference','certainty':'MEASURED-static lexical; branch/dataflow not proven'})
(O/'source-evidence.json').write_text(json.dumps(refs,ensure_ascii=False,indent=2),encoding='utf-8')
# Indexed producer evidence by depth 1/2 bucket. Prefer explicit exact path references; never imply a writer solely from mtime.
meta=json.loads((O/'metadata.json').read_text(encoding='utf-8'))
provenance=[]
for g in meta['groups']:
 if len(g['path'].split('/'))>3:continue
 key=g['path']; evidence=[]
 for ref in refs:
  if ref['kind']!='producer-candidate':continue
  if any(t==key or t.startswith(key+'/') for t in ref['paths']):evidence.append({'source':ref['source'],'line':ref['line']})
 provenance.append({'path':key,'producer_candidates':evidence[:16],'candidate_count':len(evidence),'time_to_regenerate':'OPEN: no timed regeneration performed; never estimate from mtime','producer_in_repository':bool(evidence)})
(O/'provenance.json').write_text(json.dumps(provenance,ensure_ascii=False,indent=2),encoding='utf-8')
# Python local-import closure. Exact module lookup at front; dynamic imports/lane sys.path remain explicit OPEN.
front='work/original-client-run/';module_map={Path(p).stem:p for p in source if p.startswith(front) and p.endswith('.py')}
imports={}; dynamic={}
for p,s in source.items():
 if not p.startswith(front) or not p.endswith('.py'):continue
 try:tree=ast.parse(s)
 except SyntaxError:continue
 names=set();has_dynamic=False
 for n in ast.walk(tree):
  if isinstance(n,ast.Import):names.update(x.name.split('.')[0] for x in n.names)
  if isinstance(n,ast.ImportFrom) and n.module:names.add(n.module.split('.')[0])
  if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in {'__import__','exec','eval'}:has_dynamic=True
 imports[p]=[module_map[x] for x in names if x in module_map];dynamic[p]=has_dynamic
byfile=collections.defaultdict(list)
for ref in refs:byfile[ref['source']].append(ref)
tests=[]
for p in sorted(source):
 if not (p.startswith(front+'test_') and p.endswith('.py')):continue
 seen=set();stack=[p]
 while stack:
  q=stack.pop()
  if q in seen:continue
  seen.add(q);stack.extend(imports.get(q,[]))
 direct=byfile[p];indirect=[x for q in sorted(seen-{p}) for x in byfile[q]]
 tests.append({'test':p,'direct':direct,'local_import_modules':sorted(seen-{p}),'inherited_candidates':indirect,'OPEN':'Static superset only; dynamic filenames, subprocess args, fixtures, lane imports, branches and test-created paths require review. Not proof of complete runnable dependency closure.'})
# .NET each check project + transitive project source references.
for project in sorted(p for p in source if p.startswith('tests/') and p.endswith('.csproj')):
 visited=set();stack=[project]
 while stack:
  q=stack.pop()
  if q in visited:continue
  visited.add(q)
  for v in re.findall(r'<ProjectReference[^>]*Include="([^"]+)"',source.get(q,'')):
   candidate=os.path.relpath(os.path.normpath(str(R/Path(q).parent/v.replace('\\','/'))),R).replace('\\','/')
   if candidate in source:stack.append(candidate)
 own=project.rsplit('/',1)[0]+'/'
 libraries=[q.rsplit('/',1)[0]+'/' for q in visited if q!=project]
 direct=[x for q in source if q.startswith(own) for x in byfile[q]]
 indirect=[x for q in source if any(q.startswith(d) for d in libraries) for x in byfile[q]]
 tests.append({'test':project,'direct':direct,'project_references':sorted(visited-{project}),'inherited_candidates':indirect,'OPEN':'Static source references include write destinations; content-driven paths and branch conditions are not a complete runnable fixture contract.'})
(O/'test-dependencies.json').write_text(json.dumps(tests,ensure_ascii=False,indent=2),encoding='utf-8')
# Retain filename/line and lexical AST identifier types only; never token values.
store=[]
for p in [front+'test_store_host.py',front+'test_store_overlay.py',front+'store_host.py',front+'store_overlay.py',front+'store_web.py']:
 s=source.get(p)
 if s is None:
  try:s=(R/p).read_text(encoding='utf-8-sig')
  except OSError:continue
 for i,l in enumerate(s.splitlines()):
  if re.search(r'(?i)token|bearer|password|session',l):
   types=[]
   for t in ['token_urlsafe','token_hex','secrets','Authorization','Bearer','argparse','parse_args','token','session']:
    if t.lower() in l.lower():types.append(t)
   store.append({'file':p,'line':i+1,'identifier_types':types})
(O/'store-token-review.json').write_text(json.dumps(store,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'source_files':len(source),'path_references':len(refs),'test_entries':len(tests),'store_evidence_lines':len(store)}))
