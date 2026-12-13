from pathlib import Path
import json,collections
here=Path(__file__).resolve().parent
work=here.parents[1]
def read(p):return json.loads(p.read_bytes())
old=read(work/'expansion-handoff/two-entry-gates/quest-status.json')
rows={x['id']:x for era in ['hw','sb','shb','ew','dt'] for x in read(work/old['parent']/(era+'-quest-status.json'))}
for ch in old['delta']:rows[ch['id']].update(ch)
pending=[v for v in rows.values()if v['status']=='pending']
import hashlib
assert len(rows)==737 and len(pending)==23 and all(not v['live'] for v in rows.values())
assert old['counts']['queued']==0 and dict(collections.Counter(r['status'] for r in rows.values()),queued=0)==old['counts']
cov=read(work/'dt-base/dual-duty-start/coverage.json')['quests']
assert len(cov)==62 and len(set(x['id']for x in cov))==62
assert {x['id']for x in cov}=={i for i,v in rows.items() if v['status'] in ('open','full','end')}
for x in cov:
    v=rows[x['id']]
    assert (x['name'],x['era'],x['station'],x['live'])==(v['name'],v['era'],v['station'],False)
    v.update(status=x['status'],reference='dt-base/dual-duty-start/coverage.json',gap=x['detail'])
v=read(here/'verified.json')
assert not v['live'] and not v['registered'] and v['synthetic']
assert v['result']['paid']==9 and v['result']['denied']==1584 and v['result']['checks']==2578
assert rows[67201]['status']=='pending'
rows[67201].update(gap='缺現場啟用、場景 22 與實際傳送落點',additionalEvidence='hw-base/67201-receipts')
counts=collections.Counter(v['status'] for v in rows.values())
assert counts==dict(paid=652,pending=23,full=57,end=3,open=2)
lines=['# 非副本主線待補證','',
'OPEN 共 23 件。由 two-entry-gates 的增量與 snow-e27 五版名單重建。副本另以 dual-duty-start 的 62 件更新。原始重播來自不同副本，未合併建置。','',
'|版本|站序|任務|仍缺證據|核對位置|','|---|---:|---|---|---|']
names=dict(hw='蒼天',sb='紅蓮',shb='漆黑',ew='曉月',dt='黃金')
for x in sorted(pending,key=lambda r:(list(names).index(r['era']),r['station'])):
    refs=[]
    for key in ('reference','additionalEvidence'):
        if x.get(key):
            path=x[key]+'/STATUS.md'
            assert (work/path).is_file()
            refs.append('[{}](../../{})'.format('來源' if key=='reference' else '補驗',path))
    lines.append('|{}|{}|{} {}|{}|{}|'.format(names[x['era']],x['station'],x['id'],x['name'],x['gap'],'、'.join(refs)))
(here/'pending.md').write_bytes(('\n'.join(lines)+'\n').encode())
sha={p:hashlib.sha256((work/p).read_text(encoding='utf8').encode()).hexdigest() for p in v['patches'][-2:]}
ledger=dict(live=False,combinedBuild=False,counts=counts,sha256LF=sha,pending=pending,
            dutySource='dt-base/dual-duty-start/coverage.json',nonDutySource='expansion-handoff/two-entry-gates/quest-status.json')
(here/'audit.json').write_bytes((json.dumps(ledger,ensure_ascii=False,indent=1)+'\n').encode())
print(counts)
