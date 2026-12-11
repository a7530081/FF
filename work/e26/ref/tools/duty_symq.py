"""Read-only query of the reference symbol index (duty topic). Usage: duty_symq.py <sqlite> <like-pattern>..."""
import sqlite3, sys, json
db = sys.argv[1]
con = sqlite3.connect("file:" + db.replace("\\", "/") + "?mode=ro", uri=True)
if sys.argv[2] == "--schema":
    for r in con.execute("select name, sql from sqlite_master"):
        print(r[0], "::", r[1])
    sys.exit()
if sys.argv[2] == "--sql":
    for r in con.execute(sys.argv[3]):
        print("\t".join(str(x) for x in r))
    sys.exit()
for pat in sys.argv[2:]:
    print("==", pat)
    for r in con.execute("select kind, owner, name, path, line, address, status from attributes where owner like ? or name like ? order by owner, name", (pat, pat)):
        k, o, n, f, l, a, s = r
        print("%s\t%s.%s\t%s:%s\t%s\t%s" % (k, o, n, (f or "").split("FFXIV/")[-1], l, hex(a) if isinstance(a, int) else a, s))
