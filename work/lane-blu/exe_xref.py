import sys,re,struct,pickle,os
sys.path.insert(0,'work/lane-blu/pylib')
import pefile,capstone
EXE='work/original-client-run/game/ffxiv_dx11.exe'
pe=pefile.PE(EXE,fast_load=True); IB=pe.OPTIONAL_HEADER.ImageBase
data=open(EXE,'rb').read()
secs={s.Name.rstrip(b'\0').decode():s for s in pe.sections}
def off2rva(off):
    for s in pe.sections:
        if s.PointerToRawData<=off<s.PointerToRawData+s.SizeOfRawData: return off-s.PointerToRawData+s.VirtualAddress
def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress<=rva<s.VirtualAddress+max(s.Misc_VirtualSize,s.SizeOfRawData): return rva-s.VirtualAddress+s.PointerToRawData
T=secs['.text']; lo=T.VirtualAddress; seg=data[T.PointerToRawData:T.PointerToRawData+T.SizeOfRawData]
PK='work/lane-blu/xref.pkl'
if os.path.exists(PK): idx=pickle.load(open(PK,'rb'))
else:
    idx={}
    for m in re.finditer(rb'[\x48\x4c][\x8d\x8b][\x05\x0d\x15\x1d\x25\x2d\x35\x3d]',seg):
        o=m.start(); d=struct.unpack_from('<i',seg,o+3)[0]; idx.setdefault(lo+o+7+d,[]).append(lo+o)
    pickle.dump(idx,open(PK,'wb'))
# pdata functions
P=secs['.pdata']; funcs=[]
for k in range(0,P.Misc_VirtualSize,12):
    b,e,u=struct.unpack_from('<III',data,P.PointerToRawData+k)
    if b==0: break
    funcs.append((b,e))
import bisect
starts=[f[0] for f in funcs]
def func_of(rva):
    i=bisect.bisect_right(starts,rva)-1
    return funcs[i] if i>=0 and funcs[i][0]<=rva<funcs[i][1] else None
if __name__=='__main__':
    for name in sys.argv[1:]:
        for m in re.finditer(re.escape(name.encode())+b'\x00',data):
            r=off2rva(m.start())
            refs=idx.get(r,[])
            print(name,hex(r),[ (hex(x),hex(func_of(x)[0]) if func_of(x) else None) for x in refs])
