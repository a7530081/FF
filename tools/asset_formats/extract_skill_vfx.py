"""Targeted native skill VFX extraction from the existing audit/catalog.

This is a source dependency manifest, not a replacement effect renderer.
"""
from pathlib import Path
import argparse,hashlib,json,re,sys
from native_vfx import tmb

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project',type=Path,required=True);a=p.parse_args();project=a.project.resolve();sys.path.insert(0,str(project/'tools'))
 import asset_catalog as ac
 cfg=ac.configuration();audit=json.loads((project/'data/jobs/blackmage-source-audit.json').read_text(encoding='utf-8-sig'));catalog=json.loads((project/'data/jobs/blackmage-v31.json').read_text(encoding='utf-8-sig'))
 actions={x['sourceActionId']:x for x in audit['actions']};cache=project/'state/conversion-cache/vfx';raw=cache/'native';raw.mkdir(parents=True,exist_ok=True)
 def paths(value):
  if isinstance(value,dict):
   if value.get('nativePath','').endswith(('.tmb','.avfx')):yield value['nativePath']
   for item in value.values():yield from paths(item)
  elif isinstance(value,list):
   for item in value:yield from paths(item)
 mapping={}
 for ability in catalog['abilities']:
  if not ability['sourceActionIds']:continue
  rows=[actions[x] for x in ability['sourceActionIds'] if x in actions]
  mapping[ability['id']]={'sourceActionIds':ability['sourceActionIds'],'sourceActions':[{'id':x['sourceActionId'],'name':x['nameTc'],'dependencies':x['dependencies']} for x in rows],'nativePaths':sorted(set(path for row in rows for path in paths(row['dependencies']))),'playbackVerified':False}
 (cache/'ability-vfx.json').write_text(json.dumps(mapping,ensure_ascii=False,indent=2),encoding='utf-8')
 selected=[actions[i] for i in [141,142,144]];queue=sorted(set(path for row in selected for path in paths(row['dependencies'])));manifest_path=cache/'source-manifest.json';extracted=json.loads(manifest_path.read_text(encoding='utf-8'))['files'] if manifest_path.exists() else {};errors=[]
 for native,item in list(extracted.items()):
  if native.endswith('.tmb'):
   for entry in tmb(Path(item['path']).read_bytes())['entries']:
    if entry['tag']=='C002' and entry.get('path'):
     dependency=entry['path'] if entry['path'].endswith('.tmb') else entry['path']+'.tmb'
     queue.append(dependency)
     if dependency not in item['references']:item['references'].append(dependency)
 with ac.connect(cfg['catalog']) as db:
  while queue:
   path=queue.pop(0)
   if path in extracted:continue
   matches=ac.search(db,path,3,None)
   if len(matches)!=1:errors.append({'path':path,'matches':len(matches)});continue
   source=ac.materialize(db,matches[0]['id'],Path(cfg['cache']));data=Path(source['output']).read_bytes();local=raw/(hashlib.sha256(path.encode()).hexdigest()[:12]+'-'+Path(path).name);local.write_bytes(data)
   references=sorted(set(x.decode('ascii') for x in re.findall(rb'(?:vfx|chara|sound)/[A-Za-z0-9_./-]+\.(?:avfx|atex|tex|tmb|scd)',data)))
   if path.endswith('.tmb'):
    references+= [entry['path'] if entry['path'].endswith('.tmb') else entry['path']+'.tmb' for entry in tmb(data)['entries'] if entry['tag']=='C002' and entry.get('path')]
   extracted[path]={'nativePath':path,'catalogAssetId':matches[0]['id'],'path':str(local),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'references':references}
   queue.extend(x for x in references if x.endswith(('.avfx','.atex','.tex','.tmb')) and x not in extracted)
   print(path,len(data),len(references),flush=True)
 (cache/'source-manifest.json').write_text(json.dumps({'selectedActionIds':[141,142,144],'files':extracted,'errors':errors,'scope':'Original source extraction and declared dependency paths only. Full per-effect evaluation and rendering not yet accepted.'},ensure_ascii=False,indent=2),encoding='utf-8')
 print('files',len(extracted),'errors',len(errors),'abilities',len(mapping))

if __name__=='__main__':main()
