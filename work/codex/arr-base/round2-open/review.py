"""Reconcile the 351 historical OPEN decisions against the integrated baseline."""
import json
import subprocess
import re
import ast
from character_routes import solve
from collections import Counter, defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parent
ARR = OUT.parent
ROOT = ARR.parents[2]
BASE = 'c7c326c'


def original(path):
    return subprocess.check_output(['git', '-c', 'safe.directory=' + ROOT.as_posix(), '-C', str(ROOT), 'show', BASE + ':' + path])


def arr_json(path):
    return json.loads(original('work/codex/arr-base/' + path))


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def catalog(filename, key='quests'):
    doc = json.loads(original('data/original-client/quests/' + filename))
    return {q['questId']: q for q in doc[key]}


def main():
    quests = arr_json('quest-status.json')
    by_id = {q['id']: q for q in quests}
    interactions = {q['quest']: q for q in arr_json('scene-coverage/interactions.json')}
    plan, seen = [], set()
    for task in arr_json('scene-coverage/schedule.json'):
        q = task['quest']
        for i in task['measure']:
            row = interactions[q]['rows'][i]
            assert i == row['index'] and (q, i) not in seen
            seen.add((q, i))
            candidates = row['candidates']
            plan.append(dict(quest=q, interaction=i, seq=row['seq'], actor=row['actor'], candidates=candidates,
                sourceConfidence=row['confidence'], sourceClass=row['R10class'], conflict=row['conflict'],
                stations=by_id[q]['stations'], trigger=row['trigger'],
                proposedProbe=['scenetest play %s %s target=%s' % (q,n,row['actor'] if row['actor'] < 2000000 else '<0xGameObjectId>') for n in candidates],
                selector=f'{q}/interactions/{i}'))
    assert len(plan) == 440
    plan.sort(key=lambda r:(0 if 'limsa' in r['stations'] else 1, min(r['stations'].values(),default=9999),r['quest'],r['seq'],r['interaction']))
    batches=[plan[i:i+20] for i in range(0,len(plan),20)]
    assert len(batches)==22 and all(len(b)==20 for b in batches)
    routes = arr_json('roadmap.json')['route_stations']
    per_city = {city: [] for city in ('limsa','gridania','uldah')}
    alternatives = {}
    for city, route in routes.items():
        for station in route:
            if len(station['quests']) > 1:
                key = station['key']
                alternatives[key] = sorted(set(station['quests']) & {r['quest'] for r in plan})
    assert alternatives['1180:shared'] == [66216,66217]
    assert not any(ids for key,ids in alternatives.items() if key != '1180:shared')
    for r in plan:
        # Choose Black Maelstrom on the Limsa route, Twin Adder on the Gridania route.
        city = ({66216:'gridania',66217:'limsa'}.get(r['quest']) or
                next((c for c in per_city if c in r['stations']), 'limsa'))
        per_city[city].append(r)
    witnesses = {c:next(r['quest'] for r in plan if set(r['stations']) == {c}) for c in per_city}
    assert sum(map(len,per_city.values())) == len(plan) and len(set(witnesses.values()))==3
    route_model = dict(minimumCharacterRoutesInStationModel=3, cityExclusiveWitness=witnesses,
        conditions='一場指同一角色、固定起始城及軍團的一條不限時路線；假設其他任務已可承接、可轉職、可逐一試播及重試。只對已知三城站序與互斥站證明，不保證目前可完成。',
        lowerBound='三個互斥起始城各有至少一個專屬任務需自然觸發。用同一角色不能覆蓋兩個起始城。',
        upperBound='下表把每個優先互動分配一次。1180:shared 的雙蛇與黑渦兩個觀察分給不同角色；其餘互斥站無優先觀察。共通與可轉職項優先分給第一場，剩餘兩場只收該角色才能做的觀察。',
        alternativeTargets=alternatives,
        routes=[dict(city=c,company={'limsa':'黑渦團','gridania':'雙蛇黨','uldah':'恆輝隊'}[c],
                     count=len(items),quests=list(dict.fromkeys(r['quest'] for r in items)),
                     observations=[r['selector'] for r in items]) for c,items in per_city.items()])
    aliases={int(k):v for k,v in json.loads(original('data/original-client/quests/playable.json'))['aliases'].items()}
    closure=solve(ROOT,arr_json('roadmap.json'),plan,aliases,catalog('definitions-e25d.json'))
    route_model['nativeClosure']=closure
    route_model['routes']=closure['routes']
    print('native missing',closure['uncovered'],closure['missingSource'],[(r['city'],r['count']) for r in closure['routes']])
    write(OUT/'sessions.json', dict(base=BASE,routeModel=route_model,definition='每個觀察是獨立任務／互動，候選逐一試播；每個排程批次最多 20 個觀察，允許切換角色、地點及階段。這是工作量模型，不是自然遊玩場數。',
        minimumBatchesAtCapacity20=22,proof='440 個不同互動，每批最多 20 個至少 22 批；以下不重複排入 22 批。無限制長度及切換次數的人工試播理論下限為 1。自然遊玩的時間、路線、前置與每次成功數未知，實際登入場數 OPEN。',
        protocol='485b575 規格與 c7c326c:work/e26/specs/limsa-65643-testplay.md B2；輸入為逐條 scenetest play，不支援批次 JSON。個別命令為規格提案，僅在操作者確認目標實例且功能實裝時適用。受控試播只能證明畫面和回傳，自然互動才證明正確場景與任務推進。',
        batches=[dict(batch=i+1,quests=list(dict.fromkeys(r['quest'] for r in b)),observations=b) for i,b in enumerate(batches)]))
    blocked=catalog('playable-blocked-e25d.json','blocked')
    play=catalog('playable.json')
    defs=catalog('definitions-e25d.json')
    front = original('work/original-client-run/event_flow.py').decode('utf-8-sig')
    caps = ast.literal_eval(re.search(r'^SUPPORTED_CAPABILITIES = (\{[^}]+\})', front, re.M)[1])
    by_obs=defaultdict(list)
    for row in plan:
        by_obs[row['quest']].append(row)
    changes=[]
    for q in quests:
        if q['status']!='OPEN':
            continue
        n=q['id']
        gates=defs.get(n,{}).get('gates',[])
        reasons=blocked.get(n,{}).get('reasons',[])
        scenes=by_obs[n]
        gaps=q['graphGapsAtRoadmapBaseline']
        evidence=dict(baseline=BASE,definition=n in defs,installed=n in play,definitionGates=gates,
                      excludedBecause=reasons,observationKeys=[r['selector'] for r in scenes])
        required = {int(value) for reason in [*gates,*reasons] for group in re.findall(r'steps \[([\d, ]+)\]', reason) for value in group.split(',')}
        supports = set(blocked.get(n,{}).get('capabilities',[])) <= caps
        covers = required and required <= {r['seq'] for r in scenes if r['candidates']}
        if supports and covers and scenes and set(gaps)=={'scene-order'} and n in defs and not q['blockedCapabilities'] and all('order alone' in r for r in [*gates,*reasons]) and (gates or reasons):
            q['status']='等實機'
            q['reason']='目前唯一已列障礙為場景排序，具體互動及候選已定位；自然觸發順序尚待量測，正式可玩清單仍受門檻限制。'
            changes.append(n)
        if scenes:
            s=scenes[0]
            need=f"任務 {n} 階段 {s['seq']}，目標 {s['actor']}，互動 {s['interaction']} 缺自然分派場景及回傳後序列；候選 {s['candidates']}。"
            step='自然接觸目標，記錄事件開始、場景及回傳，再查任務階段；人工選播只核對畫面。'
        else:
            s=q['followup']['step'] or {}
            need=f"任務 {n} 階段 {s.get('seq','未知')} 缺 {s.get('kind','原生條件映射')} 完成時的事件與服務端階段紀錄。"
            if reasons or gates:
                need+=' 對應限制：'+' / '.join(dict.fromkeys([*gates,*reasons]))
            step=f"從當前階段對照 NPC {s.get('actors',[])}／物件 {s.get('objects',[])} 觸發，記錄拒絕或完成條件、目標實例與下一階段。"
        evidence.update(missingEvidence=need,observe=step)
        q['round2']=evidence
    ready = json.loads((OUT/"ready-evidence.json").read_bytes())["quests"]
    by_id = {q["id"]: q for q in quests}
    for row in ready:
        q = by_id[row["id"]]
        caps = ", ".join(row["waitsForFront"])
        q["reason"] = f"已在生成器的 data-ready 佇列，等待前端能力 {caps}；未安裝至 playable。"
        q["round2"]["readyEvidence"] = {"file":"round2-open/ready-evidence.json","id":row["id"]}
        if row.get("rulesReplay"):
            q["reason"] += " 正式 QuestRules 已離線走到回報階段 255。"
            q["round2"]["missingEvidence"] = "原版前端能否在正確階段建立事件敵人並只接受該實例的完成事件。"
            q["round2"]["observe"] = f"逐一核對階段 {row['rulesReplay']['k1']} 的實例身分、消失事件、重複死亡拒絕與回報。"
    assert sum('round2' in q for q in quests)==351
    write(ARR/'quest-status.json',quests)
    first=['## 第一場實機建議走的 20 項','','先用利姆薩線，以下為第一批可準備的 20 個互動。遇到未實裝前置即記錄阻點；試播結果與自然互動紀錄分開。','']
    for i,r in enumerate(batches[0],1):
        first.append(f"{i}. 利姆薩第 {r['stations']['limsa']} 站，任務 {r['quest']} 階段 {r['seq']}、目標 {r['actor']}、互動 {r['interaction']}。核對場景 {r['candidates']} 與回傳後階段。")
    first+=['','同一角色固定起始城及軍團，假設可轉職、可重試、所有必要前置可完成，三城互斥至少需 3 條角色路線，排程已構造 3 條。每條的任務、互動及軍團見 JSON。22 批只是選擇每批最多 20 個時的分段；實際登入場數取決於阻擋及中斷。','','其餘批次與逐候選試播參數見 [440 項觀察排程](round2-open/sessions.json)。','']
    old=original('work/codex/arr-base/live-batch.md').decode('utf-8-sig').splitlines()
    (ARR/'live-batch.md').write_text('\n'.join([old[0],'',*first,*old[1:]])+'\n',encoding='utf-8')
    write(OUT/'review.json',dict(base=BASE,reviewed=351,promoted=changes,states=dict(Counter(q['status'] for q in quests)),
         totalObservations=len(plan),uniqueQuests=len(by_obs.keys() & {r['quest'] for r in plan}),batchCount=len(batches)))

if __name__=='__main__':
    main()
