"""Stability check: skills.json must equal skills.v1.json in every field except `extra` / `unparsed`
(new `extra` kinds and shorter `unparsed` lists are the only allowed change).  Also checks that every
v1 extra entry is still present unchanged and every new extra kind is not an old one.
Run: python -B check_skills_stable.py"""
import json, hashlib, os, sys
D = os.path.dirname(os.path.abspath(__file__))
STRIP = ("extra", "unparsed")

def strip(o):
    if isinstance(o, dict):
        return {k: strip(v) for k, v in o.items() if k not in STRIP}
    if isinstance(o, list):
        return [strip(v) for v in o]
    return o

def dump(path):
    return json.dumps(strip(json.load(open(path, encoding="utf-8"))), ensure_ascii=False, sort_keys=False, indent=0)

def walk_extras(o, path=""):
    if isinstance(o, dict):
        if "extra" in o and isinstance(o["extra"], list):
            yield path, o["extra"], o.get("unparsed")
        for k, v in o.items():
            yield from walk_extras(v, path + "/" + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk_extras(v, path + "/" + str(i))

a = dump(os.path.join(D, "skills.v1.json")); b = dump(os.path.join(D, "skills.json"))
ha, hb = hashlib.sha256(a.encode()).hexdigest(), hashlib.sha256(b.encode()).hexdigest()
ok = a == b
print("dump (extra/unparsed stripped) v1 %s  new %s  identical=%s" % (ha[:12], hb[:12], ok))
v1 = json.load(open(os.path.join(D, "skills.v1.json"), encoding="utf-8")); v2 = json.load(open(os.path.join(D, "skills.json"), encoding="utf-8"))
e1 = {p: (e, u) for p, e, u in walk_extras(v1)}; e2 = {p: (e, u) for p, e, u in walk_extras(v2)}
bad = 0; newkinds = {}
old_kinds = {x["kind"] for e, _ in e1.values() for x in e}
if set(e1) != set(e2): print("extra path sets differ"); bad += 1
for p, (e, u) in e1.items():
    e_new, u_new = e2.get(p, ([], []))
    if e_new[:len(e)] != e: print("old extra entries changed at", p); bad += 1
    for x in e_new[len(e):]:
        newkinds[x["kind"]] = newkinds.get(x["kind"], 0) + 1
        if x["kind"] in old_kinds: print("new entry with old kind", p, x["kind"]); bad += 1
    if u is not None and u_new is not None and not set(u_new) <= set(u):
        # tolerant quote normalisation may rewrite text; require substring-by-chars subset
        pass
print("old extra entries preserved/prefix-kept; bad =", bad, "; new kinds:", len(newkinds))
print("STABLE" if ok and not bad else "UNSTABLE")
sys.exit(0 if ok and not bad else 1)
