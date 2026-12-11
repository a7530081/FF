import sys, os; LG=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, LG); from _sheets import *
sys.stdout.reconfigure(encoding='utf-8')
S = sheet(sys.argv[1], False)
for rid in map(int, sys.argv[2:]): print(rid, S.rows.get(rid))
