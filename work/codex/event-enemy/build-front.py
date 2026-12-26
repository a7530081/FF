from pathlib import Path
import os,subprocess,json
O=Path('work/codex/event-enemy').resolve(); R=O.parents[2]; W=O/'wt'
p=W/'src/Reimagined.Runs/ClientQuests.cs'
s=p.read_text(encoding='utf-8');s=s.replace('!id.TryGetInt32(out var level)', 'id.ValueKind != JsonValueKind.Number || !id.TryGetInt32(out var level)').replace('!t.TryGetInt32(out var kind)', 't.ValueKind != JsonValueKind.Number || !t.TryGetInt32(out var kind)').replace('!terr.TryGetInt32(out var territory)', 'terr.ValueKind != JsonValueKind.Number || !terr.TryGetInt32(out var territory)');p.write_text(s,encoding='utf-8')
env=os.environ.copy(); env.update(DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(O/'dotnet-home'),NUGET_PACKAGES=str(R/'work/engine_route/nuget'),DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',MSBUILDDISABLENODEREUSE='1')
cmd=[str(R/'work/engine_route/dotnet/dotnet.exe'),'build',str(W/'src/Reimagined.OriginalFront/Reimagined.OriginalFront.csproj'),'--configfile',str(O/'NuGet.Config'),'--artifacts-path',str(O/'out/front-compile'),'-c','Release','-m:1','--disable-build-servers','-p:UseSharedCompilation=false']
p=subprocess.run(cmd,cwd=W,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(O/'front-build.local.log').write_bytes(p.stdout);print('front build',p.returncode);print(p.stdout.decode(errors='replace')[-2400:])
