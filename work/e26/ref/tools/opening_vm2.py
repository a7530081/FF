# Compact per-scene summary of the reference opening VM traces (read-only). Usage: opening_vm2.py <ref_root> <event_id>
import sys, json, gzip, os, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
root = sys.argv[1]; ev = int(sys.argv[2])
seen = set()
with gzip.open(os.path.join(root, 'modules/quest_dispatch/data/opening_scene_vm_native_constants.jsonl.gz'), 'rt', encoding='utf-8') as f:
    for i, line in enumerate(f, 1):
        o = json.loads(line)
        if o['opening_event_id'] != ev: continue
        vm = o['original_VM']; p = o['profile']
        key = (o['scene_id'], vm['trace_sha256'])
        tag = 'DUP' if key in seen else 'NEW'; seen.add(key)
        pp = {k: p[k] for k in ('sequence', 'scene_params', 'accept', 'territory_type', 'target_base_id') if k in p}
        extra = {k: v for k, v in p.items() if k not in pp and k not in ('quest_id', 'start_town', 'original_shared_helpers', 'engine_contracts_v2')}
        print('L%d scene %d %s profile %s extra %s calls %d ret %s err %s' % (i, o['scene_id'], tag, json.dumps(pp), json.dumps(extra, ensure_ascii=False)[:200], vm['engine_call_count'], json.dumps(vm['return_values'])[:120], vm['error']))
        if tag == 'NEW':
            tr = vm['_trace']
            for x in tr:
                s = json.dumps(x, ensure_ascii=False)
                print('      ', s[:260])
