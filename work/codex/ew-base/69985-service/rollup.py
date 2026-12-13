"""Merge separate replay results only. Does not assert a combined build."""
from collections import Counter
from pathlib import Path
import json,hashlib
here=Path(__file__).resolve().parent
work=here.parents[1]
prior=work/'ew-base/69973-service/coverage.json'
rows=json.loads(prior.read_bytes())['quests']
assert len(rows)==len({r['id'] for r in rows})==62 and sum(len(r['duties']) for r in rows)==73
assert Counter(r['status'] for r in rows)==dict(full=55,end=3,open=4)
assert not any(r['live'] for r in rows)
for folder in (work/'ew-base/69973-service',here):
    info=json.loads((folder/'verified.json').read_bytes())
    patch=work/info['patches'][-1]
    assert hashlib.sha256(patch.read_text(encoding='utf8').encode()).hexdigest()==info['sha256']
    assert not info['live'] and not info['registered'] and info['synthetic']
a,=[v for v in rows if v['id']==69985]
assert a['status']=='open' and [(d['stage'],d['cfc']) for d in a['duties']]==[(2,786),(4,790)]
assert hashlib.sha256((here/'children-guard.patch').read_text(encoding='utf8').encode()).hexdigest()==info['guardSha256']
r=info['result']
assert r==dict(pairs=288,checks=28117,denied=16726,paid=288,layouts=144,doors=144,routes=1) and info['dispatch']=='OPEN'
a.update(status='full',detail='69985 → CFC 786 → CFC 790 → 69986 (dispatch OPEN)',next=69986)
summary=dict(live=False,combinedBuild=False,priorLF=hashlib.sha256(prior.read_text(encoding='utf8').encode()).hexdigest(),
             totals=Counter(r['status'] for r in rows),quests=rows)
assert summary['totals']==dict(full=56,end=3,open=3)
(here/'coverage.json').write_bytes((json.dumps(summary,ensure_ascii=False,indent=1)+'\n').encode())
print(summary['totals'],[r['id'] for r in rows if r['status']=='end'])
