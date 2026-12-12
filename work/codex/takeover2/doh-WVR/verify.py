"""Static patch check only. No imports from the proposed tools."""
from pathlib import Path
import ast,hashlib,json,re,subprocess,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
LANE="doh-WVR"
EXPECTED="2e75862f21595fead5a60b8974e605566f4622fb3963967f018d0ccf3a6ca380"
FILES=20
PATCH=HERE/(LANE+".patch")
INPUT=ROOT/"work/e27/lanes"/LANE/PATCH.name
DATA="data/original-client/quests/e27-"+LANE+"/"
def once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)

def edit(name,body):
    if name.endswith("/build_defs.py"):
        body=once(body,"build_defs.py [--repo","build_defs.py --tc <TC root> [--repo")
        body=once(body,"args = ap.parse_args()", 'ap.add_argument("--tc", type=Path, required=True)\nargs = ap.parse_args()')
        body,num=re.subn(r'^TC = Path\(".+"\)$',"TC = args.tc",body,flags=re.M)
        assert num==1
    return body

def generate():
    source=INPUT.read_bytes().replace(b"\r\n",b"\n")
    assert hashlib.sha256(source).hexdigest()==EXPECTED and b"\r" not in source
    blocks=source.decode().split("diff --git ")
    assert not blocks[0] and len(blocks)==1+FILES
    entries={}
    altered=[]
    result=[]
    for block in blocks[1:]:
        paths,mode,index,old,new,hunk,raw=block.split("\n",6)
        name=new.removeprefix("+++ b/")
        assert new=="+++ b/"+name and paths==f"a/{name} b/{name}"
        assert mode=="new file mode 100644" and old=="--- /dev/null"
        assert re.fullmatch(r"index 0+\.\.[a-f0-9]+",index),index
        assert re.fullmatch(r"[\w./-]+",name) and ".." not in name and name not in entries
        assert name.startswith((DATA,"tools/e27-"+LANE+"/","tests/e27-"+LANE+"/")),name
        lines=raw.splitlines(keepends=True)
        assert hunk=="@@ -0,0 +1,%d @@"%len(lines) and all(x.startswith("+") and x.endswith("\n") for x in lines)
        original="".join(x[1:] for x in lines)
        updated=edit(name,original)
        if updated!=original:altered.append(name.rsplit("/",1)[-1])
        if name.endswith(".py"):
            ast.parse(updated,filename=name)
            entries[name]=None
        else:
            assert name.endswith(".json") and name.startswith(DATA) and original==updated
            entries[name]=json.loads(updated)
        blob=updated.encode()
        sha=hashlib.sha1(b"blob %d\0"%len(blob)+blob).hexdigest()
        result.append(f"diff --git {paths}\n{mode}\nindex 0000000..{sha[:7]}\n{old}\n{new}\n@@ -0,0 +1,{len(updated.splitlines())} @@\n")
        result.extend("+"+x for x in updated.splitlines(keepends=True))
    assert sorted(altered)==["build_defs.py"],altered
    reg=entries[DATA+"register.json"]
    assert reg["lane"]==LANE
    rows=reg["register"]+reg["held"]
    assert [q["questId"] for q in reg["register"]]==[65725,66070] and len(reg["held"])==11
    assert len(rows)==len({q["questId"] for q in rows})==13
    for q in rows:
        qid=q["questId"]
        story=json.loads((ROOT/f"data/story/quests/quests/{qid}.json").read_bytes())
        assert (story["id"],story["name"])==(qid,q["name"]),qid
    proposed="".join(result)
    assert not re.search(r"(?i)[a-z]:[/\\]|(?:/home/|/users/|/mnt/)|\\\\[^\\\s]+\\",proposed)
    return proposed.encode()

def main():
    if not __debug__:raise RuntimeError("assertions required")
    assert HERE.name==LANE and sys.argv[1:] in ([],["--emit"])
    data=generate()
    digest=hashlib.sha256(data).hexdigest()
    manifest=HERE/"SHA256SUMS"
    line=(digest+"  "+PATCH.name+"\n").encode()
    if sys.argv[1:]:
        PATCH.write_bytes(data)
        manifest.write_bytes(line)
    assert PATCH.read_bytes()==data and manifest.read_bytes()==line
    subprocess.run(["git","apply","--check","--no-index","--whitespace=error-all",str(PATCH)],cwd=ROOT,check=True)
    print(LANE,FILES,"new files, 13 story names, registration unchanged, git apply --check OK",digest)

if __name__=="__main__":main()
