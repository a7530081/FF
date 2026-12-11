# read-only look at reference ENTITY_INDEX.sqlite: tables, counts, and search for given ids. usage: sqlite.py <db> [id...]
import sys, sqlite3
db = sys.argv[1]
con = sqlite3.connect('file:' + db.replace('\\', '/') + '?mode=ro', uri=True)
for name, sql in con.execute("select name, sql from sqlite_master where type in ('table','view')"):
    try: n = con.execute(f'select count(*) from "{name}"').fetchone()[0]
    except Exception as e: n = repr(e)
    print(name, n, (sql or '')[:300].replace('\n', ' '))
