from pathlib import Path
import runpy,json
here=Path(__file__).resolve().parent
work=here.parents[1]
intro=here.parent/'69179-intro'
raw=runpy.run_path(str(intro/'verify.py'))['extract']()
assert json.loads(json.dumps(raw))==json.loads((intro/'verified.json').read_bytes())
roles=runpy.run_path(str(work/'expansion-handoff/duty-objective-roles/collect_roles.py'))['collect']()
pair={r['cfc']:r for r in roles['rows'] if r['cfc'] in (659,666)}
assert pair[659]['binding']==[69179,3,70,822] and pair[666]['binding']==[69179,5,20064,846]
assert [o['text'] for o in pair[659]['objectives']]==[20400,20401,20402,20403,20404,20414]
assert pair[659]['todo']==4 and not pair[666]['candidate']
print(pair[659]['candidate'],pair[666]['mode'])
assert pair[659]['candidate']==[8262,10190] and pair[666]['mode']=='noTodo'
boundary=here.parent/'69179-boundary'
m=runpy.run_path(str(boundary/'verify.py'))
prior=json.loads((boundary/'verified.json').read_bytes())
for key,fn in [('duty','evidence'),('identity','identities'),('boundary','no_downgrade')]:
    assert json.loads(json.dumps(m[fn]()))==prior[key]
print(prior['boundary']['secondCheck'])
