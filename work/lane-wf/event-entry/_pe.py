import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..', 'lane-attune')))
sys.dont_write_bytecode = True
from importlib import util
spec = util.spec_from_file_location('_la_pe', os.path.normpath(os.path.join(HERE, '..', '..', 'lane-attune', '_pe.py')))
m = util.module_from_spec(spec); spec.loader.exec_module(m)
globals().update({k: v for k, v in vars(m).items() if not k.startswith('__')})
if __name__ == '__main__':
    for a in sys.argv[1:]:
        r, _, n = a.partition(':')
        f = func_of(int(r, 16))
        print(f'==== {r}  func={tuple(hex(x) for x in (f or ()))}')
        print(dfunc(int(r, 16), int(n, 16), stop_ret=False) if n else dfn(int(r, 16)))
