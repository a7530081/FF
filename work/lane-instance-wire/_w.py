# lane-instance-wire shared helpers (static, read-only). Reuses work/lane-flight/_lf.py -> work/original-client-study/e2_pe.py
# (exe copy sha256 D0A0673B..., byte-identical to work/original-client-run/game/ffxiv_dx11.exe).
# Run: work/original-client-study/venv/Scripts/python.exe -I -B work/lane-instance-wire/<script>.py
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'lane-flight'))
from _lf import *  # noqa
HERE = os.path.dirname(os.path.abspath(__file__))
OPC = json.load(open(os.path.join(ROOT, 'data', 'original-client', 'opcodes-tc-7.3.json'), encoding='utf-8'))
DISP = json.load(open(os.path.join(ROOT, 'work', 'original-client-study', 'e2_dispatch.json')))
SZ = json.load(open(os.path.join(ROOT, 'work', 'original-client-study', 'e2_sizes.json')))
SERVER = {e['opcode']: e for e in OPC['server_zone']}
BY_SLOT = {e['vtable_slot']: e for e in OPC['server_zone']}

def case_calls(op, n=0x80):
    """Call targets in the main-dispatch case of server opcode op (until the first jmp)."""
    b = DISP['B'].get(str(op))
    if not b:
        return None
    rva = int(b['target'], 16)
    out = []
    for i in dis(rva, n):
        if i.mnemonic == 'call' and i.op_str.startswith('0x'):
            out.append(int(i.op_str, 16) - IB)
        if i.mnemonic == 'jmp':
            break
    return out
