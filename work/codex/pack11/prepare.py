from pathlib import Path
import subprocess,json
O=Path(__file__).resolve().parent;R=O.parents[2];G=['git','-c','safe.directory='+R.as_posix(),'-C',str(R)];base='a55dd3f59114adab7bce6e92b7b5fc5f2add43f7';files=subprocess.check_output(G+['ls-tree','-r','--name-only',base]).decode().splitlines();selected=[]
for f in files:
 if (f.startswith('src/') and f.endswith(('.cs','.csproj'))) or f.startswith('data/jobs/') or f.startswith('tests/Reimagined.JobSim/') or (f.startswith('work/original-client-run/') and f.count('/')==2 and f.endswith('.py')) or f in ['Directory.Build.props','Directory.Build.targets','global.json','docs/MASTER-SPEC-V3.1.md','data/original-client/gauge-wire.json']:
  selected.append(f)
# One structured git archive read, no game/state or reference extraction. Archive is unpacked in memory only into Codex.
import io,tarfile
raw=subprocess.check_output(G+['archive','--format=tar',base,'--',*selected]);tar=tarfile.open(fileobj=io.BytesIO(raw))
for info in tar:
 if not info.isfile():continue
 rel=Path(info.name);assert not rel.is_absolute() and '..' not in rel.parts
 dst=O/'proposed'/rel;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(tar.extractfile(info).read())
(O/'base.json').write_text(json.dumps({'base':base,'files':len(selected),'scope':'tracked own code/data only, all extracted below work/codex/pack11/proposed','archive_bytes':len(raw)},indent=2),encoding='utf-8');print('snapshot',base,len(selected),len(raw))
