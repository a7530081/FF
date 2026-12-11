import sys,json
from pathlib import Path
sys.path.insert(0,"D:/Download/remake/tools/story")
import _msq_schema as S
EXD=Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SD=Path("D:/Download/remake/state/test-work/story-schemas")
n=sys.argv[1]; lim=int(sys.argv[2]); start=int(sys.argv[3]) if len(sys.argv)>3 else 0
sc=SD/(n+".yml")
r=S.read(EXD,n,sc if sc.exists() else None)
print(n,len(r),"rows; ids",min(r),max(r))
for k in sorted(r)[start:start+lim]:
    print(k,{a:b for a,b in r[k].items() if not a.endswith("RawHex") and b not in (0,"",False)})
