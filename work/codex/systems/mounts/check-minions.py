"""Exercise the existing owned-minion flow without starting its host."""
from pathlib import Path
import struct
import sys
import json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/"local/work/original-client-run"))
import store_flow as flow
ids=[int(r["id"]) for r in json.loads((HERE/"sample.json").read_bytes())["Companion"]["sample"]]
assert len(ids)==2
for row in ids:
    steps,active=flow.minion_steps(flow.CT_SUMMON_MINION,row,ids)
    assert active==row and len(steps)==1 and struct.unpack_from("<HxxI",steps[0].payload)==(270,row)
steps,active=flow.minion_steps(flow.CT_SUMMON_MINION,ids[1],[ids[0]])
assert steps==[] and active is None
steps,active=flow.minion_steps(flow.CT_DESPAWN_MINION,0,ids)
assert active==0 and struct.unpack_from("<HxxI",steps[0].payload)==(270,0)
print("4/4 minion checks")
