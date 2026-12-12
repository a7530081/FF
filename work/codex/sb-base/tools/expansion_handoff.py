"""Replay the full proposal stack for one expansion and render the three authoritative handoff views."""
from collections import defaultdict,Counter
import sys
from expansion_abilities import CODEX,ROOT,read,write,check_patches
def main(tag,base):
    root=CODEX/(tag+'-base');route=read(root/'routes/main.json');version=read(root/'routes/summary.json')
    abilities=read(root/'abilities/verification.json')['checks']
    duty=root/('duties' if tag=='sb' else 'duty-results')
    if tag=='sb':
        ds=read(duty/'verification.json'); by=ds['bindings']; order=[r['patch'] for r in ds['duties']]
    else:
        by=read(duty/'manifest.json'); order=list(dict.fromkeys(r['patch'] for r in by))
    allpatch=[root/'definitions/definitions.patch',*[root/'abilities'/r['patch'] for r in abilities],
            *[duty/p for p in order],root/'jobs-systems/jobs-systems.patch']
    assert set(allpatch)==set(root.glob('**/*.patch')) and len(set(allpatch))==len(allpatch)
    head=check_patches(base,allpatch,root)
    duties=defaultdict(list)
    for r in by:duties[r['quest']].append(dict(cfc=r['cfc'],sequence=r['clearSequence']))
    category=defaultdict(list)
    for a in abilities:
        for n in a['candidates']:category[n].append(a['ability'])
    rows=[];first=[]
    defs=read(root/'definitions/verification.json')
    for i,r in enumerate(route,1):
        n=r['id'];raw=read(ROOT/f'data/story/quests/quests/{n}.json')
        issuer=raw['issuer'];target=raw['target'];obs=next((t for t in raw['objectives']['todos'] if t['completesSeq'] not in (None,0,255)),None)
        seq=obs['completesSeq'] if obs else 0;actors=sorted({a['id'] for a in obs['targets']}) if obs else []
        note='缺原版任務分派與同場推進證據，尚未列入正式可接取清單。'
        if duties[n]:note+=' 同場核對勝利與對應階段，其他場次宣告不得代替。'
        rows.append(dict(id=n,name=r['name'],version=r['version'],group='main',station=i,previous=r['previous'],join=r['previousJoin'],status='OPEN',
                    issuer=issuer['id'],receiver=target['id'],abilities=category[n],duties=duties[n],firstStep=seq,observedTargets=actors,reason=note))
        first.append(f"|{i}|{n} {r['name']}，發放者 {issuer['id']}，第 {seq} 階段目標 {actors}。|{note} 回報對象 {target['id']}。|")
    main_ids={r['id'] for r in rows}
    jobs={r['id'] for r in read(root/'routes/job-quests.json')}
    for q in read(ROOT/'data/story/quests-index.json')['quests']:
        if q.get('expansion')!=version['expansion'] or q['id'] in main_ids or q.get('inMsq'):continue
        rows.append(dict(id=q['id'],name=q['name'],group='job' if q['id'] in jobs else 'other',status='OPEN',
            reason='地方或職業任務有版本歸屬，逐階段場景與實機仍缺證據。',releaseBoundary='小版本未驗，不能認定為7.3以前' if tag=='dt' else '擴充歸屬'))
    assert len(rows)==len({r['id'] for r in rows}) and len(first)==defs['quests']==version['msq']
    write(root/'quest-status.json',rows)
    checks=['# 補丁套用順序','',f'整鏈基準 {head}，獨立 Git 索引已逐一套用。先套任務定義，再套十項能力、逐場副本、版本系統。所有內容維持提案，原版入口與實機由 Claude Code 處理。','']
    for i,p in enumerate(allpatch,1):checks.append(f"{i}. [{p.name}]({p.relative_to(root).as_posix()})")
    checks+=['','正式載入器及 ARR 回歸結果見 definitions/verification.json。能力、版本系統的正反例見各子目錄 verification.json，副本結果見其專項重播記錄。']
    (root/'apply-order.md').write_text('\n'.join(checks)+'\n',encoding='utf-8')
    (root/'live-batch.md').write_text('# 主線首輪實機清單\n\n每站需在相同 build 與角色取得發放、目標、完成序列及回報的紀錄。未實裝入口遇到阻點要保留 OPEN。\n\n|站|操作|驗收|\n|---:|---|---|\n'+'\n'.join(first)+'\n',encoding='utf8')
    print(tag,len(allpatch),len(first),len(rows),head)
if __name__=='__main__':main(*sys.argv[1:])
