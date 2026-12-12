from pathlib import Path
import json
from normalize import normalized,REL
source=(Path(__file__).resolve().parents[5]/REL).read_bytes()
patched=normalized(source)
assert normalized(patched)==patched
old=json.loads(source)
new=json.loads(patched)
assert new["markers"].pop("popRanges")==[]
assert new==old
for edit in ("wrong-map","positive-count","preserve-real-pops","unknown-source"):
    value=json.loads(source)
    if edit=="wrong-map":value["bg"]=""
    elif edit=="positive-count":value["counts"]["popRanges"]=1
    elif edit=="preserve-real-pops":value["markers"]["popRanges"]=[{"InstanceId":1}]
    else:value["unrecognized"]=True
    try: normalized(json.dumps(value).encode())
    except ValueError: continue
    raise AssertionError(edit)
print("one semantic change + idempotence + four rejection checks passed")
