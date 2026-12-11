"""Read B6 measured-plan entries without changing the generated scenes or capability gates."""
import argparse
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('observations',type=Path,help='object keyed by quest/interactions/index or quest/noScene/index')
args=parser.parse_args()
catalog={q['quest']:q for q in json.loads((HERE/'interactions.json').read_bytes())}
records=json.loads(args.observations.read_bytes())
if not isinstance(records,dict):
    parser.error('expected an object of measurements')
for key,observation in records.items():
    q,kind,index=key.split('/');q=int(q);index=int(index)
    if kind not in ('interactions','noScene') or index<0: raise ValueError(key)
    quest=catalog[q]; row=quest['rows' if kind=='interactions' else kind][index]
    if observation is None: continue
    seq=row['seq'] if kind=='interactions' else row['sequence']
    actor=row['actor'] if kind=='interactions' else row['actor']['id']
    if observation['seq']!=seq or observation['actor']!=actor: raise ValueError('identity drift: '+key)
    if not observation['build'] or not observation['traceRef']: raise ValueError('missing measurement source: '+key)
    events=observation['observedPlan']
    if not isinstance(events,list) or not events: raise ValueError('need explicit dispatch result: '+key)
    for e in events:
        # A confirmed no-scene interaction is explicitly represented by scene=null plus a server outcome.
        if e.get('scene') is not None and e['scene'] not in quest['luaScenes']: raise ValueError('scene absent in local build: '+key)
        if not all(k in e for k in ('scene','returnValues','nextSeq','outcome')): raise ValueError('incomplete observation: '+key)
    print(json.dumps({'selector':f'data/original-client/quests/scenes/{q}.json#/{kind}/{index}',
                      'identity':[seq,actor],'observedPlan':events,'traceRef':observation['traceRef']},ensure_ascii=False))

