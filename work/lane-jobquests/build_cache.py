"""Step 1 (lane-jobquests): records for the later-job unlock quests and their direct prerequisite quests.
Reuses work/quest-data/build_quest_steps.py (load_ctx, build_record only; main() is never called) and work/lane-scenes build_scenes.build_one.
Writes only under work/lane-jobquests/cache/.  Run: python -I -B build_cache.py"""
import sys, json
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT/'work/quest-data')); sys.path.insert(0, str(ROOT/'work/lane-scenes'))
sys.stdout.reconfigure(encoding='utf-8')
CACHE = HERE/'cache'; CACHE.mkdir(exist_ok=True)
import build_quest_steps as B
import scene_mapper as M
import sapphire_ref as SR
import build_scenes as BS
LATER = ['DRK','AST','MCH','SAM','RDM','GNB','DNC','RPR','SGE','VPR','PCT','BLU']
jobq = {}
ids = {}
for j in LATER:
    d = json.load(open(ROOT/f'data/story/jobquests/{j}.json', encoding='utf8'))
    uq = d['classJob']['unlockQuestId']
    jobq[j] = dict(unlockQuestId=uq, soulCrystalItemId=d['classJob'].get('soulCrystalItemId'))
    ids[uq] = j
ctx = B.load_ctx()
recs = {}
want = {}
for uq, j in ids.items():
    want[uq] = ('later-job-unlock', j)
    for p in ctx.quests[uq]['requirements']['previousQuests']:
        pid = p['id'] if isinstance(p, dict) else p
        want.setdefault(pid, ('later-job-prerequisite', j))
for qid, (role, j) in sorted(want.items()):
    recs[qid] = B.build_record(ctx, qid, [{"group": "later-job", "name": j, "role": role}], None)
json.dump(recs, open(CACHE/'records-later.json','w',encoding='utf8'), ensure_ascii=False)
json.dump(jobq, open(CACHE/'later-jobq.json','w',encoding='utf8'), ensure_ascii=False, indent=1)
# scene maps (build_one only; nothing written outside cache)
by = SR.load_methods()
BS.PLAN = {}
sd = CACHE/'scenes-later'; sd.mkdir(exist_ok=True)
noscene = []
for qid, rec in recs.items():
    sc = M.load_scene(qid)
    if not sc: noscene.append(qid); continue
    doc = BS.build_one(str(qid), rec, sc, by, None)
    json.dump(doc, open(sd/f'{qid}.json','w',encoding='utf8'), ensure_ascii=False, indent=1)
print('records', len(recs), 'no scene', noscene)
