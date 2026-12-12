"""Reuse the pinned ARR generator and extract only the HW duty selection."""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
BASE = "c7c326c"
def source(path):
    return subprocess.check_output(["git","-C",str(ROOT),"show",BASE+":"+path]).decode("utf8")
def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Generator selection changed: "+old)
    return text.replace(old,new)

assignments = json.loads((OUT.parent/"duties/inventory.json").read_bytes())["assignments"]
ids = [r["cfc"] for r in assignments]
assert len(ids)==len(set(ids))==14
obs = source("work/codex/arr-base/15-duty-coverage/observations.py")
obs = replace(obs,"{q['cfc'] for q in read('work/codex/arr-base/roadmap.json')['duties']}",repr(set(ids)))
gen = source("work/lane-duty/tools/build_duties.py")
gen = replace(gen,'DUTIES = [r["cfc"] for r in route["duties"]]',"DUTIES = "+repr(ids))
gen = gen[:gen.index('    indexed = {d["cfc"]: d for d in index["duties"]}')]
with TemporaryDirectory(dir=OUT) as tmp:
    temp = Path(tmp)
    for name,program,args in [
        ("observations.py",obs,["--root",ROOT,"--output",temp/"rows.json"]),
        ("duties.py",gen,["--source",ROOT,"--arr-coverage","--observations",temp/"rows.json","--output",temp/"out"])]:
        script=temp/name
        script.write_text(program,encoding="utf8")
        subprocess.run([sys.executable,"-B","-X","utf8",script,*args],check=True)
    for r in assignments:
        doc=json.loads((temp/"out"/f"cfc-{r['cfc']}.json").read_bytes())
        assert doc["duty"]["territoryType"]==r["territory"] and doc["duty"]["instanceContentRow"]==r["instance"]
        doc["questSources"]=[dict(quest=r["quest"],instruction=r["nativeInstruction"],objectives=r["objectives"])]
        (OUT/f"cfc-{r['cfc']}.json").write_text(json.dumps(doc,ensure_ascii=False,indent=1)+"\n",encoding="utf8")
