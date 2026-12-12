"""Offline comparison of normalized observations. Does not establish authenticity."""
import json
from pathlib import Path

def equal(a,b):
    return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)

def compare(rows,plans,enabled=False):
    if enabled is not True:return "disabled"
    if type(rows)!=list or not rows or any(type(r)!=dict for r in rows):return "format"
    first=rows[0]
    identity=("session","character","attempt")
    if any(type(first.get(k))!=str or not first[k].strip() for k in identity):return "identity"
    candidates=[p for p in plans if equal(p["quest"],first.get("quest"))]
    if not candidates:return "quest"
    p=candidates[0]
    if len(rows)!=len(p["steps"]):return "length"
    instances=set()
    previous=0
    for i,(row,expected) in enumerate(zip(rows,p["steps"])):
        if any(row.get(k)!=first[k] for k in identity):return "identity"
        if type(row.get("order"))!=int or row["order"]<=previous:return "order"
        previous=row["order"]
        if not equal(row.get("quest"),p["quest"]):return "quest"
        data={k:v for k,v in row.items() if k not in (*identity,"quest","order")}
        event=expected["event"]
        if event in ("enter","win","return"):
            instance=data.pop("instance",None)
            if event=="enter":
                if type(instance)!=str or not instance.strip() or instance in instances:return "instance"
                instances.add(instance)
                active=instance
            elif instance!=active:return "instance"
        if event=="dispatch":
            origin=data.pop("origin",None)
            if origin not in ("observed-host","observed-client","synthetic"):return "origin"
        if event=="receipt":
            choice=data.pop("selected",None)
            if not any(equal(choice,x)for x in p["choices"]):return "choice"
        if not equal(data,expected):return f"{i}-{event}"
    return "consistent-only"

if __name__=="__main__":
    import sys
    if sys.argv[1:]!=["--check"]:raise SystemExit("Use --check and normalized JSON on stdin")
    plans=json.loads(Path(__file__).with_name("verified.json").read_bytes())["plans"]
    status=compare(json.load(sys.stdin),plans,True)
    print(status)
    raise SystemExit(0 if status=="consistent-only" else 1)
