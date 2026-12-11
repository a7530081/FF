# Read-only: index the reference static S2C dispatch graph (jsonl.gz) by opcode and by call target.
# usage: python -I -B protocol-map_graph.py <graphs.jsonl.gz> <project_opcodes.json> [target_va ...] [op:<n> ...]
import sys, gzip, json
g = [json.loads(l) for l in gzip.open(sys.argv[1], 'rt', encoding='utf-8')]
proj = {e['opcode']: e for e in json.load(open(sys.argv[2], encoding='utf-8'))['server_zone']}
by_t = {}; by_op = {}
labels = {}
for r in g:
    for op in r['opcodes']: by_op[op] = r
    for c in r['calls']:
        by_t.setdefault(c['target'], set()).update(r['opcodes'])
        if c.get('source_labels'): labels[c['target']] = c['source_labels']
print('branches', len(g), 'opcodes', len(by_op), 'targets', len(by_t), 'labelled targets', len(labels))
def nm(op):
    p = proj.get(op) or {}
    return '%d%s' % (op, ('=' + p['name'] + '/' + p.get('label', '?')) if p.get('name') else '')
for a in sys.argv[3:]:
    if a == 'labels':
        for t, l in sorted(labels.items()): print(t, l, [nm(o) for o in sorted(by_t[t])])
    elif a.startswith('op:'):
        op = int(a[3:]); r = by_op.get(op)
        if not r: print(op, 'NOT IN GRAPH (default slot?)'); continue
        print(nm(op), 'branch', r['branch'], 'shared with', r['opcodes'], 'calls', [(c['target'], c.get('source_labels')) for c in r['calls']], 'ipc_refs', r['ipc_references'][:12], 'n_ins', r['static_instruction_count'])
    else:
        print(a, [nm(o) for o in sorted(by_t.get(a, []))])
