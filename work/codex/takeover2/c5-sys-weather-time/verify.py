"""Static audit of pinned blobs; never execute source-lane programs."""
from pathlib import Path
import ast,hashlib,json,re,subprocess,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
BASE="68cb00d4"
LANE="c5-sys-weather-time"
SOURCE="0b620d0929d5ef33631c546790f41fbb4da66f8c6a5f74eec1c2e980d406f679"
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
    raw=blob(f"{LANE}/c5-sys-weather-time-0001.patch")
    assert sha(raw)==SOURCE
    original=unpack(raw)
    assert len(original)==3
    files=original.copy()
    doc=(HERE/"STATUS.md").read_text(encoding="utf8")
    assert BASE in doc and not re.search(r"[a-zA-Z]:[/\\]",doc)
    proposed=raw
    import struct
    from pathlib import PureWindowsPath
    k="data/original-client/e27-sys-weather-time/duty-weather.json"
    assert set(files)=={k,"work/original-client-run/e27_weather_time_check.py","work/original-client-run/e27_weather_time_duty.py"}
    table=json.loads(files[k])
    source=table["source"]
    native=ROOT.parent/"FINAL FANTASY XIV TC/素材提取/named_tables/exd"
    for name in ("ContentFinderCondition","TerritoryType","WeatherRate","Weather"):
        for entry in source[name]:
            entry["path"]=PureWindowsPath(entry["path"]).name
            rawfile=(native/entry["path"]).read_bytes()
            assert len(rawfile)==entry["bytes"] and sha(rawfile)==entry["sha256"]
    header,rows=[(native/t["path"]).read_bytes() for t in source["ContentFinderCondition"]]
    assert header[:4]==b"EXHF" and rows[:4]==b"EXDF"
    size,columns,pages=struct.unpack_from(">HHH",header,6)
    assert (size,columns,pages)==(124,98,1)
    offsets=dict(struct.iter_unpack(">II",rows[32:32+struct.unpack_from(">I",rows,8)[0]]))
    def field(i,col):
        kind,pos=struct.unpack_from(">HH",header,32+4*col)
        assert kind==0
        start=offsets[i]+6
        p=start+size+struct.unpack_from(">I",rows,start+pos)[0]
        return rows[p:rows.index(b"\0",p)].decode()
    for row in table["rows"]:
        i=row["cfc"]
        assert field(i,0)==row["cfcName"]
        row["cfcShortCode"]=row["cfcName"]
        row["cfcName"]=field(i,43)
    assert len(set(r["cfc"] for r in table["rows"]))==len(table["rows"])==1000
    assert sum(not r["cfcName"] for r in table["rows"])==201
    assert sum(r["single"] for r in table["rows"])==793
    assert field(11,43)=="對龍城塞石衛塔" and field(11,0)=="r1d1_re"
    assert source["columns"].startswith("CFC source column 0 = name,")
    source["columns"]=source["columns"].replace("CFC source column 0 = name,", "CFC source column 0 = cfcShortCode (internal code), 43 = cfcName (TC display, may be empty),")
    files[k]=json.dumps(table,ensure_ascii=False,indent=0)+"\n"
    assert not re.search(r"[a-zA-Z]:[/\\]",files[k])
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
