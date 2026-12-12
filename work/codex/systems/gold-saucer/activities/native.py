"""Load only named TC sheets/columns; return a row-index map and normalize display control codes."""
from pathlib import Path
import re,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
sys.path.insert(0,str(ROOT/"tools/store"))
from exdio import Exh,load_page,read_col
def read(sheet,columns):
    header=Exh(sheet)
    if header.variant!=1:raise ValueError(sheet)
    rows={}
    for start,_ in header.pages:
        for k,_,_,count,body in load_page(sheet,start)[3]:
            assert count==1
            vals=[read_col(header,body,i) for i in columns]
            rows[k]=[re.sub(r"\x02[^\x03]*\x03","",v) if isinstance(v,str) else v for v in vals]
    return rows
