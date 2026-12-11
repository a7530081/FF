import sqlite3,sys
REF='D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/'
con=sqlite3.connect('file:'+REF+'ENTITY_INDEX.sqlite?mode=ro',uri=True)
cur=con.cursor()
tabs=cur.execute("select name,sql from sqlite_master where type in('table','view')").fetchall()
for n,s in tabs:
    try: c=cur.execute('select count(*) from "%s"'%n).fetchone()[0]
    except Exception as e: c=str(e)
    print(n,c,(s or '')[:300].replace('\n',' '))
