"""Materialize the unregistered projection to an explicit scratch file, never over the source."""
import hashlib,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
def project(root,out):
    root=Path(root).resolve();out=Path(out).resolve()
    source=root/"data/original-client/quests/definitions-e25d.json"
    if not out.is_relative_to(root/"work/codex") or out==source:raise ValueError("output must be in work/codex")
    delta=json.loads((HERE/"delta.json").read_bytes())
    data=source.read_bytes().replace(b"\r\n",b"\n")
    # E26-live2 b6b1cf8 only changes quest 65939 stage 2. Retain the original replay baseline.
    reviewed={delta["sourceNormalizedSha256"],"540bf98492782126477ed29546edf1e55a7fdb82fbe6d06a695d1795e32b2c5e"}
    if hashlib.sha256(data).hexdigest() not in reviewed:raise ValueError("review new source before projecting")
    doc=json.loads(data)
    indexed={(r["quest"],r["seq"]):r for r in delta["stages"]}
    for q in doc["quests"]:
        q["enabled"]=False
        for s in q["steps"]:
            r=indexed.get((q["questId"],s["seq"]))
            if not r:continue
            bad=[k for k in s["kills"] if k["bnpcNameId"] is None]
            if s["type"]!="kill" or set(r["nullBases"])!={k["bnpcBaseId"] for k in bad}:raise ValueError("stage shape changed")
            s["unresolvedKillEvidence"]=dict(originalType=s["type"],originalKills=s["kills"],nativeMembers=r["nativeMembers"])
            s["type"]="unresolved";s["kills"]=[]
    doc["registered"]=False
    out.write_text(json.dumps(doc,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf8")
    return doc
if __name__=="__main__":
    if len(sys.argv)!=2:raise SystemExit("usage: project.py OUTPUT_INSIDE_WORK_CODEX")
    project(HERE.parents[3],Path(sys.argv[1]))
