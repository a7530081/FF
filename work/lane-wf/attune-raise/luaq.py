# luaq.py: short read-only queries against nj4h96 index (scripts table) for WARP_TYPE constants / aethernet warp usage.
import sqlite3, sys, os, re
sys.stdout.reconfigure(encoding='utf-8')
con = sqlite3.connect('file:D:/Download/nj4h96/index/assets.sqlite?mode=ro', uri=True, timeout=2)
cur = con.cursor()
cols = [r[1] for r in cur.execute("pragma table_info(scripts)")]
print(cols)
rows = cur.execute("select * from scripts where game_path like '%aetheryte%' or game_path like '%warp%' limit 20").fetchall() if 'game_path' in cols else []
for r in rows: print([str(x)[:120] for x in r])
con.close()
