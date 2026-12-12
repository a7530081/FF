"""Static audit of pinned blobs; never execute source-lane programs."""
from pathlib import Path
import ast,hashlib,json,re,subprocess,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
BASE="a071209f"
LANE="x-hw-4"
SOURCE="12246184207b7784772707804ef0aec15b421c3f11ff4aa8b756065106cd88ef"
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
    assert len(original)==8 and all(p.startswith((data,tools)) for p in original)
    reg=json.loads(original[data+"register.json"])
    doc=(HERE/"STATUS.md").read_text(encoding="utf8")
    assert BASE in doc and not re.search(r"[a-zA-Z]:[/\\]",doc)
    proposed=raw
    assert [x["questId"]for x in reg["quests"]]==[67886,67891] and len(reg["notRegistered"])==32
    assert all(x["sceneDispatch"]=="inferred" for x in reg["quests"])
    other=unpack(blob("x-hw-2/0001-e27-x-hw-2.patch"))
    for p in [original[data+"67886.json"],original[data+"67891.json"],other[data.replace("x-hw-4","x-hw-2")+"67531.json"]]:
        assert json.loads(p)["groups"]==["msq:heavensward"]
    assert sum(p.startswith(data)for p in original)==5
    assert "msq:heavensward" in doc and "core_hook.py" in doc and "core_scene.py" in doc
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
