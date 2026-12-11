# lane-attune loader: the e2_pe helpers over the run copy work/original-client-run/game/ffxiv_dx11.exe (read only;
# sha256 d0a0673b... = the study copy). Usage: from _pe import *; d.py <rva>[:n] prints disassembly.
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'original-client-study', 'e2_pe.py')
EXE_RUN = os.path.normpath(os.path.join(HERE, '..', 'original-client-run', 'game', 'ffxiv_dx11.exe'))
_code = open(SRC, encoding='utf-8').read().replace("os.path.join(os.path.dirname(__file__), 'ffxiv_dx11.exe')", repr(EXE_RUN))
_g = {'__name__': '_e2pe_run', '__file__': SRC}
exec(compile(_code, SRC, 'exec'), _g)
globals().update({k: v for k, v in _g.items() if not k.startswith('__')})


def dfunc(rva, n=0x400, stop_ret=True):
    out = []
    for i in dis(rva, n):
        out.append(f'{i.address-IB:08x}: {i.mnemonic} {i.op_str}')
        if stop_ret and i.mnemonic in ('ret', 'int3'):
            break
    return '\n'.join(out)


def dfn(rva):
    f = func_of(rva)
    if not f:
        return dfunc(rva)
    return dfunc(f[0], f[1] - f[0], stop_ret=False)


if __name__ == '__main__':
    assert EXE == EXE_RUN, EXE
    for a in sys.argv[1:]:
        r, _, n = a.partition(':')
        f = func_of(int(r, 16))
        print(f'==== {r}  func={tuple(hex(x) for x in (f or ()))}')
        print(dfunc(int(r, 16), int(n, 16), stop_ret=False) if n else dfn(int(r, 16)))
