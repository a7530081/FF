"""Read the original housing EXD and R10 row copies, then replay both inventory exits."""
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from collections import Counter

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[2]
sys.path[:0]=[str(WORK/"systems/solo-round2"),str(WORK/"sb-base/tools")]
from native import SCHEMA,rows
from routes import EXD,scan

# Each of these two parts must actually appear in the named local warning text.
TEXT={
    2:("外貌資訊將清除","契約會重新回收至背包"),9:("契約","外貌資訊將清除"),16:("外貌資訊將清除","契約會重新回收至背包"),
    4:("還能夠品嚐","直接廢棄"),11:("從倉庫中取出","直接廢棄"),
    5:("插在裡面的道具","無法回收"),12:("插在裡面的道具","無法回收"),
    6:("水族箱內的道具","無法回收"),13:("水族箱內的道具","無法回收"),
    7:("畫框中的作品","無法回收"),14:("畫框中的作品","無法回收"),
    8:("壁紙","無法回收"),15:("壁紙","無法回收"),
    17:("當前裝飾的魚拓","消失"),18:("裡面的魚拓","消失")
}
PAIRS={(2,9):"clear_appearance_return_contract",(16,9):"clear_appearance_return_contract",
       (4,11):"discard_serving_dish",(5,12):"lose_inserted_item",(6,13):"lose_aquarium_contents",
       (7,14):"lose_framed_work",(8,15):"lose_wallpaper",(17,18):"lose_fish_print"}


def collect():
    prompt = {i:re.sub(r"\x02.*?\x03","",value) for i,(value,) in scan("HousingUnplacement",[0])}
    assert all(all(word in prompt[k] for word in words) for k,words in TEXT.items())
    fields=["Item","DestroyOnRemoval","Unplacement","UnplacementStorage"]
    local=rows("HousingFurniture",fields)
    source=SCHEMA.parent/"data/rows/housingfurniture.jsonl.gz"
    proof={}
    with gzip.open(source,"rt",encoding="utf8") as file:
        for line_no,text in enumerate(file,1):
            ref=json.loads(text)
            k,v=ref["row_id"],ref["values"]
            assert [local[k][name] for name in fields]==[v[i] for i in (7,8,11,12)]
            proof[k]=line_no
    assert set(proof)==set(local)
    catalog={}
    groups=Counter()
    for k,r in local.items():
        item,placed,stored=r["Item"],r["Unplacement"],r["UnplacementStorage"]
        if item==0:
            continue
        groups[placed,stored]+=1
        if (placed,stored)==(0,0):
            continue
        assert (placed,stored) in PAIRS
        assert r["DestroyOnRemoval"]==(placed==4)
        catalog[k]=[item,placed,stored]
    item_names=rows("Item",["Name"],{a[0] for a in catalog.values()})
    assert all(item_names[a[0]]["Name"] for a in catalog.values())
    return catalog,groups,proof,item_names


def verify():
    catalog,groups,proof,names=collect()
    data="{\n"+",\n".join(f'"{k}":'+json.dumps(v) for k,v in sorted(catalog.items()))+"\n}"
    patch=HERE/"removal-warnings.patch"
    parts=[]
    for name,content in (("rule.py",(HERE/"rule.py").read_text(encoding="utf8")),("warning-rows.json",data)):
        path="tools/housing-removal-preview/"+name
        lines=content.rstrip().splitlines()
        parts.extend([f"diff --git a/{path} b/{path}","new file mode 100644","--- /dev/null","+++ b/"+path,
                      f"@@ -0,0 +1,{len(lines)} @@",*["+"+line for line in lines]])
    patch.write_text("\n".join(parts)+"\n",encoding="utf8",newline="\n")
    positives=negatives=0
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        subprocess.run(["git","apply","--no-index",str(patch)],cwd=tmp,check=True,env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(HERE)))
        spec=importlib.util.spec_from_file_location("estate_effect",Path(tmp)/"tools/housing-removal-preview/rule.py")
        m=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        for k,(item,placed,stored) in catalog.items():
            for move,warning,other in (("placed_to_inventory",placed,stored),("storage_to_inventory",stored,placed)):
                args=k,item,move,warning
                assert m.removal_effect(*args,enabled=True)==PAIRS[placed,stored]
                positives+=1
                assert m.removal_effect(*args) is None
                for wrong in ((k,item,move,other),(k,item+1,move,warning),(k,item,"placed_to_storage",warning),
                              (0,item,move,warning),(k,item,move,None),(k,item,move,True)):
                    assert m.removal_effect(*wrong,enabled=True) is None
                    negatives+=1
    evidence={k:dict(item=a[0],name=names[a[0]]["Name"],remove=a[1],retrieve=a[2],r10Line=proof[k]) for k,a in catalog.items()}
    result=dict(positive=positives,negative=negatives,closedByDefault=positives,
                inputSha256={s:hashlib.sha256((EXD/(s+".exh")).read_bytes()).hexdigest() for s in ("HousingFurniture","HousingUnplacement","Item")},
                groups={f"{p}/{s}":n for (p,s),n in sorted(groups.items())},furniture=evidence)
    (HERE/"verified.json").write_text(json.dumps(result,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(len(catalog),positives,negatives,result["groups"])


if __name__=="__main__":
    verify()

