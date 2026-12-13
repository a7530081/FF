"""Read TC tables and decode local instructions without running quest scripts."""
from pathlib import Path
import runpy,hashlib,json
here=Path(__file__).resolve().parent
work=here.parents[1]
m=runpy.run_path(str(work/'ew-base/70000-follow/verify.py'))
src=m['src']
refs=m['read'](m['HAND']/'objective-args/sources.json')
rows=src.native("Quest",{68043,68044})
q=rows[68043]
t=src.params(q,'QuestParams',50,'ScriptArg')
assert [t[k] for k in ('BIND_LYSE','BIND_GOSETSU','INSTANCEDUNGEON0','UNLOCK_IMAGE_DUNGEON')]==[6862820,6862822,53,493]
assert [q[f'QuestListenerParams[{i}].Listener'] for i in (0,1,6,7)]==[1020680,1020681,5020000,1020682]
assert [q[f'TodoParams[{i}].ToDoLocation[0]'] for i in range(3)]==[6875066,7005923,6864849]
expected={6862819:(8,1020679,622),6862820:(8,1020680,622),6862822:(8,1020681,622),6864823:(45,2008249,622),6875066:(51,0,1143),7005923:(51,0,622),6864849:(8,1020682,622)}
fields=('Type','Object','Territory')
actual=src.native("Level",set(expected),set(fields))
assert {i:tuple(row[k] for k in fields) for i,row in actual.items()}==expected
for i,issuer,pc in [(68043,6862819,51),(68044,6864849,17)]:
    assert rows[i]['IssuerLocation']==issuer and rows[i]['IssuerStart']==expected[issuer][1]
    ref=refs[str(i)]
    blob=(m['c'].branch.ARCHIVE/ref['raw']).read_bytes()
    assert hashlib.sha256(blob).hexdigest()==ref['sha256']
    ops=m['registered'](blob)
    assert ops['OnScene00000'][6][3]=='QuestOffer' and ops['OnScene00001'][pc][3]=='QuestAccepted'
    if i==68043:
        assert [ops['OnScene00001'][j][3] for j in (0,7,56,62)]==['BindCharacter','BindCharacter','ScreenImage','LogMessageContentOpen']
print('TC 68043 / 68044 evidence OK')
