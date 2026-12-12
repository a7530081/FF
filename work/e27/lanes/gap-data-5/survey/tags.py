import sys,re
sys.path.insert(0,'D:/Download/remake/tools/job_audit')
from local_excel import read_sheet
from pathlib import Path
T=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
def rdint(b,i):
    t=b[i]
    if t<0xF0: return t-1,i+1
    if t==0xF0: return b[i+1],i+2
    if t==0xF1: return b[i+1]<<8,i+2
    if t==0xF2: return (b[i+1]<<8)|b[i+2],i+3
    if t==0xF6: return (b[i+1]<<16)|(b[i+2]<<8)|b[i+3],i+4
    if t==0xFA: return (b[i+1]<<16)|(b[i+2]<<8)|b[i+3],i+4
    if t==0xFE: return int.from_bytes(b[i+1:i+5],'big'),i+5
    if t==0xFF:
        n,j=rdint(b,i+1); return b[j:j+n].decode('utf-8','replace'),j+n
    return ('?%02x'%t),i+1
def tags(b):
    out=[];i=0
    while i<len(b):
        if b[i]==2:
            typ=b[i+1]; ln,j=rdint(b,i+2); body=b[j:j+ln]; i=j+ln+1
            if typ==0x28:
                args=[];k=0
                while k<len(body):
                    v,k=rdint(body,k); args.append(v)
                out.append(('Sheet',args))
        else: i+=1
    return out
for n in sys.argv[1:]:
    s=read_sheet(T,n)
    for r,v in s.rows.items():
        h=v.get('Column1RawHex','')
        if '0228' in h:
            print(n,r,v['Column0'],tags(bytes.fromhex(h)))
