"""Static audit of pinned blobs; never execute source-lane programs."""
from pathlib import Path
import ast,hashlib,json,re,subprocess,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
BASE="68cb00d4"
LANE="c5-hw-optional"
SOURCE="5e0199461d5bc1e9caf4041b60a55fb1ec76ade7f9e9a6bdcd8e40b4d759e790"
def blob(name):
    return subprocess.check_output(["git","show",BASE+":work/e27/lanes/"+name],cwd=ROOT).replace(b"\r\n",b"\n")
def sha(data):
    return hashlib.sha256(data).hexdigest()
def unpack(data):
    files={}
    for block in data.decode().split("diff --git ")[1:]:
        lines=block.splitlines(keepends=True)
        path=lines[0].split()[0][2:]
        assert lines[0].strip()==f"a/{path} b/{path}" and lines[1].strip()=="new file mode 100644"
        assert ".." not in path and re.fullmatch(r"[\w./-]+",path) and path not in files
        pos=3 if lines[2].startswith("index ") else 2
        assert lines[pos].strip()=="--- /dev/null" and lines[pos+1].strip()=="+++ b/"+path
        body=lines[pos+3:]
        if body[-1].strip()==r"\ No newline at end of file":
            body=body[:-1]
            body[-1]=body[-1].removesuffix("\n")
        assert lines[pos+2].strip()==f"@@ -0,0 +1,{len(body)} @@" and all(l.startswith("+") for l in body)
        files[path]="".join(l[1:]for l in body)
    return files

def verify():
    assert HERE.name==LANE
    raw=blob(f"{LANE}/c5-hw-optional.patch")
    assert sha(raw)==SOURCE
    original=unpack(raw)
    assert len(original)==149
    files=original.copy()
    doc=(HERE/"STATUS.md").read_text(encoding="utf8")
    assert BASE in doc and not re.search(r"[a-zA-Z]:[/\\]",doc)
    proposed=raw
    data="data/original-client/quests/e27-hw-optional/"
    assert all(p.startswith(data) for p in original)
    jobs=subprocess.check_output(["git","show",BASE+":work/codex/expansion-handoff/job-quests/job-quests.patch"],cwd=ROOT).decode()
    block=next(b for b in jobs.split("diff --git ") if b.startswith("a/data/original-client/quests/proposals/new-job-definitions.json "))
    owned={r["questId"]:r["name"] for r in json.loads("\n".join(l[1:] for l in block.splitlines() if l.startswith("+") and not l.startswith("+++")))["quests"]}
    drop={67645,67646,67659}
    inv=json.loads(files[data+"inventory.json"])
    reg=json.loads(files[data+"register.json"])
    assert set(inv["ids"]) & owned.keys()==drop
    for i in drop:
        x=json.loads(files.pop(data+str(i)+".json"))
        assert x["questId"]==i and x["name"]==owned[i]
    key=data+"build_hw_optional.py"
    old="OWNED_ELSEWHERE_IDS = {67642: 'c5-sys-leves'}"
    assert files[key].count(old)==1
    files[key]=files[key].replace(old,old[:-1]+"".join(f", {i}: 'job-quests'" for i in sorted(drop))+"}")
    def keep(seq):return [i for i in seq if i not in drop]
    inv["ids"]=keep(inv["ids"])
    for obj,k in [(inv,"quests"),(reg,"notRegistered")]:
        obj[k]=[r for r in obj[k] if r["questId"] not in drop]
        assert [r["questId"] for r in obj[k]]==inv["ids"]
    for row in reg["territories"]:row["quests"]=keep(row["quests"])
    reg["territories"]=[r for r in reg["territories"] if r["quests"]]
    reg["notDefinedElsewhere"]=dict(sorted({**reg["notDefinedElsewhere"],"owned:job-quests":3}.items()))
    reg["count"]=reg["codexClue"]["rowsTakenHere"]=len(inv["ids"])
    assert reg["count"]==141 and len(set(inv["ids"]))==141 and not reg["codexClue"]["idsHereNotInClue"]
    assert not reg["enabled"] and not reg["live"] and reg["register"]==[] and len(reg["candidatesSceneOnly"])==2
    from collections import Counter
    reg["decisions"]=dict(sorted(Counter(r["decision"] for r in inv["quests"]).items()))
    assert reg["decisions"]=={"先留":106,"要改":35}
    for name,obj in [("register",reg),("inventory",inv)]:
        files[data+name+".json"]=json.dumps(obj,ensure_ascii=False,indent=1)+"\n"
    assert not any(str(i) in v for k,v in files.items() if k.endswith(".json") for i in drop)
    assert len(files)==146 and all(data+str(i)+".json" in files for i in inv["ids"])
    chunks=[]
    for path,body in files.items():
        if path.endswith(".py"):ast.parse(body)
        if path.endswith(".json"):json.loads(body)
        assert body.endswith("\n")
        lines=body.split("\n")[:-1]
        chunks.append(f"diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n@@ -0,0 +1,{len(lines)} @@\n"+"".join("+"+l+"\n" for l in lines))
    proposed="".join(chunks).encode()
    assert unpack(proposed)==files
    subprocess.run(["git","apply","--check","--no-index","--whitespace=error-all","-"],input=proposed,check=True,cwd=ROOT)
    artifacts={"STATUS.md":doc.encode()}
    if proposed!=raw:artifacts["replacement.patch"]=proposed
    sums="".join(sha(v)+"  "+key+"\n" for key,v in artifacts.items())
    artifacts["SHA256SUMS"]=sums.encode()
    for key,content in artifacts.items():
        p=HERE/key
        if sys.argv[1:] and key!="STATUS.md":p.write_bytes(content)
        assert p.read_bytes().replace(b"\r\n",b"\n")==content
    print(LANE,len(original),"static OK",sums.strip())

if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    assert sys.argv[1:] in ([],["--emit"])
    verify()
