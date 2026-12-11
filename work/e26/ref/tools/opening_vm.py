# Summarise the reference's opening scene VM traces (read-only). Usage: opening_vm.py <ref_root> [event_id] [scene] [file]
import sys, json, gzip, os, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
root = sys.argv[1]
ev = int(sys.argv[2]) if len(sys.argv) > 2 else None
sc = int(sys.argv[3]) if len(sys.argv) > 3 else None
fn = sys.argv[4] if len(sys.argv) > 4 else 'opening_scene_vm_native_constants'
def short(o, n=300):
    s = json.dumps(o, ensure_ascii=False)
    return s if len(s) <= n else s[:n] + '...'
with gzip.open(os.path.join(root, 'modules/quest_dispatch/data/%s.jsonl.gz' % fn), 'rt', encoding='utf-8') as f:
    for i, line in enumerate(f, 1):
        o = json.loads(line)
        if ev is None:
            vm = o['original_VM']
            print(i, o['opening_event_id'], o['scene_id'], short(o['profile'], 200), '| VM keys', list(vm.keys()) if isinstance(vm, dict) else type(vm), '|', short({k: v for k, v in vm.items() if not isinstance(v, (list, dict))}, 300) if isinstance(vm, dict) else '')
        elif o['opening_event_id'] == ev and (sc is None or o['scene_id'] == sc):
            print('---- line', i, 'scene', o['scene_id'], 'profile', short(o['profile'], 400))
            vm = o['original_VM']
            for k, v in vm.items():
                if isinstance(v, list):
                    print('  ', k, 'n=%d' % len(v))
                    for x in v[:80]:
                        print('     ', short(x, 360))
                else:
                    print('  ', k, short(v, 600))
