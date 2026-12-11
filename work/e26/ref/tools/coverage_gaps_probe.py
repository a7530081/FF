"""Read-only probe of reference data files (never imports/executes anything from the reference).
usage: probe.py keys <file> [n]            -> first n records, truncated
       probe.py grep <file> <max> <tok>... -> lines containing ALL tokens (substring), truncated
       probe.py count <file>
       probe.py sql <sqlite> <query>
       probe.py jkeys <json>               -> top-level structure of a json(.gz)
"""
import sys, gzip, json, io, sqlite3
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
def op(p):
    return gzip.open(p, "rt", encoding="utf-8", errors="replace") if p.endswith(".gz") else open(p, "rt", encoding="utf-8-sig", errors="replace")
W = 1500
def main():
    cmd = sys.argv[1]; p = sys.argv[2]
    if cmd == "keys":
        n = int(sys.argv[3]) if len(sys.argv) > 3 else 1
        with op(p) as f:
            for i, line in enumerate(f):
                if i >= n: break
                print(line.strip()[:W])
    elif cmd == "grep":
        mx = int(sys.argv[3]); toks = sys.argv[4:]; c = 0; tot = 0
        with op(p) as f:
            for line in f:
                if all(t in line for t in toks):
                    tot += 1
                    if c < mx:
                        print(line.strip()[:W]); c += 1
        print("#matches", tot)
    elif cmd == "count":
        with op(p) as f: print(sum(1 for _ in f))
    elif cmd == "sql":
        uri = "file:" + p.replace("\\", "/") + "?mode=ro&immutable=1"
        con = sqlite3.connect(uri, uri=True)
        for r in con.execute(sys.argv[3]): print(str(r)[:W])
    elif cmd == "jkeys":
        with op(p) as f: d = json.load(f)
        def show(x, depth, pre):
            if depth > int(sys.argv[3]) if len(sys.argv) > 3 else depth > 2: return
            if isinstance(x, dict):
                for k, v in list(x.items())[:40]:
                    t = type(v).__name__; ln = len(v) if hasattr(v, "__len__") else ""
                    print(pre + str(k)[:80], t, ln, (str(v)[:160] if not isinstance(v, (dict, list)) else ""))
                    show(v, depth + 1, pre + "  ")
            elif isinstance(x, list) and x:
                print(pre + "[0]:", str(x[0])[:300] if not isinstance(x[0], (dict, list)) else "")
                show(x[0], depth + 1, pre + "  ")
        show(d, 0, "")
main()
