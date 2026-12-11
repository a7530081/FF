import sys
sys.path.insert(0,'D:/Download/remake')
from pathlib import Path
from tools.job_audit.local_excel import read_sheet
P=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
S=Path('D:/Download/remake/work/world-evidence-pack/v2/research_completion/combat_stats/repositories/xivdev__EXDSchema/source')
def sh(n,schema=True):
    try:
        return read_sheet(P,n,S if schema else None)
    except Exception as e:
        print('schema fail',n,str(e)[:100]); return read_sheet(P,n,None)
