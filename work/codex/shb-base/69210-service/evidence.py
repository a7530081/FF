"""Read TC tables and decode local instructions without running quest scripts."""
from pathlib import Path
import runpy,hashlib,json
here=Path(__file__).resolve().parent
work=here.parents[1]
m=runpy.run_path(str(work/'ew-base/70000-follow/verify.py'))
src=m['src']
refs=m['read'](m['HAND']/'objective-args/sources.json')
contact=work/'shb-base/69210-contact'
prior=runpy.run_path(str(contact/'verify.py'))['collect']()
assert json.loads(json.dumps(prior))==json.loads((contact/'verified.json').read_bytes())
q=src.native('Quest',{69210})[69210]
t=src.params(q,'QuestParams',50,'ScriptArg')
assert q['IssuerLocation']==8147080 and q['IssuerStart']==1032121
assert [q[f'QuestListenerParams[{i}].Listener'] for i in range(16)]==[1029566,1029567,1032218,1032219,1031726,1031727,1031728,1031729,1032218,5010000,1031726,1031727,1031728,1031729,5020000,1032451]
assert [q[f'TodoParams[{i}].ToDoLocation[0]'] for i in range(4)]==[8132062,8132178,8136666,8227883]
expected={8147080:(8,1032121,844),8132062:(8,1031726,813),8132066:(45,2010808,813)}
for i,n in enumerate([1029566,1029567,1032218,1032219,1031727,1031728,1031729]):
    level=8153168+i if i<4 else 8132063+i-4
    assert t[f'LOC_BIND_ACTOR{i}']==level
    expected[level]=(8,n,844 if i<4 else 813)
fields=('Type','Object','Territory')
actual=src.native('Level',set(expected),set(fields))
assert {i:tuple(row[k] for k in fields) for i,row in actual.items()}==expected
ref=refs['69210']
blob=(m['c'].branch.ARCHIVE/ref['raw']).read_bytes()
assert hashlib.sha256(blob).hexdigest()==ref['sha256']
ops=m['registered'](blob)
assert ops['OnScene00000'][3][3]=='QuestOffer' and ops['OnScene00001'][299][3]=='QuestAccepted'
for k in range(7):
    a=ops['OnScene00001' if k<4 else 'OnScene00006']
    pc=k*3 if k<4 else 6+(k-4)*3
    assert a[pc][3]=='BindCharacter' and a[pc+1][3]==f'LOC_BIND_ACTOR{k}'
assert ops['OnScene00006'][902][3]=='ScreenImage' and t['SCREENIMAGE0']==834
assert t['QST_CHK_00']==68784 and t['CUTSCENE0']==2187
assert [ops['OnScene00015'][i][3] for i in (7,8,15,16)]==['IsQuestCompleted','QST_CHK_00','PlayCutScene','CUTSCENE0']
assert [ops['OnScene00015'][i][2] for i in (6,12,18)]==[0,1,3]
print('69210 and 69211 static sources OK')
