"""Check historical data blockers and isolate untyped steps excluded by the E25d generator."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARR = HERE.parent


def read(p):
    return json.loads(p.read_bytes())


def inventory(root, records):
    graph=read(ARR/'roadmap.json')
    historical={q['id']:q for q in graph['historical_data56']['quests']}
    ids=set(next(r['quest_ids'] for r in graph['counts'] if r['token']=='data'))
    definitions={q['questId']:q for q in read(root/'data/original-client/quests/definitions-e25d.json')['quests']}
    sources=read(records)
    output=[]
    for status in read(ARR/'quest-status.json'):
        qid=status['id']
        if qid not in ids:
            continue
        quest=definitions.get(qid)
        subset=historical.get(qid)
        reason=subset['category'] if subset else '共鳴能力'
        unknown=[]
        if quest is None:
            native=read(root/f'data/story/msq/quests/{qid}.json')
            record=sources[str(qid)]
            for step in record['steps']:
                if step['type']!='unknown':
                    continue
                unknown.append(dict(seq=step['seq'],text=[t['text'] for t in step['todos']],
                                    area=[a for t in step['todos'] for a in t.get('areaLevelRows',[])],
                                    emoteIds=step.get('emoteIds'),emoteName=step.get('emoteName'),
                                    nativeContent=native['content'], nativeObjectiveFile=f'data/story/msq/quests/{qid}.json'))
            if record['completeness']['stepsTyped'] or not unknown:
                raise ValueError(f'changed generator exclusion for {qid}')
        output.append(dict(id=qid,name=status['name'],stations=status['stations'],category=reason,
                           historicalReasons=(subset or {}).get('data_origin_reasons',[]),
                           definitionPresent=quest is not None, currentGates=(quest or {}).get('gates',[]),
                           currentCapabilities=(quest or {}).get('capabilities',[]),
                           unknownSteps=unknown, installed=status['installed']))
    assert len(historical)==56 and len(output)==63
    return output


if __name__=='__main__':
    print(json.dumps(inventory(Path(sys.argv[1]),Path(sys.argv[2])),ensure_ascii=False,indent=2))
