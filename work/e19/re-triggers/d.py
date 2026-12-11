import sys
sys.path.insert(0, r'D:\Download\remake\work\lane-flight')
from _lf import *
a = int(sys.argv[1],16); n = int(sys.argv[2],16)
print(dfunc(a, n))
