"""Join every roadmap object quest to step objectives, actual frontend placements and EventAction candidates."""
import json
import sys
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARR = HERE.parent


def load(p):
    return json.loads(p.read_bytes())


def inventory(root):
    model = load(ARR / 'roadmap.json')
    ids = set(next(m['quest_ids'] for m in model['counts'] if m['token'] == 'eobj'))
    metadata = {m['id']: m for m in model['input_graph']}
    stations = defaultdict(list)
    for city, route in model['route_stations'].items():
        for n, stop in enumerate(route, 1):
            for q in stop['quests']:
                stations[q].append([city, n])
    base = root / 'data/original-client'
    defs = {q['questId']: q for q in load(base / 'quests/definitions-e25d.json')['quests']}
    scene_symbols = defaultdict(list)
    actions = defaultdict(list)
    for action in load(ARR.parent / 'lookups/05-event-actions.json')['declared_parameter_ids']:
        for use in action['uses']:
            if use['quest'] in (65913,65915) and use['symbol'].startswith('SEQ_') and use['symbol'].endswith(('EVENTACTIONOK','EVENTACTIONNO')):
                scene_symbols[use['quest']].append([use['symbol'],action['id']])
                continue
            actions[use['quest']].append([use['symbol'], action['id'], (action.get('row') or {}).get('CastTime')])

    @lru_cache(None)
    def placements(territory):
        path = base / f'npcs/{territory}.json'
        return load(path).get('eobjs', []) if path.is_file() else []

    rows = []
    for qid in sorted(ids, key=lambda q:(min((n for _,n in stations[q]), default=999),metadata[q]['kind'],q)):
        quest = defs.get(qid, {})
        steps = []
        for step in quest.get('steps', []):
            targets = []
            for obj in step.get('targetEobj', []):
                oid, terr, lvl = (obj.get(k) for k in ['eobjId','territoryId','levelRow'])
                found = sorted({p['instanceId'] for p in placements(terr) if p['eobjBaseId'] == oid})
                targets.append(dict(object=oid, territory=terr, levelRow=lvl, localInstances=found,
                                    exactLevelInstance=lvl in found))
            if targets or 'eobj' in step['type']:
                steps.append(dict(seq=step['seq'], kind=step['type'], targets=targets,
                                  todos=[{k:t.get(k) for k in ('index','qty','counter','counterMax')} for t in step['todos']],
                                  interactions=[{k:i.get(k) for k in ('actorId','trigger','headScene','confidence','completesStep')}
                                                for i in step['interactions'] if 'eobj' in str(i.get('trigger'))]))
        reasons = ['元件類型、讀條成功或取消、完成回報須同場核對'] if steps else ['缺可配對物件步驟或定義']
        if qid == 67636:
            reasons = ['08 層已修正 seq1 為對話；不再要求物件']
        if any(not t['exactLevelInstance'] for s in steps for t in s['targets']):
            reasons.append('部分 Level 未在前端本區 EObj 表精確對上')
        rows.append(dict(id=qid,name=metadata[qid]['name'],stations=stations[qid],steps=steps,
                         questActionCandidates=actions[qid],sceneBranches=scene_symbols[qid],reason=reasons))
    assert len(rows) == 144
    return rows


if __name__ == '__main__':
    rows = inventory(Path(sys.argv[1]))
    print(json.dumps(rows, ensure_ascii=False, indent=2))
