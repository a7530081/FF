"""Bounded AVFX/TMB structure adapter based on mature format definitions.

AVFX reversed tags/alignment follow Physis avfx.rs (GPL3+); scalar, curve,
timeline and TMB C002/C010/C012/C063 layouts follow pinned VFXEditor sources.
Unknown payloads remain raw offsets/hashes; no invented particle behavior.
"""
from pathlib import Path
import hashlib,json,math,struct

PARTICLE_TYPES=['Parameter','Powder','Windmill','Line','Laser','Model','Polyline','Reserve0','Quad','Polygon','Decal','DecalRing','Disc','LightModel','ModelSkin','Dissolve']
DRAW_MODES=['Blend','Multiply','Add','Subtract','Screen','Reverse','Min','Max','Opacity','Unknown_Multiply_9','Unknown_Add_10','Unknown_Subtract_11','Unknown_Screen_12']

def avfx(data):
 def sequence(start,end,depth=0):
  if depth>24:raise ValueError('Excessive AVFX nesting')
  result=[];p=start
  while p<end:
   if p+8>end:raise ValueError('Truncated AVFX block header')
   raw=data[p:p+4];tag=raw.rstrip(b'\0')[::-1].decode('ascii')
   if not tag or not all(c.isalnum() or c=='_' for c in tag):raise ValueError('Non-tag payload')
   size=struct.unpack_from('<I',data,p+4)[0];stop=p+8+size;aligned=p+8+(size+3)//4*4
   if stop>end or aligned>end:raise ValueError('AVFX child bounds exceed parent')
   payload=data[p+8:stop];item={'tag':tag,'offset':p,'size':size}
   if tag=='Tex':item['path']=payload.split(b'\0')[0].decode('utf-8')
   elif tag in ['Name','SdNm']:item['string']=payload.split(b'\0')[0].decode('utf-8')
   elif tag=='Keys' and size%16==0:
    item['keys']=[{'time':t,'type':k,'data':[x,y,z]} for t,k,x,y,z in struct.iter_unpack('<hhfff',payload)]
   elif size==4:
    item['i32']=struct.unpack('<i',payload)[0];f=struct.unpack('<f',payload)[0]
    if math.isfinite(f):item['f32']=f
   elif size:
    try:item['children']=sequence(p+8,stop,depth+1)
    except (ValueError,UnicodeError,struct.error):
     item['rawSha256']=hashlib.sha256(payload).hexdigest()
     if size<=128:item['rawHex']=payload.hex()
   result.append(item);p=aligned
  return result
 tree=sequence(0,len(data))
 if len(tree)!=1 or tree[0]['tag']!='AVFX':raise ValueError('Invalid native AVFX root')
 root=tree[0]['children'];textures=[x['path'] for x in root if x['tag']=='Tex'];groups={tag:[x for x in root if x['tag']==tag] for tag in ['Schd','TmLn','Emit','Ptcl','Bind','Efct','Modl']}
 models=[]
 for model in groups['Modl']:
  vertices=[];triangles=[];emit_vertices=[]
  for block in model.get('children',[]):
   payload=data[block['offset']+8:block['offset']+8+block['size']]
   if block['tag']=='VDrw':
    if len(payload)%36:raise ValueError('Native draw vertex stride mismatch')
    for start in range(0,len(payload),36):
     position=list(struct.unpack_from('<4e',payload,start));uvs=[list(struct.unpack_from('<2e',payload,start+20+uv*4)) for uv in range(4)]
     if not all(math.isfinite(v) for v in position+sum(uvs,[])):raise ValueError('Nonfinite native effect geometry')
     vertices.append({'position':position,'normalBytes':list(payload[start+8:start+12]),'tangentBytes':list(payload[start+12:start+16]),'colorBytes':list(payload[start+16:start+20]),'uvs':uvs})
   elif block['tag']=='VIdx':
    if len(payload)%6:raise ValueError('Native effect triangle stride mismatch')
    triangles=[list(x) for x in struct.iter_unpack('<3H',payload)]
   elif block['tag']=='VEmt':
    if len(payload)%28:raise ValueError('Native emission vertex stride mismatch')
    emit_vertices=[{'position':list(x[:3]),'normal':list(x[3:6]),'colorBytes':list(x[6:])} for x in struct.iter_unpack('<6f4B',payload)]
  if any(i>=len(vertices) for triangle in triangles for i in triangle):raise ValueError('Native effect triangle index out of bounds')
  models.append({'vertices':vertices,'triangles':triangles,'emitVertices':emit_vertices,'sourceOffset':model['offset'],'scope':'Original embedded AVFX model geometry; shader/frame selection separate.'})
 return {'format':'avfx','sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'textures':textures,'models':models,'groupCounts':{k:len(v) for k,v in groups.items()},'tree':root,'scope':'Native block structure, curve keys, embedded model geometry and references; full evaluation parity is not implied.'}

def value(node,tag,kind='i32',default=None):
 return next((x.get(kind,default) for x in node.get('children',[]) if x['tag']==tag),default)

def child(node,tag):return next((x for x in node.get('children',[]) if x['tag']==tag),{})

def tmb(data):
 if data[:4]!=b'TMLB' or len(data)<12:raise ValueError('Invalid TMB')
 size,count=struct.unpack_from('<II',data,4)
 if size!=len(data):raise ValueError('TMB declared size mismatch')
 p=12;entries=[]
 def offset_string(p,field):
  offset=struct.unpack_from('<i',data,p+field)[0];pos=p+8+offset
  if not 0<=pos<len(data):raise ValueError('TMB string pointer bounds')
  end=data.find(b'\0',pos)
  if end<0:raise ValueError('TMB unterminated string')
  return data[pos:end].decode('utf-8')
 def vector(p,field,n):
  offset,count=struct.unpack_from('<ii',data,p+field)
  if not offset:return None
  if count!=n or not 0<=p+8+offset<=len(data)-n*4:raise ValueError('TMB vector pointer bounds')
  return list(struct.unpack_from('<'+'f'*n,data,p+8+offset))
 def timeline_ids(p,field):
  offset,count=struct.unpack_from('<ii',data,p+field);pos=p+8+offset
  if count<0 or not 0<=pos<=len(data)-count*2:raise ValueError('TMB timeline pointer bounds')
  return list(struct.unpack_from('<'+'h'*count,data,pos))
 for index in range(count):
  tag=data[p:p+4].decode('ascii');length=struct.unpack_from('<I',data,p+4)[0]
  if length<8 or p+length>len(data):raise ValueError('TMB entry bounds')
  entry={'tag':tag,'offset':p,'size':length}
  if tag.startswith('C') or tag in ['TMAC','TMTR']:
   entry['id'],entry['time']=struct.unpack_from('<hh',data,p+8)
  if tag=='TMAC':entry['abilityDelay']=struct.unpack_from('<i',data,p+12)[0];entry['trackIds']=timeline_ids(p,20)
  elif tag=='TMTR':entry['entryIds']=timeline_ids(p,12)
  elif tag in ['C002','C010','C012','C063']:
   entry['duration']=struct.unpack_from('<i',data,p+12)[0]
   field={'C002':24,'C010':32,'C012':20,'C063':20}[tag];entry['path']=offset_string(p,field)
   if tag=='C012':
    entry['bind1']=dict(zip(['origin','type','id'],struct.unpack_from('<BBh',data,p+24)));entry['bind2']=dict(zip(['origin','type','id'],struct.unpack_from('<BBh',data,p+28)))
    entry.update({'scale':vector(p,32,3),'rotation':vector(p,40,3),'position':vector(p,48,3),'rgba':vector(p,56,4),'visibility':struct.unpack_from('<I',data,p+64)[0]})
   elif tag=='C010':entry['animationFrameRange']=list(struct.unpack_from('<ff',data,p+24));entry['timeControl']=bool(data[p+20])
   elif tag=='C063':entry['soundIndex']=struct.unpack_from('<i',data,p+24)[0]
  entries.append(entry);p+=length
 tracks={x['id']:x for x in entries if x['tag']=='TMTR'}
 for actor_index,actor in enumerate(x for x in entries if x['tag']=='TMAC'):
  for track_id in actor['trackIds']:
   for entry_id in tracks[track_id]['entryIds']:
    entry=next(x for x in entries if x.get('id')==entry_id);entry['actorIndex']=actor_index;entry['trackId']=track_id;entry['actorTime']=actor['time'];entry['trackTime']=tracks[track_id]['time']
 return {'format':'tmb','sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'entries':entries,'entryBytesEnd':p,'scope':'Original time units and pointer-linked actors/tracks/events. No assumed frame-rate conversion or gameplay hit timing.'}
