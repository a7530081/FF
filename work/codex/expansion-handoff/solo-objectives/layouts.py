"""Targeted native plan layer reads by BG. Keep evidence rows; never export game archives."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import os
import subprocess

def base_id(native):
    while isinstance(native,dict):
        if isinstance(native.get('BaseId'),int):return native['BaseId']
        native=native.get('ParentData')
    return None

def audit(root,here,instances,exit_ids):
    binary=root/'tools/scene_bridge/bin/Release/net10.0/SceneBridge.dll'
    sdk=root/'work/engine_route/dotnet10/dotnet.exe'
    game=root.parent/'FINAL FANTASY XIV TC/game/sqpack'
    by_bg={}
    for r in instances:
        by_bg.setdefault(r['bg'],[]).append(r)
    with TemporaryDirectory(dir=here) as td:
        temp=Path(td);out=temp/'plan.json'
        env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=td,DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1')
        for bg,records in by_bg.items():
            bases={a['base'] for r in records for a in r['nameAndBaseCandidates']}
            bases.update(r['nativeBoss']['id'] for r in records if r['nativeBoss'])
            docs=[]
            for kind in ('planmap','planevent','planlive'):
                path='bg/'+bg.rsplit('/',1)[0]+'/'+kind+'.lgb'
                proc=subprocess.run([sdk,binary,game,path,out,'--full-markers'],cwd=temp,env=env,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
                if proc.returncode not in (0,3,4):raise RuntimeError((path,proc.returncode,proc.stderr[-450:]))
                data=json.loads(out.read_bytes())
                row={'path':path,'exitCode':proc.returncode,'exitRanges':[],'exitObjects':[],'candidateActorPlacements':[]}
                for m in data.get('markers',[]):
                    raw=m.get('nativeData',{});t=m.get('type');b=base_id(raw)
                    if t=='ExitRange':
                        row['exitRanges'].append(dict(instance=m.get('InstanceId'),destination=raw.get('TerritoryType'),destInstance=raw.get('DestInstanceId'),layer=m.get('layer'),layerSets=m.get('layerSets'),pos=m.get('position')))
                    elif t=='EventObject' and b in exit_ids:
                        row['exitObjects'].append(dict(instance=m.get('InstanceId'),base=b,layer=m.get('layer'),layerSets=m.get('layerSets'),pos=m.get('position')))
                    elif t=='BattleNPC' and b in bases:
                        row['candidateActorPlacements'].append(dict(instance=m.get('InstanceId'),base=b,layer=m.get('layer'),layerSets=m.get('layerSets'),pos=m.get('position')))
                docs.append(row)
            for r in records:
                r['nativePlanLayers']=docs
    return hashlib.sha256(binary.read_bytes()).hexdigest()
