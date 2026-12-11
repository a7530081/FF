"""Turn a native TERA plate table into a scene manifest.

Layout and plate-position rule follow Lumina Data/Files/TeraFile.cs (WTFPLv2).
Plate MDL coordinates and original scene parity still require rendered checks.
"""
from pathlib import Path
import argparse,hashlib,json,struct

def parse(data,source):
 if len(data)<52:raise ValueError('Truncated TERA header')
 version,count,size,clip,unknown=struct.unpack_from('<IIIff',data)
 if len(data)!=52+count*4 or size<=0:raise ValueError('TERA plate table size mismatch')
 instances=[]
 for index in range(count):
  x,z=struct.unpack_from('<hh',data,52+index*4)
  dx,dz=size*(x+.5),size*(z+.5)
  instances.append({'id':f'{source}/plate/{index}','modelPath':source.rsplit('/',1)[0]+f'/{index:04d}.mdl','layer':'native_terrain','visible':True,'matrix':[1,0,0,0,0,1,0,0,0,0,1,0,dx,0,dz,1],'grid':[x,z]})
 return {'sourcePath':source,'version':version,'plateCount':count,'plateSize':size,'clipDistance':clip,'transformConvention':'Lumina TeraFile.GetPlatePosition: translation plateSize*(grid+.5). Matrix is row-vector; direct translation-only native plate placement.','sources':{source:{'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}},'instances':instances,'limitations':['Original scene comparison, collision, shader parity and terrain streaming acceptance remain pending.']}

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('source_path');p.add_argument('output',type=Path);a=p.parse_args()
 a.output.write_text(json.dumps(parse(a.input.read_bytes(),a.source_path),indent=2),encoding='utf-8')
