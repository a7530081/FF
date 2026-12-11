# Print the reference's route steps for given quests (read-only). Usage: opening_route.py <ref_root> <quest_id>...
import sys, json, gzip, os, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
root = sys.argv[1]; want = {int(x) for x in sys.argv[2:]}
with gzip.open(os.path.join(root, 'modules/quest_execution/data/quest_progress_execution.jsonl.gz'), 'rt', encoding='utf-8') as f:
    for i, line in enumerate(f, 1):
        o = json.loads(line)
        if o.get('quest_id') in want:
            print('== line', i, 'quest', o['quest_id'], 'keys', list(o.keys()))
            for k, v in o.items():
                if isinstance(v, list):
                    print('  ', k, len(v))
                    for x in v[:8]: print('      ', json.dumps(x, ensure_ascii=False)[:420])
                elif isinstance(v, dict): print('  ', k, json.dumps(v, ensure_ascii=False)[:500])
                else: print('  ', k, str(v)[:200])
