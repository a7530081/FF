import sqlite3, sys
con = sqlite3.connect('file:D:/Download/nj4h96/index/assets.sqlite?mode=ro', uri=True, timeout=5)
cur = con.cursor()
print(cur.execute("select sql from sqlite_master where name='scripts'").fetchone())
for pat in sys.argv[1:]:
    for r in cur.execute("select * from scripts where game_path like ? limit 10", ('%'+pat+'%',)):
        print(r)
con.close()
