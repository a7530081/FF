import sys
from pathlib import Path
sys.path.insert(0,'D:/Download/remake/work/lane-world-data/tools/npcs')
import _sheets as S
S.SRC=Path('D:/Download/remake/tools/territory/npcs/schemas_src')
S.EXPANDED=Path('D:/Download/remake/work/lane-world-data/build/schemas_expanded')
read=S.read

def raw(name, rows=None):
    """unnamed read (Column<N>) of a sheet without a local schema"""
    sys.path.insert(0, 'D:/Download/remake/tools/job_audit')
    import local_excel as LE
    return LE.read_sheet(S.EXD, name, None, row_ids=rows)
