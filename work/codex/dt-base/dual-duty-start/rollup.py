"""Merge separate replay results only. Does not assert a combined build."""
from collections import Counter
from pathlib import Path
import json,hashlib
here=Path(__file__).resolve().parent
work=here.parents[1]
prior=work/'shb-base/69179-start/coverage.json'
rows=json.loads(prior.read_bytes())['quests']
assert len(rows)==len({r['id'] for r in rows})==62 and sum(len(r['duties']) for r in rows)==73
assert Counter(r['status'] for r in rows)==dict(full=57,end=3,open=2)
assert not any(r['live'] for r in rows)
for folder in (work/'shb-base/69179-start',here):
    info=json.loads((folder/'verified.json').read_bytes())
    patch=work/info['patches'][-1]
    assert hashlib.sha256(patch.read_text(encoding='utf8').encode()).hexdigest()==info['sha256']
    assert not info['live'] and not info['registered'] and info['synthetic']
for q,first,second in [(70495,827,984),(70840,1027,1030)]:
    a,=[v for v in rows if v['id']==q]
    assert a['status']=='end' and [(d['stage'],d['cfc']) for d in a['duties']]==[(2,first),(4,second)]
    a.update(detail=f'{q-1} → {q} → CFC {first} → stage 4. {second} terminal proof OPEN. Separate report replay.')
assert hashlib.sha256((here/'dawnDual-guard.patch').read_text(encoding='utf8').encode()).hexdigest()==info['guardSha256']
r=info['result']
assert r==dict(checks=111,denied=87,routes=3,held=[4]*3,paths=[[70495,1],[70495,2],[70840,0]])
assert info['dispatch']==info['secondVictory']=='OPEN'
summary=dict(live=False,combinedBuild=False,priorLF=hashlib.sha256(prior.read_text(encoding='utf8').encode()).hexdigest(),
             totals=Counter(r['status'] for r in rows),quests=rows)
assert summary['totals']==dict(full=57,end=3,open=2)
(here/'coverage.json').write_bytes((json.dumps(summary,ensure_ascii=False,indent=1)+'\n').encode())
print(summary['totals'],[r['id'] for r in rows if r['status']=='end'])
