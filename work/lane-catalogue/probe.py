import sys
from pathlib import Path
sys.path.insert(0,"D:/Download/remake/tools/story")
import _msq_schema as S
EXD=Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SD=Path("D:/Download/remake/state/test-work/story-schemas")
for n in sys.argv[1:]:
    try:
        f,cols,pages,langs=S.named_columns(EXD,n,None)
        print(n,"fixed",f,"ncol",len(cols),"pages",pages[:3],len(pages),"langs",langs)
        if (SD/(n+".yml")).exists():
            try:
                S.named_columns(EXD,n,SD/(n+".yml")); print("  schema OK")
            except Exception as e: print("  schema FAIL",e)
    except Exception as e: print(n,"ERR",e)
