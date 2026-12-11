"""Refresh native enemy material caches while preserving existing evaluated clips.

Uses existing AssetBridge and export_enemy_animation.BUILDER. Never re-evaluates
PAP/XAT or changes source files. Promotes lookup only after all bone/clip checks.
"""
from pathlib import Path
import hashlib
import json
import subprocess
from export_enemy_animation import BUILDER

PROJECT=Path(__file__).resolve().parents[2]
WORKSPACE=PROJECT.parents[1]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(command,log):
    result=subprocess.run([str(x) for x in command],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=120)
    log.write_text(result.stdout+result.stderr,encoding='utf-8')
    if result.returncode:
        raise RuntimeError(str(log))


def main():
    cache=PROJECT/'state/conversion-cache/enemies'
    lookup_file=cache/'model-lookup.json'
    original=json.loads(lookup_file.read_text())
    updated=json.loads(json.dumps(original))
    target=cache/'material-v2';target.mkdir(exist_ok=True)
    evidence=PROJECT/'tools/engine_route/evidence/material-fidelity/enemies';evidence.mkdir(parents=True,exist_ok=True)
    script=target/'build_enemy.gd';script.write_text(BUILDER,encoding='utf-8')
    dotnet=WORKSPACE/'work/engine_route/dotnet10/dotnet.exe'
    bridge=PROJECT/'tools/engine_route/AssetBridge/bin/Release/net10.0/AssetBridge.dll'
    godot=WORKSPACE/'work/engine_route/godot/Godot_v4.7.2-stable_win64_console.exe'
    reports=[]
    for key,entry in original.items():
        old_config=Path(entry['animatedScene']).parent/'config.json'
        config=json.loads(old_config.read_text())
        old_report=json.loads(Path(config['evidence']).read_text())
        label=Path(entry['model']).parent.name
        folder=target/label;folder.mkdir(exist_ok=True)
        converted=folder/'model';converted.mkdir(exist_ok=True)
        run([dotnet,bridge,'D:/Download/FINAL FANTASY XIV TC/game/sqpack',entry['nativePath'],converted,
             '--material-variant',str(entry['materialVariant'])],folder/'conversion.log')
        clip_hashes={name:digest(path) for name,path in config['clips'].items()}
        config['part']={'model':str(converted/'model.gltf'),'skin':str(converted/'skin-data.json')}
        config['output']=str(folder/'enemy.scn')
        config['evidence']=str(evidence/(label+'-build.json'))
        config_file=folder/'config.json';config_file.write_text(json.dumps(config,indent=2),encoding='utf-8')
        run([godot,'--headless','--path',PROJECT/'tools/engine_route/NativeActor','--log-file',folder/'godot.log',
             '--script',script,'--',config_file],folder/'build.log')
        report=json.loads(Path(config['evidence']).read_text())
        assert report['status']==0 and report['bone_count']==old_report['bone_count']
        assert report['clips'].keys()==old_report['clips'].keys()
        for name,clip in report['clips'].items():
            for field in ['duration','tracks','changed_bones_at_45pct']:
                assert clip[field]==old_report['clips'][name][field],(key,name,field)
            assert digest(config['clips'][name])==clip_hashes[name]
        updated[key].update(model=str(converted/'model.gltf'),animatedScene=config['output'],
                            animationEvidence=config['evidence'],animatedSceneSha256=digest(config['output']))
        report['sceneSha256']=digest(config['output'])
        report['sourceInputs']={str(p):digest(p) for p in [converted/'model.gltf',converted/'model.bin',converted/'skin-data.json']}
        Path(config['evidence']).write_text(json.dumps(report,indent=2),encoding='utf-8')
        reports.append({'key':key,'old':entry,'new':updated[key],'clip_fbx_sha256':clip_hashes,
                        'bone_count':report['bone_count'],'clip_count':len(report['clips']),
                        'verification':'Exact same clips, durations, track counts, moving bone counts, evaluated FBX hashes; source material semantics refreshed.'})
        print(label,report['bone_count'],len(report['clips']),flush=True)
    (evidence/'promotion.json').write_text(json.dumps({'bridge_sha256':digest(bridge),'records':reports,
        'scope':'Native characterlegacy colorset/normal/ORM material refresh. No animation source was re-exported; renderer shader parity remains approximate.'},indent=2),encoding='utf-8')
    lookup_file.write_text(json.dumps(updated,indent=2),encoding='utf-8')


if __name__=='__main__':
    main()
