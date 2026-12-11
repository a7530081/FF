from pathlib import Path
import json,re,ast
R=Path(__file__).resolve().parents[3];O=Path(__file__).resolve().parent
rows=json.loads((O/'test-dependencies.json').read_text(encoding='utf-8'))
for row in rows:
 p=row['test'];directory=Path(p).parent
 sources=list((R/directory).glob('*.cs')) if p.endswith('.csproj') else [R/p]
 literals=[]
 for file in sources:
  s=file.read_text(encoding='utf-8-sig')
  if file.suffix=='.py':
   values=[(n.lineno,n.value) for n in ast.walk(ast.parse(s)) if isinstance(n,ast.Constant) and isinstance(n.value,str)]
  else:values=[(s[:m.start()].count('\n')+1,m.group(1)) for m in re.finditer(r'"([^"\r\n]+)"',s)]
  for line,v in values:
   v=v.replace('\\\\','/').replace('\\','/')
   if re.fullmatch(r'[A-Za-z0-9_./{}%+-]+\.(?:json|yml|yaml|csv|sqlite|bin|rcol)',v):
    literals.append({'source':file.relative_to(R).as_posix(),'line':line,'file_literal':v,'certainty':'filename literal only; base directory and read/write role may depend on runtime'})
 row['filename_literals_to_resolve']=literals
(O/'test-dependencies.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
p=O/'annexes.py';s=p.read_text(encoding='utf-8-sig')
old="'依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。','']"
new="'另有檔名常數（基底／讀寫角色待對照）：'+('、'.join('`'+x['file_literal']+'`' for x in t.get('filename_literals_to_resolve',[])) or '無')+'.','依據與行號見test-dependencies.json。動態檔名、子程序及歷史fixture仍OPEN。','']"
assert old in s;s=s.replace(old,new);p.write_text(s,encoding='utf-8')
print(json.dumps({'test_entries':len(rows),'file_literal_refs':sum(len(x['filename_literals_to_resolve']) for x in rows)}))
