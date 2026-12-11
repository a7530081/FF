import sys, os, json; LG=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG); from _sheets import *
T = sheet('Trait'); print(list(T.rows[458].keys()))
for tid in map(int, sys.argv[1:]):
    r = T.rows.get(tid); print(tid, r and (r['Name'], r['ClassJob'], r['Level']))
