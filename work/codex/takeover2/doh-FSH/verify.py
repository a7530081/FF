"""Static patch check only. No imports from the proposed tools."""
from pathlib import Path
import ast,hashlib,json,re,subprocess,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
LANE="doh-FSH"
EXPECTED="01242444b9bcfc6545fde7e0ff67c7a11a120820a7cfeca95d31c29ddc6cfced"
FILES=11
PATCH=HERE/(LANE+".patch")
INPUT=ROOT/"work/e27/lanes"/LANE/PATCH.name
DATA="data/original-client/quests/e27-"+LANE+"/"
def once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)

def guard_entry(body):
    # Keep the original module scope, including build_btn's wildcard import.
    import io,tokenize
    tree=ast.parse(body)
    assert ast.get_docstring(tree)
    start=tree.body[0].end_lineno
    continuation=set()
    for tok in tokenize.generate_tokens(io.StringIO(body).readline):
        if tok.type==tokenize.STRING:
            continuation.update(range(tok.start[0]+1,tok.end[0]+1))
    lines=body.splitlines(keepends=True)
    tail="".join(("    " if line.strip() and i not in continuation else "")+line
                 for i,line in enumerate(lines[start:],start+1))
    text="".join(lines[:start])+'\nif __name__ == "__main__":\n'+tail
    doc,guard=ast.parse(text).body
    assert ast.dump(doc)==ast.dump(tree.body[0]) and isinstance(guard,ast.If) and not guard.orelse
    assert ast.dump(guard.test)==ast.dump(ast.parse('__name__ == "__main__"',mode="eval").body)
    assert [ast.dump(n) for n in guard.body]==[ast.dump(n) for n in tree.body[1:]]
    return text

def edit(name,body):
    if Path(name).name in ('gen_register.py',):
        return guard_entry(body)
    if name.endswith("/fsh_data.py"):
        body,num=re.subn(r'^(?:ASSETS|SCHEMA) = Path\(.+\)\n',"",body,flags=re.M)
        assert num==2
        anchor='    layout = json.loads((SCHEMA / (name + ".json")).read_bytes())'
        body=once(body,anchor,"""    if not all(os.environ.get(key, "").strip() for key in ("E27_EXD", "E27_SCHEMA")):
        raise ValueError("Set E27_EXD and E27_SCHEMA to the local sheet and schema directories")
    ASSETS = Path(os.environ["E27_EXD"])
    SCHEMA = Path(os.environ["E27_SCHEMA"])
"""+anchor)
    if name.endswith("/test_check_doh_fsh.py"):
        marker,=[s for s in body.splitlines() if "@unittest.skipUnless(Path(" in s]
        body=once(body,marker,"""    @unittest.skipUnless(all(os.environ.get(key, "").strip() and Path(os.environ[key]).is_dir()
                             for key in ("E27_EXD", "E27_SCHEMA")), "local tables or schema not configured")""")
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
        assert name.startswith(DATA),name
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
    assert sorted(altered)==["fsh_data.py","gen_register.py","test_check_doh_fsh.py"],altered
    reg=entries[DATA+"register.json"]
    assert reg["lane"]==LANE
    rows=reg["quests"]
    assert reg["servable"]==[66670,66643] and len([q for q in rows if q["status"]=="servable"])==2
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
    assert PATCH.read_bytes()==data and manifest.read_text(encoding="ascii")==line.decode("ascii")
    subprocess.run(["git","apply","--check","--no-index","--whitespace=error-all",str(PATCH)],cwd=ROOT,check=True)
    print(LANE,FILES,"new files, 13 story names, registration unchanged, git apply --check OK",digest)

if __name__=="__main__":main()
