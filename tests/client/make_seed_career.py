"""Seeded career copy for rendered client runs (labelled seed: prerequisite completions and level written into a COPY of a throw-away save,
as tests/Reimagined.Server.Checks/StoryChecks.cs does through SeedStoryCompletion; the quest accept, spawn, kills and counting then go through the
real runtime). Never run against state/server-v31/careers.json.

    py -3 tests/client/make_seed_career.py <in-state-dir> <out-state-dir> [--level N] [--gil N] [--done id,id,...]
"""
import hashlib, json, shutil, sys
from pathlib import Path

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
if 'server-v31' in str(src.resolve()) or 'server-v31' in str(dst.resolve()):
    raise SystemExit('refusing to touch the live save')
level = 5
gil = None
done = [66130, 66106, 66131, 66207, 66086, 65839, 69388]
args = sys.argv[3:]
for i, a in enumerate(args):
    if a == '--level': level = int(args[i + 1])
    if a == '--gil': gil = int(args[i + 1])
    if a == '--done': done = [int(x) for x in args[i + 1].split(',')]
if dst.exists(): shutil.rmtree(dst)
shutil.copytree(src, dst)
path = dst / 'careers.json'
doc = json.loads(path.read_text(encoding='utf-8'))
payload = json.loads(doc['payload'])
for career in payload['careers'].values():
    if career.get('ownerId', '').startswith('companion'): continue
    career['mainScenario']['completedQuestIds'] = sorted(set(career['mainScenario'].get('completedQuestIds', [])) | set(done))
    career['rewardedQuestIds'] = sorted(set(career.get('rewardedQuestIds', [])) | set(done))
    if gil is not None: career['gil'] = gil
    career['progress'].setdefault(career['selectedJobId'], {})['level'] = level
    career['progress'][career['selectedJobId']]['experience'] = 0
text = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
doc['payload'] = text
doc['sha256'] = hashlib.sha256(text.encode('utf-8')).hexdigest().upper()
path.write_text(json.dumps(doc, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
for extra in ('careers.json.previous',):
    (dst / extra).unlink(missing_ok=True)
print('seeded', len(payload['careers']), 'careers: level', level, 'done', done)
