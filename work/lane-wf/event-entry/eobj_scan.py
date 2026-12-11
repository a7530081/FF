import sys, struct, collections
from pathlib import Path
sys.path.insert(0, 'D:/Download/remake/tools/job_audit')
import local_excel
EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
def cols(name):
    h=(EXD/(name+'.exh')).read_bytes()
    n=struct.unpack_from('>H',h,8)[0]
    raw=list(struct.iter_unpack('>HH',h[32:32+4*n]))
    return sorted(enumerate(raw), key=lambda it:(it[1][1],it[1][0]))
for nm in ('EObj',):
    c=cols(nm); print(nm,[(i,hex(t),hex(o)) for i,(t,o) in c])
s=local_excel.read_sheet(EXD,'EObj',None)
cnt=collections.Counter()
ex=collections.defaultdict(list)
keys=None
for rid,row in s.rows.items():
    if keys is None: keys=list(row.keys()); print(keys)
    d=row['Column0'] if isinstance(row.get('Column0'),int) else None
    for k,v in row.items():
        if isinstance(v,int) and v>0xffff and (v>>16) in (0x3a,0x1b,0x04,0x0b,0x09,0x2c,0x2a,0x16,0x1e,0x1f,0x2b,0x35,0x36,0x3b):
            cnt[(k,v>>16)]+=1
            if len(ex[(k,v>>16)])<6: ex[(k,v>>16)].append((rid,hex(v),{kk:vv for kk,vv in row.items() if kk in('Column1','Column2','Column3','Column4','Column5','Column6','Column7','Column8')}))
for k in sorted(cnt): print(k,hex(k[1]),cnt[k]); [print('   ',e) for e in ex[k][:6]]
