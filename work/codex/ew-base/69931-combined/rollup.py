"""Merge separate replay results only. Does not assert a combined build."""
from collections import Counter
from pathlib import Path
import json,hashlib
here=Path(__file__).resolve().parent
work=here.parents[1]
prior=work/'ew-base/70272-combined/coverage.json'
rows=json.loads(prior.read_bytes())['quests']
assert len(rows)==len({r['id'] for r in rows})==62 and sum(len(r['duties']) for r in rows)==73
assert Counter(r['status'] for r in rows)==dict(full=47,end=4,open=11)
assert not any(r['live'] for r in rows)
for folder in (here.parent/'70272-combined',here):
    info=json.loads((folder/'verified.json').read_bytes())
    patch=work/info['patches'][-1]
    assert hashlib.sha256(patch.read_text(encoding='utf8').encode()).hexdigest()==info['sha256']
    assert not info['live'] and not info['registered'] and info['synthetic']
a,=[v for v in rows if v['id']==69931]
assert a['status']=='end' and [(d['stage'],d['cfc']) for d in a['duties']]==[(4,785)]
r=info['result']
assert r['stages']==list(range(1,5))*2 and r['paid']==[0,1]
assert r['checks']==250 and r['denied']==214
a.update(status='full',detail='69931 → CFC 785 → 69932 (2)',next=69932)
summary=dict(live=False,combinedBuild=False,priorLF=hashlib.sha256(prior.read_text(encoding='utf8').encode()).hexdigest(),
             totals=Counter(r['status'] for r in rows),quests=rows)
assert summary['totals']==dict(full=48,end=3,open=11)
(here/'coverage.json').write_bytes((json.dumps(summary,ensure_ascii=False,indent=1)+'\n').encode())
print(summary['totals'],[r['id'] for r in rows if r['status']=='end'])
