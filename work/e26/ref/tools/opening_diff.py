# Compare the reference's Opening sheet bindings with the project's local decode (read-only). Usage: opening_diff.py <ref_root> <project_root>
import sys, json, os, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
root, proj = sys.argv[1], sys.argv[2]
ref = json.load(open(os.path.join(root, 'modules/quest_dispatch/data/opening_parameter_bindings.json'), encoding='utf-8'))
city = {1245185: 'limsa', 1245186: 'gridania', 1245187: 'uldah'}
for row in ref['rows']:
    c = city[row['opening_event_id']]
    loc = json.load(open(os.path.join(proj, 'data/story/opening/%s.json' % c), encoding='utf-8'))
    ok = loc['openingRow'] == row['opening_event_id'] and loc['openingLabel'] == row['class_namespace'] and loc['firstQuest']['questId'] == row['first_Quest_id_raw_column_1']
    d = loc['defines']; same = diff = missing = 0; notes = []
    for b in row['parameter_bindings']:
        s, v = b['symbol'], b['value']
        if not s: continue
        e = d.get(s)
        if e is None:
            missing += 1; notes.append('%s=%s not in local defines' % (s, v)); continue
        lv = e.get('levelId', e.get('cutsceneId', e.get('bgmId', e.get('value', e.get('id'))))) if isinstance(e, dict) else e
        if lv == v: same += 1
        else: diff += 1; notes.append('%s ref %s local %s' % (s, v, json.dumps(e, ensure_ascii=False)[:120]))
    extra = [k for k in d if k not in {b['symbol'] for b in row['parameter_bindings']}]
    print(c, 'row/label/firstQuest match:', ok, '| bindings', len([b for b in row['parameter_bindings'] if b['symbol']]), 'same', same, 'diff', diff, 'missing-local', missing, 'local-only', extra)
    for n in notes: print('    ', n)
    print('    script sha', row['raw_sha256'][:16], row['logical_paths'])
