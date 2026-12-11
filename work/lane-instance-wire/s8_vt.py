# Find vtables that contain a given function pointer at a given slot; print other slots. Args: fn_rva slot [slot2 ...]
import sys, os, struct; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _w import *
fn = int(sys.argv[1], 16); slot = int(sys.argv[2]); others = [int(x) for x in sys.argv[3:]]
rd_ = secs['.rdata']; o = rd_.PointerToRawData; n = rd_.SizeOfRawData
blob = data[o:o+n]; target = struct.pack('<Q', IB + fn)
p = blob.find(target)
while p >= 0:
    if p % 8 == 0:
        base = rd_.VirtualAddress + p - slot * 8
        vals = {s: struct.unpack_from('<Q', blob, p - slot*8 + s*8)[0] - IB for s in others}
        print(f'vtable 0x{base:x}: ' + ' '.join(f'[{s}]=0x{v:x}' for s, v in vals.items()))
    p = blob.find(target, p + 1)
