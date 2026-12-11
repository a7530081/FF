from pathlib import Path
import json,difflib,sys
O=Path(__file__).resolve().parent;W=O/'wt';F='work/original-client-run/test_event_flow.py'
OLD="""                  if q['questId'] in old32 or st['type'] == 'kill':
                      assert t['counter'] in F.UI8_VARS, (q['questId'], t)"""
NEW="""                  event_members = [k for k in st.get('kills', []) if (k.get('eventEnemy') or {}).get('levelRow')]
                  counted = [k for k in st.get('kills', []) if not (k.get('eventEnemy') or {}).get('levelRow')]
                  counted_indices = {k.get('todoIndex') for k in counted}
                  if q['questId'] in old32 or (st['type'] == 'kill' and (not event_members or t['index'] in counted_indices)):
                      assert t['counter'] in F.UI8_VARS, (q['questId'], t)
              if st['type'] == 'kill':
                  for k in st.get('kills', []):
                      row = (k.get('eventEnemy') or {}).get('levelRow')
                      if row:
                          assert isinstance(row, int) and row > 0 and k['bnpcNameId'] > 0, (q['questId'], k)
                      else:
                          assert k.get('counter') in F.UI8_VARS, (q['questId'], k)"""
def fix(s):
 if OLD in s:return s.replace(OLD,NEW)
 assert NEW in s,'未找到counter斷言';return s
p=W/F;p.write_text(fix(p.read_text(encoding='utf-8')),encoding='utf-8')
if len(sys.argv)>1 and sys.argv[1]=='stage03':raise SystemExit(0)
for label in ['03','04']:
 p=O/'out'/('snapshot-'+label+'.local.json');d=json.loads(p.read_text(encoding='utf-8'));d[F]=fix(d[F]);p.write_text(json.dumps(d),encoding='utf-8')
def emit(a,b,name):
 x=json.loads((O/'out'/('snapshot-'+a+'.local.json')).read_text(encoding='utf-8'));y=json.loads((O/'out'/('snapshot-'+b+'.local.json')).read_text(encoding='utf-8'));lines=[]
 for f in sorted(x.keys()|y.keys()):
  if x.get(f)==y.get(f):continue
  lines.append('diff --git a/'+f+' b/'+f+'\n')
  if f not in x:lines.append('new file mode 100644\n')
  for line in difflib.unified_diff(x.get(f,'').splitlines(True),y.get(f,'').splitlines(True),fromfile='a/'+f if f in x else '/dev/null',tofile='b/'+f,n=3):lines.append(line if line.endswith('\n') else line+'\n\\ No newline at end of file\n')
 (O/'patches'/name).write_text(''.join(lines),encoding='utf-8',newline='\n')
emit('02','03','03-event-enemy.patch');emit('03','04','04-event-enemy-capability.patch')
print('counter test adapted in03;04 still onlycaps/counts/generated data')
