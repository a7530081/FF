import sys,pickle,time,re
from pathlib import Path
sys.path.insert(0,"D:/Download/remake/tools/story")
import _msq_schema as S
EXD=Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SD=Path("D:/Download/remake/state/test-work/story-schemas")
t=time.time()
q=S.read(EXD,"Quest",SD/"04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml")
print(len(q),time.time()-t)
slim={}
for k,v in q.items():
    d={a:b for a,b in v.items() if not a.endswith("RawHex") and b not in (0,"",False)}
    slim[k]=d
pickle.dump(slim,open("cache/quest.pkl","wb"))
