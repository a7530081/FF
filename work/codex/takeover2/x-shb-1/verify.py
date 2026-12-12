"""Static audit of pinned blobs; never execute source-lane programs."""
from pathlib import Path
import ast,hashlib,json,re,subprocess,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
BASE="a071209f"
LANE="x-shb-1"
SOURCE="4229c58d76a9f9f17738afcf842b7da0919299f95aa8a6e0cd680e2e8b8b1625"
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
        assert lines[pos+2].strip()==f"@@ -0,0 +1,{len(body)} @@" and all(l.startswith("+") for l in body)
        files[path]="".join(l[1:]for l in body)
    return files

def verify():
    assert HERE.name==LANE
    raw=blob(f"{LANE}/0001-e27-{LANE}.patch")
    assert sha(raw)==SOURCE
    original=unpack(raw)
    data=f"data/original-client/quests/e27-{LANE}/"
    tools="tools/original-client/quests/e27_"+LANE.replace("-","_")+"/"
    assert len(original)==10 and all(p.startswith((data,tools)) for p in original)
    reg=json.loads(original[data+"register.json"])
    doc=(HERE/"STATUS.md").read_text(encoding="utf8")
    assert BASE in doc and not re.search(r"[a-zA-Z]:[/\\]",doc)
    proposed=raw
    rows=json.loads(original[data+"inventory.json"])["quests"]
    ids={r["id"] for r in rows}
    assert len(ids)==40 and len(reg["draftsOnly"])==6 and len(reg["notRegistered"])==40 and reg["quests"]==[]
    references={
        "x-shb-2/0001-e27-x-shb-2.patch":({68854},{"quests/previous","slice/previousSliceLast"}),
        "c5-sys-achievements/c5-sys-achievements.patch":({68837},{"achievements/key","achievements/rule/quest"}),
        "c5-shb-jobs/c5-shb-jobs-0001.patch":({68836,68837},{"requirements/previous","e27/blockers","quests/previous","notRegistered/blockers","prerequisitesOutsideLane/id","prerequisitesOutsideLane/sheetPrevious"}),
        "c5-shb-optional/c5-shb-optional.patch":({68817,68819,68820,68821,68822,68828,68829,68832,68837,68839,68840,68842,68846,68847,68852,68854},{"quests/previous"})}
    for file,(expected,allowed) in references.items():
        seen=set()
        def visit(v,parts):
            if isinstance(v,list):
                for x in v:visit(x,parts)
            elif isinstance(v,dict):
                for k,x in v.items():visit(x,parts+[k])
            else:
                hits=ids & set(map(int,re.findall(r"\b\d{5}\b",str(v))))
                if hits:
                    assert "/".join(parts) in allowed,(file,parts)
                    seen.update(hits)
        for block in blob(file).decode().split("diff --git ")[1:]:
            path=block.split()[0]
            assert not any(f"/{i}.json" in path for i in ids)
            if path.endswith(".json") and ids & set(map(int,re.findall(r"\b\d{5}\b",block))):
                visit(json.loads("\n".join(l[1:]for l in block.splitlines() if l.startswith("+") and not l.startswith("+++"))),[])
        assert seen==expected and file.split("/")[0] in doc and all(str(i) in doc for i in seen)
    assert "<scratch>" in doc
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
