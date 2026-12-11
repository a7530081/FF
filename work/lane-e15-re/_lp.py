# lane-e15-re loader shim: reuse travel-re/_pe.py (read-only study loader over the exe copy work/original-client-study/ffxiv_dx11.exe).
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'travel-re'))
from _pe import *  # noqa
