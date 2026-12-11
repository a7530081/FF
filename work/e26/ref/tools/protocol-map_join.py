# Read-only join: reference S2C dispatch slots (CSV) vs project opcodes-tc-7.3.json, plus project-sent S2C opcodes.
# usage: python -I -B protocol-map_join.py <ref_slots_csv> <project_opcodes_json> <logs_summary_json>
import sys, csv, json
ref = {int(r['opcode']): r for r in csv.DictReader(open(sys.argv[1], encoding='utf-8'))}
pj = json.load(open(sys.argv[2], encoding='utf-8'))
proj = {e['opcode']: e for e in pj['server_zone']}
logs = json.load(open(sys.argv[3], encoding='utf-8'))
print('ref slots', len(ref), 'range', min(ref), max(ref), 'default', sum(r['default_branch'] == 'True' for r in ref.values()))
print('proj entries', len(proj), 'range', min(proj), max(proj), 'named', sum('name' in e for e in proj.values()))
mism = []; only_ref_nondefault = []; only_proj = []
for op, r in ref.items():
    p = proj.get(op)
    if p is None:
        if r['default_branch'] != 'True': only_ref_nondefault.append(op)
        continue
    a = int(r['branch_va'], 16) - 0x140000000; b = int(p['main_dispatch_case'], 16) if p.get('main_dispatch_case') else None
    if a != b: mism.append((op, hex(a), b if b is None else hex(b)))
for op in proj:
    if op not in ref: only_proj.append(op)
print('branch mismatches', len(mism), mism[:20])
print('ref non-default but absent in project', len(only_ref_nondefault), only_ref_nondefault[:40])
print('project entries outside ref', only_proj[:40])
dflt = {op for op, r in ref.items() if r['default_branch'] == 'True'}
pd = [op for op in proj if op in dflt]
print('project entries that ref marks default', len(pd), pd[:60])
print('ref anchored names:', [(op, r['anchored_name'], r['anchored_handler_va']) for op, r in ref.items() if r['anchored_name']])
print('-- project-sent S2C (from logs) check')
for e in logs['s2c']:
    op = e['op']; r = ref.get(op); p = proj.get(op)
    print(op, max(e['names'], key=e['names'].get), 'n=%d' % e['n'], 'refdefault=%s' % (r and r['default_branch']), 'branch', r and r['branch_va'],
          'projname=%s/%s' % (p and p.get('name'), p and p.get('label')), 'obf=%s' % (p and p.get('obfuscated')))
