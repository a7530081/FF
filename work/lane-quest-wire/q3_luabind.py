# Enumerate every Lua binding registered through 0x5bb950(L?, edx, r8=name, r9=fn) (and 0x5bb900 variants):
# name -> C function RVA, registering function. MEASURED-STATIC. Output out/q3_luabind.json / .txt
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _q import *
REG = [0x5bb950, 0x5bb900]
res = callers_many(REG)
rows = []
for tgt, sites in res.items():
    for site, kind in sites:
        ins = None
        for st in range(site - 0x30, site - 0x8):
            x = dis(st, site - st + 5)
            if x and x[-1].address - IB == site:
                ins = x; break
        if not ins: continue
        name = fn = None
        for i in ins[:-1]:
            t = rip_target(i)
            if i.mnemonic == 'lea' and t is not None:
                if i.op_str.startswith('r8,'):
                    s = rd(t, 80).split(b'\0')[0]
                    try: name = s.decode()
                    except: name = None
                elif i.op_str.startswith('r9,'):
                    fn = t
        f = func_of(site)
        if name:
            rows.append({'name': name, 'fn': f'{fn:x}' if fn else None, 'reg_fn': f'{f[0]:x}' if f else None, 'site': f'{site:x}', 'via': f'{tgt:x}'})
json.dump(rows, open(os.path.join(OUT, 'q3_luabind.json'), 'w'), indent=0)
save('q3_luabind.txt', '\n'.join(f"{r['name']:40s} fn={r['fn']} reg={r['reg_fn']}" for r in sorted(rows, key=lambda r: r['name'])) + '\n')
print(len(rows))
