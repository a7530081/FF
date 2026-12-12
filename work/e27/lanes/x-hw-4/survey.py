"""x-hw-4 survey: slice 4 of 4 of the Heavensward main story. Read-only. Usage: python -I -B -X utf8 survey.py <repo root> <out json>
Order and slice come from the local Quest/ScenarioTree sheets (checked directly) and the projections data/story/quests/quests/<id>.json."""
import glob, hashlib, json, os, sys
from collections import defaultdict
ROOT = os.path.abspath(sys.argv[1]); OUT = sys.argv[2]
sys.path.insert(0, os.path.join(ROOT, 'tools', 'story'))
import _msq_schema as sheets
from pathlib import Path
EXD = Path(os.path.dirname(ROOT)) / 'FINAL FANTASY XIV TC' / '素材提取' / 'named_tables' / 'exd'

def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)

# 1. sheet order (direct): Quest rows Expansion==1 and JournalGenre in 3,4,5 that are in ScenarioTree, sorted by (ScenarioTree.Column6, id)
layout = load(os.path.join(ROOT, 'tools', 'story', 'tc-layout.json'))['sheets']['Quest']
assert hashlib.sha256(open(EXD / 'Quest.exh', 'rb').read()).hexdigest() == layout['headerSha256']
physical = {(k, o): n for n, k, o, _ in sheets.named_columns(EXD, 'Quest', None)[1]}
col = {physical[tuple(v)]: k for k, v in layout['fields'].items()}
sheets.MISSING_PAGES.clear()
quest = {i: {col[c]: v for c, v in r.items() if c in col} for i, r in sheets.read(EXD, 'Quest', want=set(col)).items()}
tree = sheets.read(EXD, 'ScenarioTree', want={'Column0', 'Column6'})
assert not sheets.MISSING_PAGES
src = [i for i in tree if i in quest and quest[i]['Expansion'] == 1 and quest[i]['JournalGenre'] in (3, 4, 5)]
src.sort(key=lambda i: (tree[i]['Column6'], i))
n = len(src); base, ex = divmod(n, 4)
sizes = [base + (1 if k < ex else 0) for k in range(4)]
start = sum(sizes[:3]); slice4 = src[start:]
print('sheet total', n, 'sizes', sizes, 'slice4', len(slice4), slice4[0], slice4[-1])
proj = {}
for i in slice4:
    proj[i] = load(os.path.join(ROOT, 'data', 'story', 'quests', 'quests', '%d.json' % i))
    p = proj[i]
    assert p['name'] == quest[i]['Name'], i
    assert [x['id'] for x in p['requirements']['previousQuests']] == [quest[i]['PreviousQuest.%d' % j] for j in range(3) if quest[i]['PreviousQuest.%d' % j]], i
    assert p['requirements']['classJobLevel'] == quest[i]['ClassJobLevel.0'], i
    assert p['scenarioTree']['orderKey'] == tree[i]['Column6'], i
# also: every projection with these filters equals the sheet set
pj = [load(f) for f in glob.glob(os.path.join(ROOT, 'data', 'story', 'quests', 'quests', '*.json'))]
pjset = {q['id'] for q in pj if q['expansion']['id'] == 1 and q['journal']['genreId'] in (3, 4, 5) and q.get('scenarioTree')}
assert pjset == set(src), (len(pjset), len(src))
json.dump({'total': n, 'sizes': sizes, 'slice': slice4, 'orderKeys': {i: tree[i]['Column6'] for i in slice4}}, open(OUT, 'w'), ensure_ascii=False, indent=1)
print('sheet checks ok')
