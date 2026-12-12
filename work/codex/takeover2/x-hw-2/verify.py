"""Static audit of pinned blobs; never execute source-lane programs."""
from pathlib import Path
import ast,hashlib,json,re,subprocess,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
BASE="a071209f"
LANE="x-hw-2"
SOURCE="dbed4b01b2dc26314af02985a2e45f20b7a09b366ac0bdae198b1dc50ca92c71"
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
    assert len(original)==6 and all(p.startswith((data,tools)) for p in original)
    reg=json.loads(original[data+"register.json"])
    doc=(HERE/"STATUS.md").read_text(encoding="utf8")
    assert BASE in doc and not re.search(r"[a-zA-Z]:[/\\]",doc)
    proposed=raw
    assert len(reg["inventory"])==35 and len(reg["open"])==34 and [r["questId"] for r in reg["quests"]]==[67531]
    assert [r["station"]for r in reg["inventory"]]==list(range(35,70))
    assert reg["inventory"][0]["questId"]==67150 and reg["quests"][0]["previous"]==[67530]
    target=data+"tools/xhw2_common.py"
    src=original[target]
    assert "import os\n" in src
    src,count=re.subn(r"^INSTALL_EXD = Path\('.+'\)\n","",src,flags=re.M)
    assert count==1
    old="    def __init__(self, repo, exd=INSTALL_EXD):"
    assert src.count(old)==1
    src=src.replace(old,'''    def __init__(self, repo, exd=None):
        if exd is None:
            exd = os.environ.get("E27_EXD", "").strip()
        if not exd:
            raise ValueError("Set E27_EXD to the local named_tables/exd directory")''')
    assert "INSTALL_EXD" not in src
    ast.parse(src)
    patch=""
    for path,body in original.items():
        if path==target:body=src
        patch+=f"diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n@@ -0,0 +1,{len(body.splitlines())} @@\n"
        patch+="".join("+"+line for line in body.splitlines(keepends=True))
    assert not re.search(r"[a-zA-Z]:[/\\]",patch)
    proposed=patch.encode()
    assert unpack(proposed)==dict(original,**{target:src})
    assert "E27_EXD" in doc and "67531" in doc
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
