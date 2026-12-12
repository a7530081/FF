"""Generate a redacted subset for the exact 73 result sequences. No game saves."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import importlib.util
import json
import sys

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
BASE="0011e282739635fb67c95bd58f2d896e260c5e78"
read=lambda p:json.loads(p.read_bytes())
spec=importlib.util.spec_from_file_location("finish_catalog",HAND/"duty-finish/verify.py")
full=importlib.util.module_from_spec(spec)
spec.loader.exec_module(full)
full.BASE=BASE
driver=full.driver


def extract(tree):
    full.catalog(tree)
    book=read(tree/driver.BOOK/"complete.json")
    selected=read(HAND/"duty-return/verified.json")["bindings"]
    by_id={r["questId"]:r for r in book["quests"]}
    assert len(by_id)==5239 and book["registered"] is False
    out=[]
    for r in selected:
        q=by_id[r["quest"]]
        assert q["enabled"] is False
        steps=q["steps"]
        i,=[i for i,t in enumerate(steps) if t["seq"]==r["sequence"]]
        summary=[dict(seq=t["seq"],type=t["type"],todos=[a["qty"] for a in t["todos"]],
                      npcs=[a["enpcBaseId"] for a in t["targetEnpc"]],objects=[a["eobjId"] for a in t["targetEobj"]],
                      kills=len(t["kills"]),interactions=len(t["interactions"])) for t in steps[i:i+3]]
        digest=sha256(json.dumps(q,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
        out.append(dict(quest=r["quest"],seq=r["sequence"],cfc=r["cfc"],sha256=digest,steps=summary))
    return out


if __name__=="__main__":
    with TemporaryDirectory(dir=HERE) as tmp:
        rows=extract(Path(tmp))
    (HERE/"scope.json").write_text(json.dumps(rows,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(len(rows),"duty endpoints")
