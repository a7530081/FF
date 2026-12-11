# Read-only: look up ActorControl categories in the reference table and verify the table against our exe.
# usage: python -I -B protocol-map_ac.py <table.json.gz> <exe> <cat,cat,...>
import sys, gzip, json, struct, collections
t = json.load(gzip.open(sys.argv[1], 'rt', encoding='utf-8'))
exe = open(sys.argv[2], 'rb').read()
pe = struct.unpack_from('<I', exe, 0x3c)[0]; nsec = struct.unpack_from('<H', exe, pe + 6)[0]; opt = struct.unpack_from('<H', exe, pe + 20)[0]
secs = [struct.unpack_from('<IIII', exe, pe + 24 + opt + 40 * i + 8) for i in range(nsec)]
def off(rva):
    for vs, va, rs, ro in secs:
        if va <= rva < va + max(vs, rs): return ro + rva - va
bad = 0
for e in t:
    rel = struct.unpack_from('<I', exe, off(int(e['entry_va'], 16) - 0x140000000))[0]
    if 0x140000000 + rel != int(e['target_va'], 16): bad += 1
cnt = collections.Counter(e['target_va'] for e in t); dflt, n = cnt.most_common(1)[0]
print('entries', len(t), 'mismatch vs exe jump table', bad, 'most common target (default)', dflt, n)
by = {e['category']: e for e in t}
for c in sys.argv[3].split(','):
    c = int(c, 0); e = by.get(c)
    print(c, hex(c), 'OUT OF TABLE' if e is None else (e['target_va'] + (' DEFAULT' if e['target_va'] == dflt else '')))
