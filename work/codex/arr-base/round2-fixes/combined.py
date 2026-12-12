"""Check the full revised delivery by applying listed patches only in a local archive."""
import sys,io,zipfile,tempfile,json,re
from pathlib import Path
from verify import F,W,ROOT,run,apply,sha,obj,read
if not __debug__:raise RuntimeError('assertions required')
def main():
    manifest=obj(F/'verified.json')['revised']
    src=run(ROOT,'git','rev-parse','HEAD').decode().strip()
    paths=['src/Reimagined.Runs','data/original-client/duties','data/original-client/quests/playable.json',
           'data/original-client/quests/definitions-e25d.json','data/original-client/spawns/encounters/1040.json',
           'data/original-client/spawns/encounters/1041.json']
    patches=[(W/p['path'],p['sha256']) for p in manifest['patches']]
    assert len(patches)==25
    patches.append((F/'offline-tests.patch',manifest['testSha']))
    for name in ('jobs/starter.patch','jobs/advance/advance.patch','stations/66039.patch','stations/65856.patch'):
        p=F/name
        patches.append((p,sha(p)))
    with tempfile.TemporaryDirectory(dir=F) as tmp:
        tree=Path(tmp)
        with zipfile.ZipFile(io.BytesIO(run(ROOT,'git','archive','--format=zip',src,*paths))) as z:z.extractall(tree)
        protected={p:sha(tree/p) for p in [*manifest['protected'],'data/original-client/quests/playable.json']}
        installed=[]
        for patch,digest in patches:
            assert sha(patch)==digest,patch.name
            assert not re.search(r'[A-Za-z]:[\\/]',read(patch)),patch.name
            targets=[x[6:] for x in read(patch).splitlines() if x.startswith("+++ b/")]
            assert targets and not set(targets)&set(protected)
            apply(tree,patch)
            installed.append(dict(path=patch.relative_to(W).as_posix(),sha256=digest))
        defs=tree/'data/original-client/quests'
        live={x['questId'] for x in obj(defs/'playable.json')['quests']}
        hw={x['questId'] for x in obj(defs/'proposals/hw-300-definitions.json')['quests']}
        assert len(hw)==94 and not live&hw
        for n in (66039,65856):
            station=obj(defs/f'proposals/station-{n}.json')
            assert station['registered'] is False and station['enabled'] is False
        sdk=ROOT/'work/engine_route/dotnet/dotnet.exe'
        result=json.loads(run(tree,sys.executable,'-B','-X','utf8',tree/'tests/ArrRound2/check.py',sdk))
        assert result==manifest["checks"]
        assert all(sha(tree/k)==v for k,v in protected.items())
        report=dict(base=src,live=False,registered=False,patches=installed,checks=result,protected=protected)
        (F/'combined.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
        print(len(installed),result)
if __name__=='__main__':main()
