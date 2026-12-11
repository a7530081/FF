from pathlib import Path
import json,hashlib,subprocess,io,tarfile
O=Path(__file__).resolve().parent;R=O.parents[2];g=['git','-c','safe.directory='+R.as_posix(),'-C',str(R)];base=json.loads((O/'base.json').read_text())['base'];snap=O/'replay';assert not snap.exists(),'replay exists: use it, do not overwrite'
lines=subprocess.check_output(g+['ls-tree','-r','--long',base]).decode().splitlines();selected=[];sizes={}
fixed={'work/e25d/tools/build_playable_e25d.py','data/original-client/quests/index-quests.json','data/story/msq/chain.json','data/original-client/quests/playable.json','data/original-client/quests/playable-blocked.json','data/original-client/quests/kill-bindings.json','data/original-client/quests/spawn-groups-e25d.json','data/original-client/quests/npc-placements-e25d.json','data/original-client/quest-battles/index.json','src/Reimagined.Runs/ClientQuests.cs'}
for line in lines:
 meta,f=line.split('\t',1)
 if f in fixed or any(f.startswith(p) and f.endswith('.json') for p in ['data/original-client/npcs/','data/original-client/spawns/','data/original-client/quests/scenes/']):selected.append(f);sizes[f]=int(meta.split()[-1])
missing=fixed-set(selected);assert not missing,missing
raw=subprocess.check_output(g+['archive','--format=tar',base,'--',*selected]);tar=tarfile.open(fileobj=io.BytesIO(raw));sources=[]
for info in tar:
 if info.isfile():
  f=Path(info.name);assert not f.is_absolute() and '..' not in f.parts;p=snap/f;p.parent.mkdir(parents=True,exist_ok=True);b=tar.extractfile(info).read();p.write_bytes(b);sources.append({'path':f.as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'source':'git:'+base})
for f in ['work/e25d/out/playable-before-e25d.json','work/quest-data/cache/records.json','work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/stats_questionable_combat_targets_community.jsonl.gz']:
 p=snap/f;p.parent.mkdir(parents=True,exist_ok=True);b=(R/f).read_bytes();p.write_bytes(b);sources.append({'path':f,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'source':'read-only current non-state fixture'})
(O/'replay-inputs.json').write_text(json.dumps({'base':base,'tracked_files':len(selected),'tracked_bytes':sum(sizes.values()),'fixtures':3,'files':sources},indent=2),encoding='utf-8');print('fixed snapshot',len(selected),'tracked bytes',sum(sizes.values()),'fixture bytes',sum(s['bytes'] for s in sources[-3:]))
