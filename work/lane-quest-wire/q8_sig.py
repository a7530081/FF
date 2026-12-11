# Signature scan (ClientStructs REF signatures) over .text. Usage: q8_sig.py "44 89 44 24 ?? 53 41 54 41 56" ...
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _q import *
from _lf import _seg
lo, seg = _seg()
out = []
for sig in sys.argv[1:]:
    rx = b''.join(b'.' if t == '??' else re.escape(bytes([int(t, 16)])) for t in sig.split())
    hits = [lo + m.start() for m in re.finditer(rx, seg, re.S)]
    out.append(f'{sig} -> ' + ' '.join(f'{h:x}' for h in hits[:10]) + (f' (+{len(hits)-10})' if len(hits) > 10 else ''))
print('\n'.join(out))
open(os.path.join(OUT, 'q8_sig.txt'), 'a').write('\n'.join(out) + '\n')
