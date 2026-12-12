"""Read-only native and story checks. --emit writes only local proposal artifacts."""
import json,hashlib,struct,sys,subprocess
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
ARCH=ROOT.parent/"nj4h96"
TC=ROOT.parent/"FINAL FANTASY XIV TC"
EXD=TC/"素材提取/named_tables/exd"
SCHEMA=TC/"FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema"
TARGET="data/original-client/quests/e27-gap-definitions/"
read=lambda f: json.loads(f.read_bytes())
digest=lambda b: hashlib.sha256(b).hexdigest()

def native_tables():
    # Recheck each schema field against its native EXH before using its label.
    header=(EXD/"Quest.exh").read_bytes()
    layout=read(SCHEMA/"Quest.json")
    assert header[:4]==b"EXHF" and layout["header_sha256"]==digest(header)
    size,ncols=struct.unpack_from(">HH",header,6)
    col={}
    for f in layout["fields"]:
        i=f["original_index"]
        assert struct.unpack_from(">HH",header,32+4*i)==(f["original_type_code"],f["original_offset"])
        col[f["name"]]=i+1
    assert ncols==len(layout["fields"])==1525
    archive=read(ARCH/"tables/Quest.json")
    assert archive["columnTypes"]==[struct.unpack_from(">H",header,32+4*i)[0] for i in range(ncols)]
    quests={r[0]:r for r in archive["rows"]}
    raw=(EXD/"Quest_65536_tc.exd").read_bytes()
    assert raw[:4]==b"EXDF"
    index=dict(struct.iter_unpack(">II",raw[32:32+struct.unpack_from(">I",raw,8)[0]]))
    def native(qid,c):
        typ,offset=struct.unpack_from(">HH",header,32+4*(c-1))
        base=index[qid]+6
        address=base+offset
        if typ==0:
            ptr=base+size+struct.unpack_from(">I",raw,address)[0]
            return raw[ptr:raw.index(b"\0",ptr)].decode()
        if 25<=typ<=32:return bool(raw[address] & (1<<(typ-25)))
        return struct.unpack_from(">"+{1:"?",3:"B",5:"H",6:"i",7:"I"}[typ],raw,address)[0]
    for n in [66053,66280,66282]:
        assert [native(n,i) for i in range(1,ncols+1)]==quests[n][1:]
    assert [col[x] for x in ["ClassJobCategory0","ClassJobLevel[0]","PreviousQuestJoin","PreviousQuest[0]",
            "PreviousQuest[1]","PreviousQuest[2]","IssuerStart","IssuerLocation","TargetEnd",
            "ExpFactor","GilReward","Reward[0]","ItemCountReward[0]"]]==[4,5,9,10,12,13,40,41,43,1442,1443,1453,1460]
    return quests,col,digest(header)

def table(name):
    return {r[0]:r for r in read(ARCH/"tables"/(name+".json"))["rows"]}

def write_outputs(data):
    patch=""
    outputs={}
    for key,entry in data.items():
        body=json.dumps(entry,ensure_ascii=False,indent=2)+"\n"
        path=TARGET+key+".json"
        patch+=f"diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n@@ -0,0 +1,{len(body.splitlines())} @@\n"
        patch+="".join("+"+line for line in body.splitlines(keepends=True))
        outputs[key+".json"]=body
    outputs["gap-definitions.patch"]=patch
    outputs["SHA256SUMS"]="".join(digest(text.encode())+"  "+key+"\n" for key,text in outputs.items())
    for key,text in outputs.items():
        p=HERE/key
        if sys.argv[1:]:p.write_text(text,encoding="utf8",newline="\n")
        assert p.read_text(encoding="utf8")==text
    subprocess.run(["git","apply","--check","--no-index","--whitespace=error-all",str(HERE/"gap-definitions.patch")],cwd=ROOT,check=True)
    print(outputs["SHA256SUMS"])
