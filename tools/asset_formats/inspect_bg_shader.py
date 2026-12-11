"""Focused read-only installed bg.shpk DXBC inspection for Toto-Rak boss3.
Usage: python inspect_bg_shader.py native-bg.shpk output-directory
Layout validated against primary Penumbra.GameData/Files/ShpkFile.cs (0x0d01).
Uses Windows D3DDisassemble, retaining source and blob hashes.
"""
from pathlib import Path
import struct,json,hashlib,ctypes,sys

p=Path(sys.argv[1]);data=p.read_bytes();cursor=84
version,dx,size,shader_offset,string_offset,nv,np,msize=struct.unpack_from('<8I',data,4)
nm,hasdefaults,nc,_,ns,nt,nr,_=struct.unpack_from('<8H',data,36)
nsk,nck,nmk,nn,na,nh,nd,ng=struct.unpack_from('<8I',data,52)
assert version==0xd01 and dx==int.from_bytes(b'DX11','little') and size==len(data)
def read(fmt):
 global cursor
 v=struct.unpack_from('<'+fmt,data,cursor);cursor+=struct.calcsize('<'+fmt);return v
def parameter():
 id,off,length,texture,slot,count=read('IIHHHH')
 return {'id':f'{id:08x}','name':data[string_offset+off:string_offset+off+length].decode(),'slot':slot,'registers':count}
stages={}
for stage,count in [('vs',nv),('ps',np),('hs',nh),('ds',nd),('gs',ng)]:
 entries=[]
 for i in range(count):
  off,length,c,s,r,t,unknown=read('IIHHHHI')
  params={}
  for name,n in [('constants',c),('samplers',s),('resources',r),('textures',t)]:params[name]=[parameter() for _ in range(n)]
  entries.append({'index':i,'offset':off,'length':length,**params})
 stages[stage]=entries
material_params=[read('IHH') for _ in range(nm)]
if hasdefaults:cursor+=msize
globals={name:[parameter() for _ in range(n)] for name,n in [('constants',nc),('samplers',ns),('textures',nt),('resources',nr)]}
keygroups={name:[read('II') for _ in range(n)] for name,n in [('system',nsk),('scene',nck),('material',nmk)]}
subview=read('II');candidates=[]; found=set()
for i in range(nn):
 selector,passes=read('II');cursor+=24
 keys=read('I'*(nsk+nck+nmk+2));passlist=[read('6I') for _ in range(passes)]
 material_values=keys[nsk+nck:nsk+nck+nmk]
 found.add(tuple(material_values))
 if all(value==(0x1df2985c if key==0xb616dc5a else default) for (key,default),value in zip(keygroups['material'],material_values)):
  candidates.append({'index':i,'selector':selector,'keys':keys,'passes':passlist})

assert cursor+na*8 == shader_offset, (cursor,na,shader_offset)
print('Counts',nv,np,nn,'matching material',len(candidates),'keys',keygroups,'subview',subview)
out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
library=ctypes.WinDLL('d3dcompiler_47.dll');disasm=library.D3DDisassemble
disasm.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint,ctypes.c_char_p,ctypes.POINTER(ctypes.c_void_p)];disasm.restype=ctypes.c_long
def disassemble(blob):
 buffer=ctypes.create_string_buffer(blob);ptr=ctypes.c_void_p();status=disasm(buffer,len(blob),0,None,ctypes.byref(ptr))
 if status:raise RuntimeError(status)
 vtable=ctypes.cast(ptr,ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
 address=ctypes.WINFUNCTYPE(ctypes.c_void_p,ctypes.c_void_p)(vtable[3])(ptr)
 length=ctypes.WINFUNCTYPE(ctypes.c_size_t,ctypes.c_void_p)(vtable[4])(ptr)
 result=ctypes.string_at(address,length).rstrip(b'\0').decode()
 ctypes.WINFUNCTYPE(ctypes.c_ulong,ctypes.c_void_p)(vtable[2])(ptr)
 return result
# Select a material-matching node with the most texture resources. Runtime scene-key selection is unverified.
node=max(candidates,key=lambda n:max(len(stages['ps'][p[2]]['textures']) for p in n['passes']))
selected={}
for stage,offset_in_pass in [('vs',1),('ps',2)]:
 ids=sorted(set(v[offset_in_pass] for v in node['passes']))
 selected[stage]=[]
 for index in ids:
  e=stages[stage][index];start=shader_offset+e['offset']+(8 if stage=='vs' else 0)
  blob=data[start:shader_offset+e['offset']+e['length']];assert blob[:4]==b'DXBC'
  file=out/f'{stage}-{index}.txt';file.write_text(disassemble(blob),encoding='utf-8')
  selected[stage].append({**e,'sha256':hashlib.sha256(blob).hexdigest(),'disassembly':str(file)})
report={'source':str(p),'source_sha256':hashlib.sha256(data).hexdigest(),'version':version,'stage_counts':{k:len(v) for k,v in stages.items()},'material_parameters':[{'id':f'{k:08x}','offset':o,'size':s} for k,o,s in material_params],'keygroups':keygroups,'node':node,'selected':selected,'matching_material_nodes':len(candidates),'scope':'Native bytecode disassembly of maximum-texture material-matching node; runtime scene-key selection not proven. Layout follows current Penumbra.GameData ShpkFile parser. Default material keys except boss3 texture-mode override b616dc5a=1df2985c.'}
(out/'evidence.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps({'selected':{k:[v['index'] for v in a] for k,a in selected.items()},'output':str(out)}))

