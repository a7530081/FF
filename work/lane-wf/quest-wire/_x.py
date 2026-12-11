# lane-wf/quest-wire helpers: reuse lane-quest-wire/_q.py (static, read-only)
import sys, os
_H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_H, '..', '..', 'lane-quest-wire'))
sys.path.insert(0, os.path.join(_H, '..', '..', 'lane-attune'))
from _q import *  # noqa
from _lf import _seg  # noqa
OUTD = os.path.join(_H, 'out'); os.makedirs(OUTD, exist_ok=True)
def sv(name, text):
    open(os.path.join(OUTD, name), 'w', encoding='utf-8').write(text)
