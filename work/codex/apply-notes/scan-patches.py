from pathlib import Path
import subprocess,json,hashlib
O=Path(__file__).resolve().parent;R=O.parents[2];G=['git','-c','safe.directory='+R.as_posix(),'-C',str(R)];pub=subprocess.check_output(G+['rev-parse','925374a']).decode().strip()
paths=[p for p in subprocess.check_output(G+['ls-tree','-r','--name-only',pub,'work/codex']).decode().splitlines() if p.endswith('.patch')]
base_for={'data-inventory':'f5eac3c2147dd779f599f3f1d350df52636ef364','data-upload':'7f70045827a0356e23cd5cc714eaee4d352e5cd3','event-enemy':'d48e4a4cc28496eaeaa4398f05a7e4f5b1c17961','kill-binding':'a55dd3f59114adab7bce6e92b7b5fc5f2add43f7','pack11':'a55dd3f59114adab7bce6e92b7b5fc5f2add43f7','paths':'a55dd3f59114adab7bce6e92b7b5fc5f2add43f7','takeover':subprocess.check_output(G+['rev-parse','2311627']).decode().strip()}
def eol(b):
 return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'crlf':b.count(b'\r\n'),'bare_lf':b.count(b'\n')-b.count(b'\r\n'),'bare_cr':b.count(b'\r')-b.count(b'\r\n'),'utf8_bom':b.startswith(b'\xef\xbb\xbf')}
items=[]
for path in paths:
 b=subprocess.check_output(G+['show',pub+':'+path]);targets=[]
 for line in b.decode('utf-8-sig').splitlines():
  if line.startswith('+++ b/'):targets.append(line[6:])
 base=base_for[path.split('/')[2]];files=[]
 for target in targets:
  c=subprocess.run(G+['show',base+':'+target],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
  files.append({'path':target,'new':c.returncode!=0,**(eol(c.stdout) if c.returncode==0 else {})})
 prereq=[]
 if '/takeover/' in path:
  n=int(Path(path).name[:2]);prereq=[p for p in paths if '/takeover/' in p and int(Path(p).name[:2])<n]
 if path.endswith('/local-quest-data.patch'):prereq=['work/codex/paths/relocatable-paths.patch']
 out=O/'canonical'/path;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(b)
 items.append({'patch':path,'publication_commit':pub,'base':base,'canonical':eol(b),'prerequisites':prereq,'draft':path.endswith('04-event-enemy-capability.patch') or path.endswith('effect-result-draft.patch'),'files':files,'crlf_index_targets':[x['path'] for x in files if x.get('crlf')],'requires_a1_bom_fix':path.endswith('/relocatable-paths.patch') or path.endswith('/local-quest-data.patch')})
manifest={'tier':'MEASURED-static Git blobs only','publication_commit':pub,'patches':items,'counts':{'patches':len(items),'patches_touching_crlf_index':sum(bool(x['crlf_index_targets']) for x in items),'existing_paths':sum(sum(not f['new'] for f in x['files']) for x in items)}};(O/'eol-inventory.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8');print('counts',manifest['counts'])
for x in items:print(Path(x['patch']).parent.name,Path(x['patch']).name,'indexCRLF',x['crlf_index_targets'])
