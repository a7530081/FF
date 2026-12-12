"""Bounded reads of native TC rows. Check physical type/offset against the R10 schema before reading."""
import json,sys,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/"tools/store"))
from exdio import Exh,load_page,read_col
SCHEMA=ROOT.parent/"FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema"
def rows(sheet,fields,keys=None):
    h=Exh(sheet)
    schema={v["name"]:v for v in json.loads((SCHEMA/(sheet+".json")).read_bytes())["fields"]}
    idx=[]
    for f in fields:
        s=schema[f]
        col=s["original_index"]
        if h.cols[col]!=(s["original_type_code"],s["original_offset"]):raise ValueError((sheet,f,col,h.cols[col]))
        idx.append(col)
    result={}
    for page,_ in h.pages:
        for key,_,_,n,body in load_page(sheet,page)[3]:
            if keys is not None and key not in keys:continue
            for j in range(n):
                sub=struct.unpack_from(">H",body,j*(h.dsz+2))[0] if h.variant==2 else None
                result[(key,sub) if sub is not None else key]=dict(zip(fields,[read_col(h,body,i,j) for i in idx]))
    return result

def require_blocked(action):
    try:action()
    except (ValueError,PermissionError):return
    raise AssertionError("refusal expected")
