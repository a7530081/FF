"""Normalize exact decoded native VFX data into a client-readable contract.

Duplicate list blocks are cumulative snapshots: use the final block, matching
VFXEditor ReadContents. Curves retain native frames/tangents/interpolation.
"""
from pathlib import Path
import argparse,json,struct
from native_vfx import child,value,PARTICLE_TYPES,DRAW_MODES

def last(node,tag):return next((x for x in reversed(node.get('children',[])) if x['tag']==tag),{})

def fields(node):
 result={}
 for item in node.get('children',[]):
  if 'i32' in item:result[item['tag']]=item['i32']
  elif item.get('size')==1 and 'rawHex' in item:result[item['tag']]=int(item['rawHex'],16)
 return result

def records(node,tag,delimiter):
 items=[];current={}
 for field in last(node,tag).get('children',[]):
  if field['tag']==delimiter and current:items.append(current);current={}
  current[field['tag']]=field.get('i32',int(field.get('rawHex','0'),16) if field.get('size')==1 else None)
 if current:items.append(current)
 return items

def curve(node):
 if not node:return None
 result={'preBehavior':value(node,'BvPr'),'postBehavior':value(node,'BvPo'),'randomType':value(node,'RanT'),'keys':child(node,'Keys').get('keys',[])}
 if not result['keys']:
  result={'axisConnect':value(node,'ACT'),'randomAxisConnect':value(node,'ACTR'),'components':{item['tag']:curve(item) for item in node.get('children',[]) if item.get('children')}}
 return result

def transform(node):return {name:curve(last(node,tag)) for name,tag in [('position','Pos'),('rotation','Rot'),('scale','Scl'),('color','Col')]}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('cache',type=Path);a=p.parse_args();cache=a.cache.resolve();decoded=json.loads((cache/'decoded-manifest.json').read_text(encoding='utf-8'));sources=json.loads((cache/'source-manifest.json').read_text(encoding='utf-8'));textures=json.loads((cache/'textures/texture-export.json').read_text(encoding='utf-8'));by_texture={x['nativePath']:x for x in textures};effects={};timelines={}
 for native_texture, exported in by_texture.items():
  raw_texture=Path(sources['files'][native_texture]['path']).read_bytes()
  code=struct.unpack_from('<I',raw_texture,4)[0]
  exported['formatCode']=code
  exported['formatName']={0x1131:'A8',0x3420:'BC1_DXT1',0x3431:'BC3_DXT5'}.get(code,'Unsupported')
  exported['maskOnly']=code==0x1131
 for native,path in decoded['files'].items():
  report=json.loads(Path(path).read_text(encoding='utf-8'))
  if report['format']=='tmb':timelines[native]=report;continue
  nodes=report['tree'];effect={'nativePath':native,'sha256':report['sha256'],'decodedPath':path,'textures':[{**by_texture[t],'index':i} for i,t in enumerate(report['textures'])],'schedulers':[],'timelines':[],'emitters':[],'particles':[],'binders':[],'unhandled':['Original embedded mesh and special particle data','Full game-native shader math/soft particles/distortion/multiple texture composition','Binder native spatial semantics and attachment parity','Native random distribution, effector and nested-emitter runtime parity','Native AVFX seconds-per-frame not established; preserve nativeFrame values']}
  effect['models']=report.get('models',[])
  for node in nodes:
   if node['tag']=='Schd':effect['schedulers'].append({'fields':fields(node),'items':records(node,'Item','bEna')})
   elif node['tag']=='TmLn':effect['timelines'].append({'fields':fields(node),'items':records(node,'Item','bEna'),'clips':[x for x in node.get('children',[]) if x['tag']=='Clip']})
   elif node['tag']=='Emit':effect['emitters'].append({'fields':fields(node),'life':{'value':value(child(node,'Life'),'Val','f32'),'random':value(child(node,'Life'),'ValR','f32')},'createCount':curve(child(node,'CrC')),'createInterval':curve(child(node,'CrI')),'createCountRandom':curve(child(node,'CrCR')),'createIntervalRandom':curve(child(node,'CrIR')),'particleItems':records(node,'ItPr','bEnb'),'emitterItems':records(node,'ItEm','bEnb'),'transform':transform(node)})
   elif node['tag']=='Ptcl':
    kind=value(node,'PrVT');mode=value(node,'RMT');channels={}
    for tag in ['TC1','TC2','TC3','TC4','TN','TR','TD','TP']:
     n=child(node,tag);props=fields(n);texturelist=child(n,'TLst');raw=Path(sources['files'][native]['path']).read_bytes();indices=list(raw[texturelist['offset']+8:texturelist['offset']+8+texturelist['size']]) if texturelist else []
     channels[tag]={'fields':props,'textureIndices':indices,'textureNumber':curve(child(n,'TxN'))}
    effect['particles'].append({'fields':fields(node),'type':kind,'typeName':PARTICLE_TYPES[kind] if kind is not None and kind<len(PARTICLE_TYPES) else 'Unknown','drawMode':mode,'drawModeName':DRAW_MODES[mode] if mode is not None and mode<len(DRAW_MODES) else 'Unknown','life':{'value':value(child(node,'Life'),'Val','f32'),'random':value(child(node,'Life'),'ValR','f32')},'transform':transform(node),'textures':channels,'uvSets':[{'fields':fields(uv),'scale':curve(child(uv,'Scl')),'scroll':curve(child(uv,'Scr')),'rotation':curve(child(uv,'Rot')),'raw':uv} for uv in node.get('children',[]) if uv['tag']=='UvSt']})
   elif node['tag']=='Bind':effect['binders'].append({'fields':fields(node),'properties':{tag:{'fields':fields(child(node,tag)),'position':curve(child(child(node,tag),'Pos')),'raw':child(node,tag)} for tag in ['PrpS','Prp1','Prp2','PrpG']}})
  for node, particle in zip([n for n in nodes if n['tag']=='Ptcl'],effect['particles']):
   particle['geometryData']={'fields':fields(child(node,'Data')),'curves':{n['tag']:curve(n) for n in child(node,'Data').get('children',[]) if n.get('children')},'raw':child(node,'Data')}
  for binder in effect['binders']:
   for properties in binder['properties'].values():
    properties['name']=child(properties['raw'],'Name').get('string')
    props=properties['fields'];properties['bindPointName']={0:'Caster',1:'Target'}.get(props.get('BPT'),'Unknown');properties['targetPointName']={0:'Origin',1:'FitGround',2:'DamageCircle',3:'ByName'}.get(props.get('BPTP'),'Unknown')
  effects[native]=effect
 contract={'schemaVersion':1,'timing':{'unit':'nativeFrame','framesPerSecond':None,'tmbPapReference':'VFXEditor PapMotionSkeleton uses30frames/sec for PAP sampling; native AVFX rate not independently established. Do not silently assume all AVFX/TMB units match.'},'curveDefinition':{'keyRecord':'time:int16,interpolation:int16,data:float3','nonColorData':'x=outgoingWeight,y=incomingWeight,z=value','rgbData':'r,g,b','interpolation':{'0':'Spline','1':'Linear','2':'Step'},'behavior':{'0':'Const','1':'Repeat','2':'Add'},'axisConnect':{'0':'Independent','1':'X drives Y/Z','2':'X drivesY','3':'X drivesZ','4':'Y drivesX/Z','5':'Y drivesX','6':'Y drivesZ','7':'Z drivesX/Y','8':'Z drivesX','9':'Z drivesY'},'splineEvaluatorReference':'VFXEditor AvfxCurveEvaluator; segment ending key decides interpolation, quantizedweights1/15.'},'effects':effects,'tmb':timelines,'coverage':'Original data conversion only. No whole effect or skill is marked runtime-verified.'}
 (cache/'runtime-contract.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2),encoding='utf-8');print('effects',len(effects),'TMBs',len(timelines))
 for native,effect in effects.items():
  if 'mgc_fire1t0t' in native:
   print('FIRE HIT emitteritems',[(i,e['particleItems']) for i,e in enumerate(effect['emitters'])]);print('FIRE HIT particles',[(i,p['typeName'],p['drawModeName'],p['life'],p['textures']['TC1']) for i,p in enumerate(effect['particles'])])

if __name__=='__main__':main()
