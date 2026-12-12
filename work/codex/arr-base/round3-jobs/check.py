"""Order the current 184 open non-MSQ records and make one independent first-five run for each ARR job/discipline chain."""
from collections import Counter,defaultdict
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ARR=HERE.parent
ROOT=ARR.parents[2]
def read(p):return json.loads(p.read_bytes())
def write(name, obj): (HERE/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def main():
    status={q['id']:q for q in read(ARR/'quest-status.json')}
    records={q['id']:q for q in read(ARR/'jobs-other/quests.json')['rows']}
    ready={q['id']:q for q in read(ARR/'round2-open/ready-evidence.json')['quests']}
    defs={q['questId']:q for q in read(ROOT/'data/original-client/quests/definitions-e25d.json')['quests']}
    by_chain=defaultdict(set)
    for q in records.values():
        for m in q['chain']:
            if m['abbr']!='?':by_chain[m['abbr']].add(q['id'])
    plans={}
    ranks=defaultdict(list)
    for abbr in sorted(by_chain):
        source=read(ROOT/f'data/story/jobquests/{abbr}.json')
        group=source['classJob']
        chain=[r for r in source['chain'] if r['id'] in by_chain[abbr]]
        phase='job' if group.get('parent') else 'class'
        own=[r for r in chain if r.get('phase')==phase]
        if not own:own=chain
        for i,r in enumerate(own):
            for qid in [r['id'],*r.get('alternatives',[])]:ranks[qid].append([abbr,i])
        plans[abbr]=dict(name=group['name'],phase=phase,stations=[])
        chosen=[]; seen=set()
        for row in own:
            if row['id'] in seen: continue
            variants={row['id'],*row.get('alternatives',[])}
            candidates=[v for v in own if v['id'] in variants]
            done={v['id'] for v in chosen}
            def preference(v):
                literal=[p['id'] in done for p in v['previousQuests'] if p['id'] in seen]
                reachable=(any(literal) if v['previousQuestJoin']=='any' else all(literal)) if literal else True
                return (not reachable,bool(defs.get(v['id'],{}).get('requirements',{}).get('startClassJobId')),v['order'])
            chosen.append(min(candidates,key=preference))
            seen.update(variants)
        for r in chosen[:5]:
            n=r['id']; q=records[n]
            s=status[n]; alt=[x for x in r.get('alternatives',[]) if x in records]
            plans[abbr]['stations'].append(dict(id=n,name=q['name'],level=q['level'],previous=[p['id'] for p in q['previous']],join=q['join'],alternatives=alt,
                issuer=q['issuer']['id'],issuerTerritory=q['issuer'].get('territoryId'),receiver=q['receiver']['id'],
                eligibility=read(ROOT/f'data/story/quests/quests/{n}.json')['requirements'],status=s['status'],gate=s['reason'],observe=s['followup']['observe'],
                missingCaps=ready.get(n,{}).get('waitsForFront',s['blockedCapabilities']),listed=n in {x['questId'] for x in play}))
    pending={n for n,q in records.items() if status[n]['status']=='OPEN'}
    assert Counter(records[n]['kind'] for n in pending)=={'class':144,'other':40}
    reviewed=[]
    while pending:
        available=[n for n in pending if not ({x['id'] for x in records[n]['previous']}&pending)]
        if not available:raise ValueError(('cyclic previous',sorted(pending)))
        def priority(n):
            q=records[n]
            return (q['kind']!='class',min(ranks[n],default=['ZZ',9999]),q['level'],n)
        n=min(available,key=priority); pending.remove(n)
        q=records[n];s=status[n]
        actual=read(ROOT/f'data/story/quests/quests/{n}.json')
        assert [p['id'] for p in q['previous']]==[p['id'] for p in actual['requirements']['previousQuests']]
        endpointsAgree=(q['issuer']['id'],q['receiver']['id'])==(actual['issuer']['id'],actual['target']['id'])
        reviewed.append(dict(id=n,name=q['name'],kind=q['kind'],chainPositions=ranks[n],groups=q['groups'],level=q['level'],previous=[p['id'] for p in q['previous']],join=q['join'],aliases=q['aliases'],
         issuer=[q['issuer'].get('territoryId'),q['issuer']['id']],receiver=[q['receiver'].get('territoryId'),q['receiver']['id']],
         nativeEndpoints=[actual['issuer']['id'],actual['target']['id']],endpointsAgree=endpointsAgree,eligibility=actual['requirements'],definition=n in defs,gates=defs.get(n,{}).get('gates',[]),dataReady=ready.get(n),missing=s['round2']['missingEvidence'],observe=s['round2']['observe']))
    assert len(set(q['id'] for q in reviewed))==184
    assert all(len(g['stations'])==5 for g in plans.values()),[(a,len(p['stations'])) for a,p in plans.items()]
    write('open.json',reviewed);write('first-five.json',plans)
    lines=['# 各職業鏈獨立驗收前五站','','每條鏈自自己的職業階段開始。括號內同名變體屬互斥選擇；先按原始職業或加入行會的條件選一個。職業首站的本職、前置主線、職業與魂石條件見 first-five.json 的 previous 及 open.json 的 eligibility。各鏈需分別準備已完成前置的合法角色。','']
    for abbr,p in plans.items():
        lines+=['## '+p['name']+'（'+abbr+'）','']
        for i,r in enumerate(p['stations'],1):
            alias='／'.join(map(str,[r['id'],*r['alternatives']]))
            prev='、'.join(map(str,r['previous'])) or '無任務前置'
            lines.append(f"{i}. Lv.{r['level']} {alias} {r['name']}。前置 {r['join']} {prev}；區域 {r['issuerTerritory']} 找 {r['issuer']} 接取，回報 {r['receiver']}。")
            lines.append(f"   {r['status']}。記錄接取、階段變更及回報；若未出現，先核對任務是否已列入 playable（{'是' if r['listed'] else '否'}）與指定前置。")
        lines.append('')
    (HERE/'first-five.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(len(plans),len(reviewed),len({s['id'] for p in plans.values() for s in p['stations']}))
if __name__=='__main__':
    play=read(ROOT/'data/original-client/quests/playable.json')['quests']
    main()
