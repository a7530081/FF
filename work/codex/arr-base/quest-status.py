"""Inventory every ARR quest and arrange the live checks by each city's actual station order."""
import argparse
import ast
import json
import re
from collections import Counter
from coverage_evidence import evidence
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def inventory(root):
    model = read(HERE / 'roadmap.json')
    data = root / 'data/original-client/quests'
    catalog = {q['questId']: q for q in read(data / 'definitions-e25d.json')['quests']}
    play = {q['questId']: q for q in read(data / 'playable.json')['quests']}
    front = (root / 'work/original-client-run/event_flow.py').read_text(encoding='utf-8-sig')
    caps = ast.literal_eval(re.search(r'^SUPPORTED_CAPABILITIES = (\{[^}]+\})', front, re.M)[1])
    rules = (root / 'src/Reimagined.Runs/ClientQuests.cs').read_text(encoding='utf-8-sig')
    rule_line = next(line for line in rules.splitlines() if ' FrontServedCapabilities = ' in line)
    assert caps == set(re.findall(r'"([^"]+)"', rule_line))
    stations = {}
    for city, route in model['route_stations'].items():
        for index, station in enumerate(route, 1):
            for quest in station['quests']:
                stations.setdefault(quest, {})[city] = index
    kill = read(HERE / '10-kill-binding/legacy-name-sync/audit.json')
    by_quest = {}
    for candidate in kill['rows']:
        by_quest.setdefault(candidate['quest'], []).append(dict(seq=candidate['seq'], base=candidate['base'],
                                                               decision=candidate['decision']))
    per_quest = evidence()
    rows = []
    for node in model['input_graph']:
        qid = node['id']
        q = catalog.get(qid, {})
        raw = play.get(qid)
        missing = sorted(set(raw.get('capabilities', [])) - caps) if raw else []
        gates = q.get('gates', [])
        status = 'OPEN'
        if not q:
            reason = '定義缺失，已對照 definitions-e25d 與可玩清單'
        elif gates:
            reason = '；'.join(dict.fromkeys(gates))
        elif missing:
            reason = '前端及規則能力清單缺 ' + ', '.join(missing)
        elif raw is None:
            reason = '有定義，但未安裝進 playable；需核對生成與排除原因'
        else:
            status = '等實機'
            reason = '已列入 playable 且通過兩端能力篩選；需同場核對接取、階段更新與回報'
        source = 'data/original-client/quests/scenes/' + str(qid) + '.json'
        steps = [dict(seq=s['seq'], kind=s['type'], actors=[a['enpcBaseId'] for a in s.get('targetEnpc', [])],
                      objects=[a.get('eobjId') for a in s.get('targetEobj', []) if isinstance(a,dict)])
                 for s in q.get('steps', [])]
        witness = next((s for s in steps if s['kind'] not in ('accept','report','talk')), steps[0] if steps else None)
        followup = dict(step=witness,
                        observe='同一角色從接取經指定階段至回報，逐次核對實例、事件完成、序列與任務獎勵',
                        source=source if 'scene-order' in node['missing'] else 'data/original-client/quests/definitions-e25d.json',
                        field='interactions[].headScene / playPlan' if 'scene-order' in node['missing'] else 'steps[].type / seq / targetEnpc / targetEobj',
                        prerequisiteScope='任務自身的驗收；前置任務及職業限制另按 requirements 判定')
        rows.append(dict(id=qid, name=node['name'], kind=node['kind'], stations=stations.get(qid, {}),
                         status=status, reason=reason, followup=followup, steps=steps, installed=raw is not None,
                         sceneSource=source if (root / source).exists() else None, blockedCapabilities=missing,
                         coverage=per_quest.get(qid, []), killNameReview=by_quest.get(qid, []), graphGapsAtRoadmapBaseline=node['missing'], prerequisites=node['requires'], join=node['previous_join']))
    assert len({q['id'] for q in rows}) == len(rows) == 521
    assert Counter(q['kind'] for q in rows) == {'main':298,'class':183,'other':40}
    assert all(q in {r['id'] for r in rows} for q in stations)
    rows.sort(key=lambda q:(int(not q['stations']), min(q['stations'].values(), default=9999), q['kind'], q['id']))
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout', type=Path)
    args = parser.parse_args()
    rows = inventory(args.checkout.resolve(strict=True))
    (HERE / 'quest-status.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(Counter(r['status'] for r in rows))
