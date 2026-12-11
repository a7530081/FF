# lane-gauges shared helper: reuse lane-flight/_lf.py (static, read-only over the exe copy in original-client-study).
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lane-flight'))
from _lf import *  # noqa
