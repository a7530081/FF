"""Read-only: root (unwind group) of given site VAs + callers of each root, from the reference native index. usage: duty_roots.py <sqlite> <site hex>..."""
import sqlite3, sys
con = sqlite3.connect("file:" + sys.argv[1].replace("\\", "/").replace(" ", "%20") + "?mode=ro", uri=True)
for a in sys.argv[2:]:
    va = int(a, 16)
    r = con.execute("select start_va, end_va, root_va from runtime_ranges where start_va<=? and end_va>? order by start_va desc limit 1", (va, va)).fetchone()
    if not r: print(a, 'no range'); continue
    root = r[2]
    cs = con.execute("select site_va, root_va, mnemonic from transfers where target_va=? order by site_va limit 12", (root,)).fetchall()
    print("%s in root %#x ; callers: %s" % (a, root, ", ".join("%#x(root %#x %s)" % c for c in cs) or "none-direct"))
