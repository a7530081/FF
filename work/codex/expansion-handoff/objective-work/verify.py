"""Use real QuestProgress packing and the existing verified display module as independent oracles."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
PRIOR=HERE.parent/'objective-display'
def read(p):return json.loads(p.read_bytes())
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(cwd,*args,env=None):
    p=subprocess.run(list(map(str,args)),cwd=cwd,env=env,capture_output=True)
    if p.returncode:raise RuntimeError((p.stdout+p.stderr).decode('utf8','replace')[-2600:])
    return p.stdout.decode('utf8').strip()

def native():
    source=read(PRIOR/'verified.json')['sources']['70058']
    raw=ROOT.parent/'nj4h96'/source['raw']
    assert hashfile(raw)==source['sha256']
    sys.path.insert(0,str(ROOT/'tools/story'))
    from luab_decode import decode_ins,iter_protos,parse
    fn=next(f for f in iter_protos(parse(raw.read_bytes())) if f.path==source['function'])
    ops=list(map(decode_ins,fn.code))
    assert fn.consts[ops[5][3]-256]=='SEQ_0' and ops[6:10]==[('EQ',0,4,5),('JMP',0,2,0),('LOADBOOL',5,0,0),('RETURN',5,2,0)]
    out=[]
    for i in (5,6,7):
        pc=source['pcs'][str(i)]
        assert ops[pc][0]=='EQ' and fn.consts[ops[pc][3]-256]==i
        if i<7:
            get=ops[pc+2]
            assert get[:3]==('SELF',5,1)
            nm=fn.consts[get[3]-256]
            compare=ops[pc+5]
            assert compare[0]=='LE' and fn.consts[compare[2]-256]==1
            assert nm==('GetQuestUI8AH' if i==5 else 'GetQuestUI8AL')
        else:
            assert ops[pc+2:pc+4]==[('LOADBOOL',5,0,0),('RETURN',5,2,0)]
            nm='constant-false'
        out.append(dict(index=i,pc=pc,operation=nm))
    return dict(quest=70058,sha256=source['sha256'],proto=fn.path,guardPc=5,objectives=out)

def main():
    proof=native()
    base=run(ROOT,'git','-c','safe.directory='+ROOT.as_posix(),'rev-parse','origin/main')
    target='src/Reimagined.Runs/QuestWorkSnapshot.cs'
    lines=(HERE/'QuestWorkSnapshot.cs').read_text(encoding='utf8').splitlines()
    patch=HERE/'snapshot.patch'
    patch.write_bytes(('\n'.join([f'diff --git a/{target} b/{target}','new file mode 100644','--- /dev/null','+++ b/'+target,f'@@ -0,0 +1,{len(lines)} @@',*['+'+s for s in lines]])+'\n').encode())
    with TemporaryDirectory(dir=HERE) as tmp:
        copy=Path(tmp)/'private'
        run(ROOT,'git','-c','safe.directory='+ROOT.as_posix(),'clone','--quiet','--shared','--no-checkout',ROOT,copy)
        run(copy,'git','sparse-checkout','set','--no-cone','/src/')
        run(copy,'git','checkout','--quiet','--detach',base)
        for p in [PRIOR/'objectives.patch',patch]:
            for f in (['--check','--index'],['--index']):run(copy,'git','apply',*f,p)
        folder=copy/'tools/quest-objective-display'
        spec=importlib.util.spec_from_file_location('existing_rule',folder/'objective_checks.py')
        rule=importlib.util.module_from_spec(spec);spec.loader.exec_module(rule)
        table=read(folder/'checks.json')
        arms=sum(len(v) for v in table.values());assert arms==4909 and len(table)==1214
        with (copy/'oracle.jsonl').open('w',encoding='utf8') as output:
            for key,checks in table.items():
                for idx in checks:
                    for packed in [0,1,16,0x31,0xf0,0x0f,0xff]:
                        q,i=int(key),int(idx)
                        state={'AL':packed&15,'AH':packed>>4}
                        a=rule.checked(q,6,i,state,seq_zero=6,enabled=True)
                        b=rule.checked(q,6,i,state,seq_zero=7,enabled=True)
                        assert type(a) is bool and type(b) is bool
                        output.write(json.dumps([q,i,packed,int(a),int(b)])+'\n')
        test=copy/'probe';test.mkdir()
        shutil.copyfile(HERE/'Check.cs',test/'Program.cs')
        proj=test/'Test.csproj';proj.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><Nullable>enable</Nullable><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>')
        cfg=test/'offline.config';cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        sdk=ROOT/'work/engine_route/dotnet/dotnet.exe'
        env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=tmp,NUGET_PACKAGES=str(test/'packages'),DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',MSBUILDDISABLENODEREUSE='1')
        run(copy,sdk,'restore',proj,'--configfile',cfg,'--disable-build-servers','-p:NuGetAudit=false',env=env)
        run(copy,sdk,'run','--project',proj,'--no-restore','--disable-build-servers','-p:UseSharedCompilation=false','--',copy,env=env)
        checked=read(copy/'result.json')
        assert checked['comparedToOriginal']==4909*7*3
        result=dict(base=base,existingDisplayPatchSHA256=hashfile(PRIOR/'objectives.patch'),questProgressSourceSHA256=hashfile(copy/'src/Reimagined.Runs/ClientQuests.cs'),quests=len(table),arms=arms,native=proof,replay=checked)
        (HERE/'verified.json').write_text(json.dumps(result,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
        print(base,checked)
if __name__=='__main__':main()
