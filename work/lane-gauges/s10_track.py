# Symbolic linear walk of each JobHud filler: which ClassJob ids it accepts, and for every number-array write
# (call 0x605130(array, index=edx, value=r8d)) the expression that produced the value. Output fillers.json.
# Conditional branches are not followed precisely: writes after a jcc are flagged 'cond'.
import sys, os, json, re; LG=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG); from _g import *
R = json.load(open(os.path.join(LG,'mgr_refs.json')))
FILLS = sorted(int(k,16) for k in R if 0xe7e000 <= int(k,16) < 0xe81000)
CAN = {}
for base in ['ax','bx','cx','dx','si','di','bp','sp']:
    for v in ('r'+base, 'e'+base, base, base[0]+'l' if base[1]=='x' else base+'l'):
        CAN[v] = 'r'+base
for n in range(8,16):
    for v in (f'r{n}', f'r{n}d', f'r{n}w', f'r{n}b'): CAN[v] = f'r{n}'
MEM = re.compile(r'(byte|word|dword|qword) ptr \[(\w+)(?: ([+-]) (0x[0-9a-f]+|\d+))?\]')
def mem(s, regs):
    m = MEM.search(s)
    if not m: return None
    base = regs.get(CAN.get(m.group(2), m.group(2)))
    off = int(m.group(4),0)*(1 if m.group(3)=='+' else -1) if m.group(4) else 0
    sz = {'byte':'u8','word':'u16','dword':'u32','qword':'u64'}[m.group(1)]
    if base == 'G': return f'{sz}[g+{off:#x}]'
    return f'{sz}[{m.group(2)}+{off:#x}]'
def val(s, regs):
    s = s.strip()
    if s in CAN: return regs.get(CAN[s], '?'+s)
    if re.fullmatch(r'-?(0x[0-9a-f]+|\d+)', s): return int(s,0)
    if 'ptr [' in s: return mem(s, regs) or s
    return s
def walk(a, end):
    regs, out, cond, lastcmp, cj = {}, [], False, None, []
    helpers = []
    for i in dis(a, end-a):
        m, ops = i.mnemonic, i.op_str
        if m == 'int3': break
        parts = [p.strip() for p in ops.split(',')] if ops else []
        t = rip_target(i)
        if m == 'mov' and t == 0x290de00: regs[CAN[parts[0]]] = 'G'; continue
        if t == 0x290de58 and m == 'cmp': cj.append(int(parts[1],0)); continue
        if m == 'test' and parts and isinstance(val(parts[0], regs), tuple):
            b = val(parts[0], regs)[1]; msk = int(parts[1],0); cj.extend(v for v in range(1,43) if ((v-b)&0xff)&msk == 0); continue
        if t == 0x290de58 and m == 'movzx': regs[CAN[parts[0]]] = 'CJ'; continue
        if m == 'cmp' and parts and val(parts[0], regs) == 'CJ': cj.append(val(parts[1], regs)); lastcmp=None; continue
        if m == 'sub' and parts and val(parts[0], regs) == 'CJ': regs[CAN[parts[0]]] = ('CJ-', val(parts[1], regs)); continue
        if m == 'cmp' and parts and isinstance(val(parts[0], regs), tuple):
            b = val(parts[0], regs)[1]; cj.extend(range(b, b + val(parts[1], regs) + 1)); continue
        if m.startswith('j') and m != 'jmp': cond = True
        if m == 'xor' and parts[0] == parts[1]: regs[CAN[parts[0]]] = 0; continue
        if m in ('mov','movzx','movsx','movsxd') and parts[0] in CAN:
            v = val(parts[1], regs)
            if regs.get(CAN[parts[0]]) == 'G' and v == 0: continue   # 'mov rdi, rsi(=0)' on the wrong-ClassJob path
            if m == 'movsx' and isinstance(v,str): v = v.replace('u8[','i8[').replace('u16[','i16[')
            regs[CAN[parts[0]]] = v; continue
        if m == 'lea' and parts[0] in CAN:
            mm = re.match(r'\[(\w+)(?: \+ (0x[0-9a-f]+|\d+))?\]', parts[1])
            if mm and CAN.get(mm.group(1)) in regs and isinstance(regs[CAN[mm.group(1)]], int):
                regs[CAN[parts[0]]] = regs[CAN[mm.group(1)]] + (int(mm.group(2),0) if mm.group(2) else 0)
            else: regs[CAN[parts[0]]] = '?lea'
            continue
        if m in ('shr','and','sar','shl','add','sub','imul','or') and parts and parts[0] in CAN and len(parts)==2:
            regs[CAN[parts[0]]] = f'({regs.get(CAN[parts[0]])} {m} {val(parts[1], regs)})'; continue
        if m in ('cmp','test'): lastcmp = (m, val(parts[0], regs), val(parts[1], regs)); continue
        if m.startswith('set'):
            regs[CAN[parts[0]]] = f'{m[3:]}({lastcmp})'; continue
        if m.startswith('cmov'): regs[CAN[parts[0]]] = f'{m}({regs.get(CAN[parts[0]])}|{val(parts[1],regs)}; {lastcmp})'; continue
        if m == 'call':
            tg = int(ops,16)-IB if ops.startswith('0x') else None
            if tg == 0x605130:
                out.append(dict(at=hex(i.address-IB), index=regs.get('rdx'), value=str(regs.get('r8')), cond=cond))
            else:
                if tg and regs.get('rcx') == 'G': helpers.append(tg)
                arg = regs.get('rcx'); arg = 'g' if arg == 'G' else arg
                nm = {0x7f2c60: 'ActionRow', 0x7f2de0: 'ActionParamRow', 0x9c7580: 'IsPvP'}.get(tg, f'fn_{tg:x}' if tg else None)
                regs['rax'] = f'{nm}({arg})' if tg else f'icall({ops})'
            for r in ('rcx','rdx','r8','r9','r10','r11'): regs.pop(r, None)
            continue
    return cj, out, helpers
res = {}
for a, b in zip(FILLS, FILLS[1:]+[0xe80c00]):
    cj, out, h = walk(a, b)
    res[hex(a)] = dict(classjobs=cj, writes=out, gauge_helpers=[hex(x) for x in h])
    print(hex(a), cj, len(out))
json.dump(res, open(os.path.join(LG,'fillers.json'),'w'), indent=1)
