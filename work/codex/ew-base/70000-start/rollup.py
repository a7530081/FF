"""Merge separate replay results only. Does not assert a combined build."""
from collections import Counter
from pathlib import Path
import json,hashlib
here=Path(__file__).resolve().parent
work=here.parents[1]
prior=work/'shb-base/69190-start/coverage.json'
rows=json.loads(prior.read_bytes())['quests']
assert len(rows)==len({r['id'] for r in rows})==62 and sum(len(r['duties']) for r in rows)==73
assert Counter(r['status'] for r in rows)==dict(full=57,end=3,open=2)
assert not any(r['live'] for r in rows)
for folder in (work/'shb-base/69190-start',here):
    info=json.loads((folder/'verified.json').read_bytes())
    patch=work/info['patches'][-1]
    assert hashlib.sha256(patch.read_text(encoding='utf8').encode()).hexdigest()==info['sha256']
    assert not info['live'] and not info['registered'] and info['synthetic']
a,=[v for v in rows if v['id']==70000]
assert a['status']=='open' and [(d['stage'],d['cfc']) for d in a['duties']]==[(1,792),(3,796)]
assert hashlib.sha256((here/'end-guard.patch').read_text(encoding='utf8').encode()).hexdigest()==info['guardSha256']
r=info['result']
assert r==dict(checks=73,denied=39,routes=3,held=[1]*3)
assert info['dispatch']==info['secondVictory']=='OPEN'
a.update(detail='69999 → 70000 → 1 (3 routes). 792/796 structural checks only. Victories, dispatch and solo OPEN. Separate replay from 6.')
summary=dict(live=False,combinedBuild=False,priorLF=hashlib.sha256(prior.read_text(encoding='utf8').encode()).hexdigest(),
             totals=Counter(r['status'] for r in rows),quests=rows)
assert summary['totals']==dict(full=57,end=3,open=2)
(here/'coverage.json').write_bytes((json.dumps(summary,ensure_ascii=False,indent=1)+'\n').encode())
print(summary['totals'],[r['id'] for r in rows if r['status']=='end'])
