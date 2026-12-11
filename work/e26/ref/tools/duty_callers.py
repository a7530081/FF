"""Read-only: callers (transfers) and RIP references of TC exe addresses from the reference native index. Usage: duty_callers.py <native_index.sqlite> call|rip <va hex>..."""
import sqlite3, sys
con = sqlite3.connect("file:" + sys.argv[1].replace("\\", "/").replace(" ", "%20") + "?mode=ro", uri=True)
mode = sys.argv[2]
for a in sys.argv[3:]:
    va = int(a, 16)
    print("== %s of %#x" % (mode, va))
    if mode == "call":
        q = "select site_va, root_va, mnemonic, kind from transfers where target_va=? order by site_va limit 60"
    else:
        q = "select site_va, root_va, mnemonic, operand from rip_references where target_va=? order by site_va limit 60"
    for s, r, m, k in con.execute(q, (va,)):
        print("  site %#x root %#x %s %s" % (s, r, m, k))
