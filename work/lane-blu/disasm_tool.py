import sys
sys.path.insert(0,'work/lane-blu'); sys.path.insert(0,'work/lane-blu/pylib')
from exe_xref import *
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
def dis(rva,n):
    o=rva2off(rva)
    for i in md.disasm(data[o:o+n],IB+rva):
        print(f'{i.address-IB:08x}: {i.mnemonic} {i.op_str}')
if __name__=='__main__':
    dis(int(sys.argv[1],16),int(sys.argv[2],0))
