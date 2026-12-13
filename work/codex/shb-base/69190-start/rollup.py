"""Merge separate replay results only. Does not assert a combined build."""
from collections import Counter
from pathlib import Path
import json,hashlib
here=Path(__file__).resolve().parent
work=here.parents[1]
prior=work/'ew-base/70213-service/coverage.json'
rows=json.loads(prior.read_bytes())['quests']
assert len(rows)==len({r['id'] for r in rows})==62 and sum(len(r['duties']) for r in rows)==73
assert Counter(r['status'] for r in rows)==dict(full=57,end=3,open=2)
assert not any(r['live'] for r in rows)
for folder in (work/'ew-base/70213-service',here):
    info=json.loads((folder/'verified.json').read_bytes())
    patch=work/info['patches'][-1]
    assert hashlib.sha256(patch.read_text(encoding='utf8').encode()).hexdigest()==info['sha256']
    assert not info['live'] and not info['registered'] and info['synthetic']
a,=[v for v in rows if v['id']==69190]
assert a['status']=='open' and [(d['stage'],d['cfc']) for d in a['duties']]==[(7,652),(9,687)]
assert hashlib.sha256((here/'stars-guard.patch').read_text(encoding='utf8').encode()).hexdigest()==info['guardSha256']
r=info['result']
assert r==dict(checks=542,denied=438,routes=6,held=[9]*6)
assert info['dispatch']==info['secondVictory']=='OPEN'
a.update(detail='69189 → 69190 → CFC 652 → 9 (6 routes). CFC 687 terminal proof and actual scene dispatch OPEN')
summary=dict(live=False,combinedBuild=False,priorLF=hashlib.sha256(prior.read_text(encoding='utf8').encode()).hexdigest(),
             totals=Counter(r['status'] for r in rows),quests=rows)
assert summary['totals']==dict(full=57,end=3,open=2)
(here/'coverage.json').write_bytes((json.dumps(summary,ensure_ascii=False,indent=1)+'\n').encode())
print(summary['totals'],[r['id'] for r in rows if r['status']=='end'])
