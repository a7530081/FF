"""Static audit of pinned blobs; never execute source-lane programs."""
from pathlib import Path
import ast,hashlib,json,re,subprocess,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
BASE="a071209f"
LANE="x-shb-4"
SOURCE="8e1cd681e31f2e66b3029fc928123d0eea3df6ea88f36952f5e632e611b1ed01"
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
    raw=blob(f"{LANE}/0001-e27-{LANE}.patch")
    assert sha(raw)==SOURCE
    original=unpack(raw)
    data=f"data/original-client/quests/e27-{LANE}/"
    tools="tools/original-client/quests/e27_"+LANE.replace("-","_")+"/"
    assert len(original)==7 and all(p.startswith((data,tools)) for p in original)
    reg=json.loads(original[data+"register.json"])
    doc=(HERE/"STATUS.md").read_text(encoding="utf8")
    assert BASE in doc and not re.search(r"[a-zA-Z]:[/\\]",doc)
    proposed=raw
    rows=json.loads(original[data+"inventory.json"])["quests"]
    assert [r["position"] for r in rows]==list(range(119,158))
    assert reg["quests"]==[69546,69549,69550] and len(reg["notRegistered"])==36
    def table(name):
        return {r[0]:r for r in json.loads((ROOT.parent/"nj4h96/tables"/(name+".json")).read_bytes())["rows"]}
    quests=table("Quest")
    genres=table("JournalGenre")
    for row in rows:
        q=quests[row["id"]]
        idx=q[1515]
        assert idx==(9 if row["position"]<=138 else 10)
        assert row["name"]==q[1] and row["journal"]==genres[idx][4]
    assert rows[0]["id"]==69299 and rows[20]["id"]==69543
    assert "拂曉回歸" in doc and "末日序曲" in doc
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
