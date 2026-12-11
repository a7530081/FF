"""Targeted installed VFX shader extraction; no full asset scan.

The apricot shader filenames are exact strings in the installed DX11 client.
"""
from pathlib import Path
import argparse,json,hashlib,sys

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('project',type=Path);a=p.parse_args();project=a.project.resolve();sys.path.insert(0,str(project/'tools'));import asset_catalog as ac
 cfg=ac.configuration();out=project/'state/conversion-cache/vfx/shaders';out.mkdir(exist_ok=True);records=[]
 with ac.connect(cfg['catalog']) as db:
  for name in ['apricot_shape','apricot_model','apricot_powder','apricot_lightmodel']:
   native='shader/sm5/shpk/'+name+'.shpk';matches=ac.search(db,native,3,None)
   if len(matches)!=1:records.append({'nativePath':native,'error':'Nonunique or missing','matches':len(matches)});continue
   item=ac.materialize(db,matches[0]['id'],Path(cfg['cache']));data=Path(item['output']).read_bytes();output=out/(name+'.shpk');output.write_bytes(data)
   records.append({'nativePath':native,'catalogAssetId':matches[0]['id'],'path':str(output),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()});print(native,len(data),flush=True)
 (out/'sources.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
