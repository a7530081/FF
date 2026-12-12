"""Classify the remaining stages without inferring playability from their shape."""
if not __debug__:raise RuntimeError("assertions required")
from collections import Counter
from pathlib import Path
import sys,json
here=Path(__file__).resolve().parent
h=here.parent
w=h.parent
sys.path.insert(0,str(h/'duty-batch'))
import verify as b
read=b.read
a=b.module(h/'quest-reward-quality-audit')
q={k:v[1] for k,v in a.proposals().items()}

prior=read(h/'short-coverage-737/verified.json')
items={r["id"]:r["status"] for r in read(h/'quest-reward-quality-audit/verified.json')['rows']}
issues=read(h/'quest-reward-quality-audit/verified.json')['open']
assert len(issues)==24 and not set(items).intersection(x['id'] for x in issues)
items.update({x['id']:'open' for x in issues})
old={r['id']:r for r in prior['rows']}
assert len(old)==737 and old.keys()==q.keys()==items.keys()
suites={}
links={}
for era,folders in [('hw','three-returns five-returns'),('sb','harbor-doma village-rescue hospitality post-five'),
                    ('shb','seven-returns captains mountain-pass'),('ew','four-returns companions two-objects'),('dt','six-returns')]:
    for folder in folders.split():
        path=f'{era}-base/{folder}'
        d=read(w/path/'verified.json')
        assert not d["live"] and not d["registered"] and d["synthetic"]
        res=d['result']
        plans=d.get('plans',d.get('paths'))
        assert res["checks"]>res["denied"]>0 and res["paid"]>=len(plans)
        assert (w/path/'Probe.cs').is_file() and (w/path/'STATUS.md').is_file()
        assert all((w/p).is_file() for p in d["patches"])
        ids=[]
        for p in plans:
            n=p.get('Id',p.get('id'))
            assert n not in links and old[n]['status']=='start' and old[n]['era']==era
            if 'Steps' in p:
                stages=set(s['Stage'] for s in p['Steps'])
                if n==68026:
                    assert len(p['Team'])==3 and res['rescues']==24
                    stages.add(1)
                assert sorted(stages)==[s['seq'] for s in q[n]['steps']],n
                assert p['Gil']==q[n]['rewards']['gil']
            links[n]=path
            ids.append(n)
        suites[path]=dict(ids=ids,checks=res['checks'],denied=res['denied'],payments=res['paid'],base=d['base'])
assert set(links)=={n for n,r in old.items() if r['status']=='start'} and len(links)==40
pending={68069:'quality',70463:'quality',70482:'quality',70211:'cast',70783:'cast',70908:'layout'}
assert {n for n in links if items[n]=='open'}=={n for n,v in pending.items() if v=='quality'}
groups={'single':'單次交談','talk':'多段交談','object':'含物件','unknown':'含未解段','mixed':'物件及未解段'}
rows=[]
for n,r in old.items():
    d=q[n]
    assert not d['enabled'] and d['name']==r['name']
    steps=d['steps']
    status=r['status']
    if n in links:status='pending' if n in pending else 'paid'
    x=dict(era=r['era'],station=r['station'],id=n,name=r['name'],status=status,reference=links.get(n),gap=pending.get(n),items=items[n],live=False)
    if status=='unclassified':
        seq=[s['type'] for s in steps]
        assert seq[0]=='accept' and seq[-1]=='report' and len(seq)>2
        mid=set(seq[1:-1])
        assert mid<=set(['talk','interact-eobj','unresolved'])
        obj='interact-eobj' in mid
        unknown='unresolved' in mid
        kind=('mixed' if obj else 'unknown') if unknown else 'object' if obj else 'single' if len(seq)==3 else 'talk'
        flags=[]
        if any(len(s['targetEnpc'])>1 or len(s['targetEobj'])>1 for s in steps):flags.append('multi')
        if any(not a.get('levelRow') for s in steps for a in s['targetEnpc']+s['targetEobj']):flags.append('placement')
        if any(not s['targetEnpc'] and not s['targetEobj'] for s in steps):flags.append('no-target')
        if len(d['requirements']['previous'])!=1:flags.append('prior')
        if items[n]=='open':flags.append('quality')
        x.update(status='queued',group=kind,steps=seq,flags=flags)
    rows.append(x)
counts=Counter(r['status'] for r in rows)
assert counts==dict(full=46,end=5,open=11,paid=51,pending=6,queued=618)
queue=[r for r in rows if r['status']=='queued']
lines=['# 五版待重播清單','','|版本|單次交談|多段交談|含物件|含未解段|物件及未解段|合計|','|---|---:|---:|---:|---:|---:|---:|']
for era in list(prior['versions'])+[None]:
    subset=[x for x in queue if not era or x['era']==era]
    c=Counter(r['group'] for r in subset)
    label=prior['versions'][era]['label'] if era else '合計'
    lines.append('|'+label+'|'+'|'.join(str(c[k]) for k in groups)+f'|{len(subset)}|')
lines+=['','## 單次交談','','multi 多目標，placement 缺實例，no-target 未列目標，prior 前置非單一，quality 品質缺證。空白只表示這五項未命中。','','|版本|站|編號|任務|物品資料|另查|','|---|---:|---:|---|---|---|']
for r in queue:
    if r['group']=='single':
        lines.append('|{}|{}|{}|{}|{}|{}|'.format(prior['versions'][r['era']]['label'],r['station'],r['id'],r['name'],r['items'],', '.join(r['flags'])))
lines+=['','## 原先只驗接取的 40 件','','|重播來源|任務|檢查|拒絕|合成領獎|','|---|---|---:|---:|---:|']
for p,r in suites.items():
    lines.append(f'|[{p}](../../{p}/STATUS.md)|'+', '.join(map(str,r['ids']))+'|{checks}|{denied}|{payments}|'.format(**r))
(here/'queue.md').write_text('\n'.join(lines)+'\n',encoding='utf8',newline='\n')
(here/'verified.json').write_text(json.dumps(dict(base='be9cea0',counts=counts,live=False,registered=False,suites=suites,rows=rows),ensure_ascii=False,indent=1)+'\n',encoding='utf8',newline='\n')
print(counts,Counter(r['group'] for r in queue),Counter(f for r in queue for f in r['flags']))
print([sum(r[k] for r in suites.values()) for k in ('checks','denied','payments')])
