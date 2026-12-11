import json, re, collections
from pathlib import Path
ROOT = Path("D:/Download/remake")
def load_scene(q):
    p = ROOT/"data/story/scenes"/f"{q}.json"
    return json.load(open(p, encoding="utf8")) if p.exists() else None

def walk(steps):
    for s in steps:
        yield s
        for k in ("then","else","body","steps"):
            if isinstance(s.get(k), list): yield from walk(s[k])

def scene_features(sc):
    f = collections.Counter(); keys=[]; recv=set(); cuts=[]; rets=set(); speakers=set()
    kinds=[]
    for s in walk(sc.get("steps",[])):
        k=s.get("kind"); m=s.get("method")
        f[k]+=1
        if k=="talk" and s.get("textKey"): keys.append(s["textKey"])
        a=s.get("actor")
        if isinstance(a,dict) and 'define' in a: recv.add(a['define'])
        elif isinstance(a,str): recv.add(a)
        if k=="cutscene": cuts.append(s.get("args"))
        if k=="return": rets.add(json.dumps(s.get("args")))
        if s.get("speakerKey"): speakers.add(s["speakerKey"])
        kinds.append(k)
    return f, keys, recv, cuts, rets, speakers, kinds
