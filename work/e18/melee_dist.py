"""E18: distance player -> target at each player auto-attack / Effect in a zone log (read-only). ActorMove 222 = u16 rot, u16 flags,
u8 speed, u8, u16 x/y/z (e3.f2u16), u32; the hex logged after the 0x20-byte segment header + 0x10 IPC header."""
import math, re, sys
sys.path.insert(0, r'D:\Download\remake\work\original-client-run')
import e3_exp as e3
def u2f(v):
    return (v - 32768) * 1000.0 / 32767.0 if not hasattr(e3, 'u16f') else e3.u16f(v)
lines = open(sys.argv[1], encoding='utf-8', errors='replace').read().splitlines()
mon, me, out = {}, None, []
for ln in lines:
    m = re.match(r'(\d+\.\d+) \[z1 zone\] SEND ActorMove\(op 222, 16 B, src=(0x[0-9a-f]+)\).*hex=([0-9a-f]+)', ln)
    if m:
        h = bytes.fromhex(m.group(3)); p = h[-16:]
        x, y, z = (int.from_bytes(p[6 + 2*i:8 + 2*i], 'little') for i in range(3))
        mon[int(m.group(2), 16)] = (u2f(x), u2f(y), u2f(z))
    m = re.match(r'(\d+\.\d+) \[z1 zone\] E3 POS \w+ x=(\S+) y=(\S+) z=(\S+)', ln)
    if m: me = tuple(float(v) for v in m.groups()[1:])
    m = re.match(r'(\d+\.\d+) \[z1 zone\] E3 EFFECT player action (\d+) -> (0x[0-9a-f]+)', ln)
    if m and me:
        t = mon.get(int(m.group(3), 16))
        out.append((float(m.group(1)), int(m.group(2)), math.hypot(me[0] - t[0], me[2] - t[2]) if t else None))
ds = [d for _, _, d in out if d is not None]
for o in out[:8]: print('%.2f action %d dist %s' % (o[0], o[1], '%.2f' % o[2] if o[2] is not None else '?'))
if ds: print('n=%d known=%d min %.2f median %.2f max %.2f' % (len(out), len(ds), min(ds), sorted(ds)[len(ds)//2], max(ds)))
