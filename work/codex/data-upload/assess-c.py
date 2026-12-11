from pathlib import Path
import json,re,collections
R=Path('D:/Download/remake');O=R/'work/codex/data-upload';rows=json.loads((O/'c-contexts.json').read_text(encoding='utf-8'));pat=re.compile(r'(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])');proto=re.compile(r'function<(?P<id>\d+(?:\.\d+)+)>');out=[]
cache={}
for row in rows:
 p=row['file']
 if p not in cache:cache={p:json.loads((R/p).read_text(encoding='utf-8-sig'))}
 value=cache[p]
 for key in row['json_path']:value=value[key]
 spans=[m.span('id') for m in proto.finditer(value)];matches=list(pat.finditer(value));all_proto=all(any(a<=m.start() and m.end()<=b for a,b in spans) for m in matches)
 out.append({'file':p,'json_path':row['json_path'],'matches':len(matches),'kind':'Lua prototype index in rendered function identifier' if all_proto else 'OPEN: not fully covered by prototype identifier','allowed_numbering':all_proto,'source':'tools/story/luab_decode.py:243 (closure renderer); build_quest_scenes.py:451-458 (method/raw copy)'})
summary={'files':len({x['file'] for x in out}),'contexts':len(out),'all_allowed_numbering':all(x['allowed_numbering'] for x in out),'disallowed_files':sorted({x['file'] for x in out if not x['allowed_numbering']})}
(O/'c-assessment.json').write_text(json.dumps({'summary':summary,'contexts':out},ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(summary))
