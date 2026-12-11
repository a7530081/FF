import sys,json
from pathlib import Path
sys.path.insert(0,'D:/Download/remake/tools/job_audit')
from local_excel import read_sheet
import _skilldefs_sestr as S
R=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
SC=Path('D:/Download/remake/tools/job_audit/schemas')
_c={}
def sheet(n,schema=False):
    k=(n,schema)
    if k not in _c: _c[k]=read_sheet(R,n,SC if schema else None)
    return _c[k]
def tip(aid,job=0,level=100):
    t=sheet('ActionTransient').rows.get(aid)
    if not t: return None
    cols=[k for k in t if k.startswith('Column')]
    k0=[k for k in t][0]
    return t
