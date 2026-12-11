"""Copy only known non-state fixtures from the owner project into the Codex work copy. No installs or services."""
from pathlib import Path
import json,hashlib,shutil
O=Path(__file__).resolve().parent;R=O.parents[2];W=O/'wt'
assert (W/'docs/MASTER-SPEC-V3.1.md').is_file(),'先建立隔離副本'
files=['work/e25c/out/playable-before-e25c.json','work/e24/quest-tools/out/playable.installed-before-e24.json','work/e25d/out/playable-before-e25d.json','work/quest-data/cache/records.json','work/e17/golden-default.json','work/e17/premerge/work_original-client-run_bridge_front.py','work/e17/premerge/work_original-client-run_zone_c.py','work/e19/re-world/weather_rates.json','evidence/jobs/quest-gates-applied.json']
for rel in ['work/lane-events/changed/data/original-client/npcs','work/lane-events/changed/data/original-client/quests']:
 files += [p.relative_to(R).as_posix() for p in (R/rel).rglob('*.json')]
result=[]
for rel in sorted(set(files)):
 assert 'state' not in Path(rel).parts
 src=R/rel;dst=W/rel;assert dst.resolve().is_relative_to(W.resolve())
 if src.is_file():dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst);result.append({'path':rel,'bytes':src.stat().st_size})
 else:result.append({'path':rel,'missing':True})
page_map=json.loads((W/'data/original-client/store/store-page-map.json').read_text(encoding='utf-8'))
for row in page_map['pages']:
 name=row['source'];assert Path(name).name==name
 for folder in ['work/original-client-run/store-pages','work/lane-store-impl/page/out']:
  src=R/folder/name
  if src.is_file() and hashlib.sha256(src.read_bytes()).hexdigest()==row['outSha256']:
   dst=W/'work/original-client-run/store-pages'/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst);result.append({'path':src.relative_to(R).as_posix(),'target':dst.relative_to(W).as_posix(),'hash_matches':True});break
 else:result.append({'page':name,'missing_matching_hash':True})
(O/'fixture-manifest.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print('fixtures',len(result),'missing',sum(bool(x.get('missing') or x.get('missing_matching_hash')) for x in result))
