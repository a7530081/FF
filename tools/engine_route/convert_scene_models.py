"""Convert a bounded selection of existing native scene model references.

No source scans or writes. Successful caches are reused. The model lookup keeps
the original instance transforms and visibility flags in the source manifest;
selection does not imply layer/festival/streaming semantics have been accepted.
"""
from pathlib import Path
import argparse,hashlib,json,subprocess,time

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('manifest',type=Path);p.add_argument('--cache',type=Path,required=True)
 p.add_argument('--dotnet',type=Path,required=True);p.add_argument('--bridge',type=Path,required=True)
 p.add_argument('--sqpack',type=Path,required=True);p.add_argument('--limit',type=int,default=12)
 p.add_argument('--contains',default='');p.add_argument('--timeout',type=int,default=120)
 a=p.parse_args();source=json.loads(a.manifest.read_text(encoding='utf-8-sig'))
 lookup_path=a.cache/'model-lookup.json';a.cache.mkdir(parents=True,exist_ok=True)
 lookup=json.loads(lookup_path.read_text(encoding='utf-8')) if lookup_path.exists() else {}
 paths=sorted({x['modelPath'] for x in source['instances'] if x.get('modelPath') and a.contains in x['modelPath']})
 attempts=[];count=0
 for native in paths:
  directory=(a.cache/hashlib.sha256(native.encode()).hexdigest()[:16]).resolve()
  model=directory/'model.gltf';evidence=directory/'evidence.json'
  if model.exists() and evidence.exists():
   lookup[native]={'model':str(model),'evidence':str(evidence),'status':'converted'};continue
  if count>=a.limit:continue
  count+=1;start=time.time()
  command=[str(a.dotnet.resolve()),str(a.bridge.resolve()),str(a.sqpack.resolve()),native,str(directory)]
  try:
   r=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=a.timeout,creationflags=subprocess.CREATE_NO_WINDOW)
   item={'nativePath':native,'code':r.returncode,'seconds':round(time.time()-start,3),'stdout':r.stdout,'stderr':r.stderr}
   status='converted' if r.returncode==0 and model.exists() and evidence.exists() else 'failed'
  except subprocess.TimeoutExpired:item={'nativePath':native,'error':'timeout'};status='failed'
  attempts.append(item);lookup[native]={'model':str(model),'evidence':str(evidence),'status':status}
  lookup_path.write_text(json.dumps(lookup,indent=2),encoding='utf-8')
  print(status,native,flush=True)
 lookup_path.write_text(json.dumps(lookup,indent=2),encoding='utf-8')
 report={'manifest':str(a.manifest.resolve()),'manifest_sha256':hashlib.sha256(a.manifest.read_bytes()).hexdigest(),'unique_models':len(paths),'limit':a.limit,'attempts':attempts,'converted':sum(x['status']=='converted' for x in lookup.values()),'lookup':str(lookup_path.resolve()),'scope':'Native geometry and texture conversion only; transforms/visibility/collision/lighting require actual scene verification.'}
 (a.cache/'batch-report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
 print(json.dumps({k:v for k,v in report.items() if k!='attempts'}))

if __name__=='__main__':main()
