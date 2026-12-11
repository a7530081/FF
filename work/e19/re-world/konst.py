import sys,struct; sys.path.insert(0,'D:/Download/remake/work/lane-flight')
from _lf import *
from e2_pe import data, off2rva
for name,pat in [('f20.57',struct.pack('<f',3600/175)),('d20.57',struct.pack('<d',3600/175)),('d175/3600',struct.pack('<d',175/3600)),('f175/3600',struct.pack('<f',175/3600)),('imm144 imul',b'\x69')]:
    if name.startswith('imm'): continue
    i=data.find(pat); n=0
    while i>=0 and n<10:
        print(name,'at',hex(off2rva(i))); n+=1; i=data.find(pat,i+1)
