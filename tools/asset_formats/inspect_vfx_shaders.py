"""Inspect installed apricot SHPK metadata and bounded actual DXBC stages.

Reuses the validated current Penumbra SHPK0x0d01 layout and native Windows
D3DDisassemble approach from inspect_bg_shader.py. Unlike its BG node rule,
this records exact default nodes and a bounded set; no VFX variant is assumed.
"""
from pathlib import Path
import struct,json,hashlib,ctypes,argparse

def inspect(path,out,limit=3):
 data=path.read_bytes();cursor=84
 version,dx,size,shader_offset,string_offset,nv,np,msize=struct.unpack_from('<8I',data,4)
 nm,hasdefaults,nc,_,ns,nt,nr,_=struct.unpack_from('<8H',data,36);nsk,nck,nmk,nn,na,nh,nd,ng=struct.unpack_from('<8I',data,52)
 if version!=0xd01 or dx!=int.from_bytes(b'DX11','little') or size!=len(data):raise ValueError('Unsupported SHPK layout')
 def read(fmt):
  nonlocal cursor
  values=struct.unpack_from('<'+fmt,data,cursor);cursor+=struct.calcsize('<'+fmt);return values
 def parameter():
  id,offset,length,texture,slot,count=read('IIHHHH');return {'id':f'{id:08x}','name':data[string_offset+offset:string_offset+offset+length].decode(),'slot':slot,'registers':count}
 stages={}
 for stage,count in [('vs',nv),('ps',np),('hs',nh),('ds',nd),('gs',ng)]:
  entries=[]
  for index in range(count):
   offset,length,c,s,r,t,unknown=read('IIHHHHI');params={key:[parameter() for _ in range(n)] for key,n in [('constants',c),('samplers',s),('resources',r),('textures',t)]};entries.append({'index':index,'offset':offset,'length':length,**params})
  stages[stage]=entries
 material_params=[read('IHH') for _ in range(nm)]
 if hasdefaults:cursor+=msize
 globals={key:[parameter() for _ in range(n)] for key,n in [('constants',nc),('samplers',ns),('textures',nt),('resources',nr)]}
 keygroups={name:[read('II') for _ in range(n)] for name,n in [('system',nsk),('scene',nck),('material',nmk)]};subview=read('II');nodes=[]
 defaults=[v for key in ['system','scene','material'] for k,v in keygroups[key]]+list(subview)
 for index in range(nn):
  selector,passes=read('II');cursor+=24;keys=read('I'*(nsk+nck+nmk+2));passlist=[read('6I') for _ in range(passes)];nodes.append({'index':index,'selector':selector,'keys':keys,'passes':passlist,'allDefaultKeys':list(keys)==defaults})
 if cursor+na*8!=shader_offset:raise ValueError('SHPK node table boundary mismatch')
 library=ctypes.WinDLL('d3dcompiler_47.dll');disasm=library.D3DDisassemble;disasm.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint,ctypes.c_char_p,ctypes.POINTER(ctypes.c_void_p)];disasm.restype=ctypes.c_long
 def disassemble(blob):
  buffer=ctypes.create_string_buffer(blob);ptr=ctypes.c_void_p();status=disasm(buffer,len(blob),0,None,ctypes.byref(ptr))
  if status:raise RuntimeError(status)
  table=ctypes.cast(ptr,ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents;address=ctypes.WINFUNCTYPE(ctypes.c_void_p,ctypes.c_void_p)(table[3])(ptr);length=ctypes.WINFUNCTYPE(ctypes.c_size_t,ctypes.c_void_p)(table[4])(ptr);result=ctypes.string_at(address,length).rstrip(b'\0').decode();ctypes.WINFUNCTYPE(ctypes.c_ulong,ctypes.c_void_p)(table[2])(ptr);return result
 chosen=sorted(nodes,key=lambda x:not x['allDefaultKeys'])[:limit];output=[];out.mkdir(parents=True,exist_ok=True)
 for stage,slot in [('vs',1),('ps',2)]:
  for index in sorted(set(p[slot] for node in chosen for p in node['passes'])):
   entry=stages[stage][index];raw=data[shader_offset+entry['offset']:shader_offset+entry['offset']+entry['length']];prefix=raw.find(b'DXBC',0,24)
   if prefix<0:raise ValueError('DXBC prefix missing')
   blob=raw[prefix:];file=out/f'{stage}-{index}.txt';file.write_text(disassemble(blob),encoding='utf-8');output.append({'stage':stage,**entry,'bytecodePrefix':prefix,'sha256':hashlib.sha256(blob).hexdigest(),'disassembly':str(file.resolve())})
 report={'source':str(path.resolve()),'sourceSha256':hashlib.sha256(data).hexdigest(),'version':version,'stageCounts':{k:len(v) for k,v in stages.items()},'nodeCount':len(nodes),'keygroups':keygroups,'defaultSubviewKeys':subview,'globals':globals,'materialParameters':material_params,'selectedNodes':chosen,'stages':output,'scope':'Actual installed native shader metadata/bytecode. Runtime AVFX-to-permutation mapping remains unverified.'};(out/'shader-evidence.json').write_text(json.dumps(report,indent=2),encoding='utf-8');return report

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('output',type=Path);p.add_argument('--nodes',type=int,default=3);a=p.parse_args();r=inspect(a.input,a.output,a.nodes);print(json.dumps({k:r[k] for k in ['stageCounts','nodeCount','scope']}))
