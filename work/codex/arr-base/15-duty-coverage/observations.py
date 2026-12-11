"""Select only the encounter, exit and treasure observation fields used by the lane-duty builder."""
import argparse, gzip, json, re
from pathlib import Path

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--root',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
root=args.root.resolve()
read=lambda f:json.loads((root/f).read_bytes())
route={q['cfc'] for q in read('work/codex/arr-base/roadmap.json')['duties']}
zones={v['territoryType'] for v in read('data/original-client/catalogue/duties.json')['duties'] if v['id'] in route}
source=root/'work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/all_game_object_observations.jsonl.gz'
zone=re.compile(rb'"zone_id"\s*:\s*(\d+)')
rows=[]
with gzip.open(source,'rb') as stream:
    for line in stream:
        hit=zone.search(line)
        if not hit or int(hit[1]) not in zones:continue
        v=json.loads(line)
        if v['objecttype'] not in ('BattleNpc','EventObj','Treasure'):continue
        row={k:v.get(k) for k in ('objecttype','zone_id','base_id','nid','x','y','z')}
        extra=v.get('extra') or {}
        row['extra']={k:extra[k] for k in ('ItemID_'+str(j) for j in range(1,10)) if k in extra}
        rows.append(row)
args.output.write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
print(len(rows),'rows for',len(zones),'territories')
