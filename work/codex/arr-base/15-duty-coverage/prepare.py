"""Rebuild the entire prerequisite patch stack from a pinned main commit before applying B3."""
import argparse,hashlib,importlib.util,json,re,shutil,subprocess,sys
from pathlib import Path

here=Path(__file__).resolve().parent
arr=here.parent
root=here.parents[3]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--base',required=True)
parser.add_argument('--label',required=True)
args=parser.parse_args()
if not re.fullmatch(r'[a-z0-9-]+',args.label) or not re.fullmatch(r'[0-9a-f]{7,40}',args.base):
    parser.error('use a fresh simple label and hexadecimal commit')
dest=here/('local-'+args.label)
if dest.exists():parser.error('use a fresh clone label')
loader=importlib.util.spec_from_file_location('arr_replay',arr/'07-quest-battle/entry-supplement/prepare.py')
replay=importlib.util.module_from_spec(loader);loader.loader.exec_module(replay)
git=replay.git
base=git(root,'rev-parse',args.base+'^{commit}').decode().strip()
patches=[arr/item for item in replay.STACK]+[arr/'07-quest-battle/entry-supplement/07c-entry-supplement.patch',arr/'07-quest-battle/entry-supplement/catalog-sync/07d-e25d-prompts.patch',arr/'quest-battle-coverage/07e-battle-results.patch']
paths={p:replay.paths(p) for p in patches}
git(root,'clone','--local','--shared','--no-checkout','--no-tags',root,dest)
git(dest,'config','core.autocrlf','true')
sparse={'/'+n for names in paths.values() for n in names}
sparse.update(('/data/','/src/','/config/','/tests/','/tools/','/docs/MASTER-SPEC-V3.1.md','/work/e25d/tools/','/work/lane-duty/tools/','/work/original-client-run/','/work/e15/premerge-scenes/'))
git(dest,'sparse-checkout','set','--no-cone','--stdin',stdin=('\n'.join(sorted(sparse))+'\n').encode())
git(dest,'checkout','--detach',base)
for patch in patches:
    replay.apply(dest,patch,paths[patch])
    git(dest,'add','--',*paths[patch])
subprocess.run([sys.executable,'-B',str(here/'apply-15.py'),'--root',str(dest)],check=True)
for f in list(replay.FIXTURES)+['work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/stats_questionable_combat_targets_community.jsonl.gz','state/conversion-cache/territories/f1r1/collision/collision.rcol','state/conversion-cache/territories/f1r1/scene/markers.json']:
    (dest/f).parent.mkdir(parents=True,exist_ok=True)
    if not (dest/f).exists():shutil.copyfile(root/f,dest/f)
shutil.copytree(here/'field-check',dest/'field-check')
(dest/'verify').mkdir(exist_ok=True)
(dest/'verify/NuGet.Config').write_text('<configuration><packageSources><clear /></packageSources></configuration>',encoding='utf8')
report={'base':base,'stack':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in patches+[here/'15-duty-coverage.patch']},'prerequisites':len(patches)}
(dest/'verify/stack.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
print(base,len(patches))
