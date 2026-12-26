"""Exercise estate authorization and RunService.ShopBuy in one isolated synthetic purchase."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import shutil
import subprocess
import sys
from catalog import HERE,ROOT,build,save
H=HERE.parent

def call(cwd,*args,env=None):
    p=subprocess.run(list(map(str,args)),cwd=cwd,env=env,capture_output=True)
    if p.returncode:raise RuntimeError((p.stdout+p.stderr).decode('utf8','replace')[-2200:])
    return p.stdout.decode('utf8').strip()

def patch():
    lines=[]
    for name,dest in [('StaffShop.cs','StaffShop.cs'),('estate_context.py','staff_context.py')]:
        source=(HERE/name).read_text(encoding='utf8').splitlines()
        lines.extend([f'diff --git a/{dest} b/{dest}','new file mode 100644','--- /dev/null','+++ b/'+dest,f'@@ -0,0 +1,{len(source)} @@',*['+'+s for s in source]])
    pp=HERE/'staff-shops.patch';pp.write_bytes(('\n'.join(lines)+'\n').encode());return pp

def main():
    allow=build();pp=patch()
    base=call(ROOT,'git','-c','safe.directory='+ROOT.as_posix(),'rev-parse','origin/main')
    candidate=next(r for r in allow['paths'] if r['base']==1008837 and r['shop']==262461)
    line=next(l for l in allow['shops']['262461'] if l['sub']==0)
    assert (line['item'],line['price'],line['stateRequired'])==(5380,2,100)
    with TemporaryDirectory(dir=HERE) as tmp:
        tree=Path(tmp)/'private'
        call(ROOT,'git','-c','safe.directory='+ROOT.as_posix(),'clone','--quiet','--shared','--no-checkout',ROOT,tree)
        call(tree,'git','sparse-checkout','set','--no-cone','/src/','/data/jobs/','/data/original-client/items/','/data/original-client/charamake-tc.json','/data/original-client/quests/playable.json')
        call(tree,'git','checkout','--detach','--quiet',base)
        for f in [H/'rules.patch',H/'estate-services/estate-services.patch',H/'storage-evidence/storage-rule.patch',H/'lottery/lottery.patch',H/'combined-estate/combined.patch',pp]:
            for flags in (['--check'],[]):call(tree,'git','apply',*flags,f)
        sys.path.insert(0,str(tree))
        from combined_estate import EstateWorld
        from estate_lottery import Lottery
        from staff_context import verify_context,Interaction
        actor='character';plot=(1,0,1);staff=candidate['base'];slot=1;instance=1001
        wallets={actor:500}
        w=EstateWorld(Lottery({},wallets,1000,{plot},True),{plot:'small'},{plot:'direct'},wallets,{},lambda *a:False,{},lambda *a:False,lambda *a:False,True)
        w.direct(actor,plot,100,True,{plot[1:]})
        w.travel(actor,plot,'yard');w.travel(actor,plot,'inside')
        it=Interaction(actor,plot,'inside',slot,instance,staff,True)
        def action(a=actor,place=plot,s=slot,i=instance,base=staff,observed=it):
            return verify_context(w,a,place,s,i,base,lambda a:observed)
        failed=[]
        def reject(label,fn):
            try:fn()
            except ValueError:failed.append(label);return
            raise AssertionError(label)
        reject('no assigned employee',lambda:action())
        # Existing housing service stores the trusted slot assignment, separate from this player's retainer.
        with w.lottery.lock,w._at(actor,plot,'staff-shop') as e:
            w.service.assign_attendant(e.owner,plot,slot,{slot},staff,set(map(int,allow['sellers'])),True)
        assert action()==it
        for title,kwargs in [('wrong actor',{'a':'other'}),('other house',{'place':(2,0,1)}),('wrong staff',{'base':1}),('wrong slot',{'s':2}),('stale spawn',{'i':1002}),('not in range',{'observed':Interaction(actor,plot,'inside',slot,instance,staff,False)})]:
            reject(title,lambda:action(**kwargs))
        w.travel(actor,plot,'yard');reject('outside room',lambda:action());w.travel(actor,plot,'inside');assert action()==it
        # This authority is a fixture. The project currently supplies no live proof of these three native flags.
        offer=dict(Owner='owner',Actor=actor,RequestId='native-wood-1',Estate=','.join(map(str,plot)),Slot=slot,Base=staff,
                   Route=candidate['routeId'],Shop=candidate['shop'],Index=line['index'],Sub=line['sub'],Item=line['item'],Price=line['price'],
                   Quantity=2,StateRequired=100,StaffInteractionValid=True,ExactHandlerConditionsConfirmed=True,
                   ShopFlagConfirmed=True,NativeLineStateConfirmed=True,UnlimitedSupplyConfirmed=True)
        (tree/'offer.json').write_text(json.dumps(offer),encoding='utf8')
        shutil.copyfile(HERE/'allowed.json',tree/'allowed.json')
        project=tree/'replay';project.mkdir();(tree/'fixture').mkdir()
        shutil.copyfile(tree/'StaffShop.cs',project/'StaffShop.cs');shutil.copyfile(HERE/'Check.cs',project/'Program.cs')
        proj=project/'Test.csproj';proj.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>')
        cfg=project/'offline.config';cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        sdk=ROOT/'work/engine_route/dotnet/dotnet.exe';env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=tmp,NUGET_PACKAGES=str(project/'packages'),DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',MSBUILDDISABLENODEREUSE='1')
        call(tree,sdk,'restore',proj,'--configfile',cfg,'--disable-build-servers','-p:NuGetAudit=false',env=env)
        call(tree,sdk,'run','--project',proj,'--no-restore','--disable-build-servers','-p:UseSharedCompilation=false','--',tree,env=env)
        save('verified.json',dict(base=base,staticTradePermissions=0,hostProofForReplay='synthetic-only',contextRejections=failed,selectedRoute=candidate,
                                 selectedLine=line,formalShopBuy=json.loads((tree/'result.json').read_bytes())))
if __name__=='__main__':main()
