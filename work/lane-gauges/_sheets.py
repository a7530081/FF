# TC sheet access (read-only) for lane-gauges. Trait/Action/TraitTransient/ClassJobCategory use the project schemas.
import sys, functools
from pathlib import Path
ROOT = Path('D:/Download/remake')
sys.path.insert(0, str(ROOT / 'tools' / 'job_audit'))
from local_excel import read_sheet, decode_text  # noqa
EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
SCH = ROOT / 'tools' / 'job_audit' / 'schemas'
@functools.lru_cache(None)
def sheet(name, schema=True):
    return read_sheet(EXD, name, SCH if schema else None)
