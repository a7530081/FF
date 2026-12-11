import sys
from pathlib import Path
sys.path.insert(0, 'D:/Download/remake/tools/job_audit')
import local_excel
EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
def sheet(name):
    return local_excel.read_sheet(EXD, name, None)
if __name__ == '__main__':
    name = sys.argv[1]
    s = sheet(name)
    print(type(s), len(s) if hasattr(s,'__len__') else '')
    ids = [int(x) for x in sys.argv[2:]]
    for i in ids:
        try: print(i, s.rows.get(i))
        except Exception as e: print(i, 'ERR', e)
