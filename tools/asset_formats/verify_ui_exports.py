"""Validate bounded UI export completeness and lossless PNG container integrity."""
from pathlib import Path
import argparse,json,struct,zlib,hashlib

def inspect(path):
 data=path.read_bytes()
 if data[:8]!=b'\x89PNG\r\n\x1a\n':raise ValueError('PNG signature')
 offset=8;chunks=[];compressed=b'';width=height=0
 while offset<len(data):
  length=struct.unpack_from('>I',data,offset)[0];kind=data[offset+4:offset+8];payload=data[offset+8:offset+8+length];crc=struct.unpack_from('>I',data,offset+8+length)[0]
  if zlib.crc32(kind+payload)&0xffffffff!=crc:raise ValueError('PNG CRC '+str(path))
  if kind==b'IHDR':
   width,height,depth,color=struct.unpack_from('>IIBB',payload)
   if (depth,color)!=(8,6):raise ValueError('Expected native8bit RGBA')
  if kind==b'IDAT':compressed+=payload
  chunks.append(kind.decode());offset+=12+length
 raw=zlib.decompress(compressed)
 if len(raw)!=(width*4+1)*height:raise ValueError('Unexpected pixel size')
 if 'sRGB' not in chunks:raise ValueError('Missing sRGB declaration')
 return {'path':str(path),'width':width,'height':height,'sha256':hashlib.sha256(data).hexdigest(),'chunks':chunks}

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('icons',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
 bindings=json.loads((a.icons/'ability-icons.json').read_text(encoding='utf-8'));exports=json.loads((a.icons/'texture-export.json').read_text(encoding='utf-8'));reports={}
 for binding in bindings.values():
  path=Path(binding['path'])
  if str(path) not in reports:reports[str(path)]=inspect(path)
 if any('error' in row for row in exports):raise ValueError('Missing source texture')
 report={'abilities':len(bindings),'uniquePngs':len(reports),'borrowedOriginalIcons':sum(x['bindingKind'].startswith('borrowed') for x in bindings.values()),'allBindingsExist':True,'allPngCrcAndRgbaAndSrgbChecksPassed':True,'images':list(reports.values()),'scope':'Export integrity and exact source identity mapping; client card rendering requires separate actual interaction.'}
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in report.items() if k!='images'}))
