"""Regenerate and compare the four offline combat goldens in a prepared private clone."""
from pathlib import Path
from hashlib import sha256
import json,os,re,subprocess,sys

layer=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve()
if not root.is_relative_to(layer) or not (root/'.git').is_dir():raise ValueError('private checkout required')
out=root/'verify'
sdk=layer.parents[3]/'work/engine_route/dotnet/dotnet.exe'
# layer is work/codex/arr-base/<layer>; parents[3] is the project root.
env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(out/'cli'),NUGET_PACKAGES=str(out/'nuget'),DOTNET_NOLOGO='1',DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',MSBUILDDISABLENODEREUSE='1')
def run(*args):
 return subprocess.check_output(list(map(str,args)),cwd=root,env=env,stderr=subprocess.STDOUT).decode('utf8',errors='replace')
art=out/'build'
run(sdk,'build',root/'tests/Reimagined.JobSim/Reimagined.JobSim.csproj','--configfile',out/'NuGet.Config','--artifacts-path',art,'-c','Release','-m:1','--disable-build-servers','-p:UseSharedCompilation=false')
jobs=root/'evidence/jobs';jobs.mkdir(parents=True,exist_ok=True)
paths={'golden':art/'golden.txt','rotation':jobs/'rotation-golden-thm-blm.txt','roles':jobs/'rotation-golden-roles.txt','starters':jobs/'rotation-golden-starters.txt'}
counts={'golden':736,'rotation':12,'roles':26,'starters':27}
actual={}
for mode,n in counts.items():
 path=paths[mode]
 raw=run(sdk,art/'bin/Reimagined.JobSim/release/Reimagined.JobSim.dll',mode,root,*([path] if mode=='golden' else []))
 if not re.search(rf'\b{n} scenarios\b',raw):raise ValueError(raw)
 actual[mode]=dict(sha256=sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size)
ref=json.loads((layer.parent/'11-instance-duty/gold-results.json').read_bytes())['measured']
assert actual==ref
(layer/'gold-results.json').write_text(json.dumps(dict(base=json.loads((out/'stack.json').read_bytes())['base'],scenarios=counts,measured=actual,identical=True),indent=2)+'\n',encoding='utf8')
print('four goldens match')

