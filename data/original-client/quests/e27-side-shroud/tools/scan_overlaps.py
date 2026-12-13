"""Snapshot which other e27 lane folders mention a side-shroud quest id (text scan of their files; a CLUE, not a claim of ownership).
  python -I -B -X utf8 scan_overlaps.py <repo-root> > overlaps.json"""
from pathlib import Path
import sys, json, re, os, glob, collections
repo = sys.argv[1]
idx = json.load(open(os.path.join(repo, 'data/story/quests-index.json'), encoding='utf-8'))['quests']
TERR = {132, 133, 183, 148, 152, 153, 154, 204}
ids = {q['id'] for q in idx if q['expansion'] == '新生艾奧傑亞' and q['section'] == '支線任務' and q['issuer'] and q['issuer'].get('territoryId') in TERR and q['level'] <= 50}
hits = collections.defaultdict(set)
for f in sorted(glob.glob(os.path.join(repo, 'work/e27/lanes/*/*'))):
    parts = f.replace('\\', '/').split('/')
    lane = parts[parts.index('lanes') + 1]
    if lane == 'side-shroud' or os.path.isdir(f) or not f.endswith(('.patch', '.json', '.md', '.py')):
        continue
    if Path(f).resolve() != Path(repo).resolve() / 'work/e27/lanes' / lane / Path(f).name:
        raise ValueError('redirected lane file')
    t = open(f, encoding='utf-8', errors='ignore').read()
    for m in re.finditer(r'(?<!\d)(6[5-9]\d{3})(?!\d)', t):
        if int(m.group(1)) in ids:
            hits[str(int(m.group(1)))].add(lane)
print(json.dumps({'note': 'text scan of work/e27/lanes/*/ (other than side-shroud) for the quest id; a mention is a clue, not proof of ownership', 'mentions': {k: sorted(v) for k, v in sorted(hits.items())}}, ensure_ascii=False, indent=1))
